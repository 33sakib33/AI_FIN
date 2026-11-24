"""Sampled loading + caching (Sections 1.0, 1.5, 5). Never loads, iterates or caches a full split.

Access patterns used:
  * streaming=True + itertools.islice                  (Belebele, CORD)
  * column-select on remote parquet via HfFileSystem     (Global-MMLU-Lite, FLORES+, Bangla OCR, MVTec if parquet)
      -> read only the ID/stratification column, choose seeded indices, read only those rows' row groups
  * single per-language file + islice over its lines     (XL-Sum: loading-script repo)
  * direct per-file download of sampled image files      (MVTec if stored as image files)

Bangladesh task set (1 Nov 2026), same rules:
  * t4b  indic-ocr-bench      column-select `language`, seeded permutation of Bengali rows, chosen rows only
  * t6b  ISL knit fabric      file listing -> fixed seeded scan of YOLO label files -> single-class images,
                              round-robin over classes -> per-file download of chosen images only
  * t7   BN-HTR handwriting   column-select `class`/`image_id` over a bounded prefix (first row groups of shard 0),
                              class=='line', round-robin over pages, chosen rows only
  * t8   BaFCo KIE            label index ({lang}_annotations.json, metadata) -> (page, key) -> value items,
                              round-robin over seeded forms -> per-file download of chosen page images only
  * t9   BankChatIntent       test.csv streamed twice: pass 1 keeps only script/intent, pass 2 only chosen rows
  * t10  BnSentMix / SentNoB  column-select `Label` (parquet branch) / CSV two-pass; fixed seeded pool per label
  * t11  Bar Council exam     per-paper JSON array (100 items; cannot be range-read) reduced at once to the answer
                              key for selection; only chosen items are kept
  * t12  NTREX                islice of the first `prefix_lines` lines of the two line-aligned files
  * t13  INCLUDE (Bengali)    column-select `country`, seeded permutation, chosen rows only

Cache: ./hf_slice_cache/<purpose>/rows.jsonl (+ images/). Manifest: ./hf_slice_cache/sample_manifest.json.
Re-runs read only the cache (zero network calls). Nothing here prints data rows.

CLI:  python load_public_datasets.py [--purposes|--tasks t1,t2,...] [--schema]
"""
from __future__ import annotations

import argparse
import bz2
import csv
import io
import itertools
import json
import math
import os
import random
import re
import tarfile
import time
import unicodedata
from pathlib import Path

from bench_common import CACHE_DIR, SAMPLE_MANIFEST, clamp, load_config, say, task_n, tokenizer_n

TASK_PURPOSES = ["t1", "t2", "t3", "t4", "t5", "t6", "t4b", "t6b", "t7", "t8", "t9", "t10", "t11", "t12", "t13"]
NEW_TASKS = ["t4b", "t6b", "t7", "t8", "t9", "t10", "t11", "t12", "t13"]
ALL_PURPOSES = TASK_PURPOSES + ["l1_flores", "l1_belebele", "l1_gmmlu"]


# --------------------------------------------------------------------------- manifest / cache
def _manifest() -> dict:
    if SAMPLE_MANIFEST.exists():
        return json.loads(SAMPLE_MANIFEST.read_text(encoding="utf-8"))
    return {}


def _save_manifest_entry(purpose: str, entry: dict) -> None:
    m = _manifest()
    entry["cached_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    m[purpose] = entry
    SAMPLE_MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    SAMPLE_MANIFEST.write_text(json.dumps(m, indent=2, ensure_ascii=False), encoding="utf-8")


def _purpose_dir(purpose: str) -> Path:
    d = CACHE_DIR / purpose
    (d / "images").mkdir(parents=True, exist_ok=True)
    return d


def _write_rows(purpose: str, rows: list[dict]) -> None:
    with open(_purpose_dir(purpose) / "rows.jsonl", "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def read_cache(purpose: str) -> list[dict] | None:
    p = CACHE_DIR / purpose / "rows.jsonl"
    if not p.exists():
        return None
    with open(p, encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def _cached_ok(purpose: str, n: int) -> bool:
    e = _manifest().get(purpose)
    return (bool(e) and e.get("status") == "ok" and e.get("n_requested") == n and e.get("n", 0) > 0
            and (CACHE_DIR / purpose / "rows.jsonl").exists())


def _skip(purpose: str, dataset: str, reason: str) -> None:
    say(f"[data] {purpose}: SKIPPED ({dataset}): {reason[:160]}")
    _save_manifest_entry(purpose, {"dataset": dataset, "status": "skipped", "reason": reason[:500]})


def _save_image(purpose: str, img, name: str) -> tuple[str, int, int]:
    from PIL import Image

    if isinstance(img, dict) and img.get("bytes"):
        img = Image.open(io.BytesIO(img["bytes"]))
    elif isinstance(img, (bytes, bytearray)):
        img = Image.open(io.BytesIO(img))
    path = _purpose_dir(purpose) / "images" / f"{re.sub(r'[^A-Za-z0-9_.-]', '_', name)}.png"
    img.convert("RGB").save(path)
    return str(path.relative_to(CACHE_DIR.parent)), img.size[0], img.size[1]


def _save_image_bytes(purpose: str, data: bytes, name: str) -> tuple[str, int, int]:
    """Store the original encoded image bytes unchanged (no re-encode; send-time max_image_side downscaling
    applies as for every image). Large JPEG pages stay small on disk this way."""
    from PIL import Image

    with Image.open(io.BytesIO(data)) as im:
        w, h = im.size
        ext = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp", "BMP": ".bmp", "TIFF": ".tif"}.get(im.format, ".img")
    path = _purpose_dir(purpose) / "images" / f"{re.sub(r'[^A-Za-z0-9_.-]', '_', name)}{ext}"
    path.write_bytes(data)
    return str(path.relative_to(CACHE_DIR.parent)), w, h


def _image_bytes(img) -> bytes:
    if isinstance(img, dict):
        return img.get("bytes")
    return bytes(img)


# --------------------------------------------------------------------------- remote parquet column-select
def _hf_fs():
    from huggingface_hub import HfFileSystem

    return HfFileSystem()


def _list_files(repo: str, revision: str | None = None) -> list[str]:
    from huggingface_hub import HfApi

    return HfApi().list_repo_files(repo, repo_type="dataset", revision=revision)


def _open_parquet(repo: str, path: str, revision: str | None = None):
    import pyarrow.parquet as pq

    rev = f"@{revision.replace('/', '%2F')}" if revision else ""
    f = _hf_fs().open(f"datasets/{repo}{rev}/{path}", "rb", block_size=1 << 20)
    return pq.ParquetFile(f)


def _read_column(pf, column: str) -> list:
    """Read ONE column (all row groups) -- the ID/stratification column only."""
    return pf.read(columns=[column]).column(column).to_pylist()


def _read_rows(pf, indices: list[int], columns: list[str] | None = None) -> list[dict]:
    """Read only the row groups containing `indices`, then take just those rows (in the given order)."""
    md = pf.metadata
    starts, s = [], 0
    for g in range(md.num_row_groups):
        starts.append(s)
        s += md.row_group(g).num_rows
    by_group: dict[int, list[int]] = {}
    for i in indices:
        g = max(j for j, st in enumerate(starts) if st <= i)
        by_group.setdefault(g, []).append(i)
    found: dict[int, dict] = {}
    for g, idxs in by_group.items():
        tbl = pf.read_row_group(g, columns=columns)
        local = [i - starts[g] for i in idxs]
        sub = tbl.take(local).to_pylist()
        for i, r in zip(idxs, sub):
            found[i] = r
    return [found[i] for i in indices]


# --------------------------------------------------------------------------- T1 / L1 Belebele
def _belebele(purpose: str, cfg: dict, n: int, cap: int) -> list[dict] | None:
    """First N eng_Latn rows; matching bn / bn_latn rows located by (link, question_number).

    ben_Latn is stored in a different row order, so first-N slices do not align. Column-select on the
    auto-converted parquet: read only the two ID columns, then only the matching rows.
    """
    dcfg = cfg["datasets"]["t1"]
    try:
        pfiles = _list_files(dcfg["id"], revision="refs/convert/parquet")
        path = {lang: next(f for f in pfiles if f.startswith(f"{c}/{dcfg['split']}/") and f.endswith(".parquet"))
                for lang, c in dcfg["configs"].items()}
    except Exception as e:  # noqa: BLE001
        say(f"[data] {purpose}: parquet branch unavailable ({type(e).__name__}); streaming fallback")
        return _belebele_stream(purpose, cfg, n, cap)
    cols = ["link", "question_number", "flores_passage", "question", "mc_answer1", "mc_answer2", "mc_answer3",
            "mc_answer4", "correct_answer_num"]
    per_lang, files_used = {}, {}
    try:
        pf_en = _open_parquet(dcfg["id"], path["en"], revision="refs/convert/parquet")
        en_rows = _read_rows(pf_en, list(range(min(n, pf_en.metadata.num_rows))), cols)
        per_lang["en"] = {(r["link"], str(r["question_number"])): r for r in en_rows}
        files_used["en"] = path["en"]
        for lang in [l for l in dcfg["configs"] if l != "en"]:
            try:
                pf = _open_parquet(dcfg["id"], path[lang], revision="refs/convert/parquet")
                ids = pf.read(columns=["link", "question_number"]).to_pylist()  # ID columns only
                pos = {(r["link"], str(r["question_number"])): i for i, r in enumerate(ids)}
                want = [pos[k] for k in per_lang["en"] if k in pos]
                per_lang[lang] = {(r["link"], str(r["question_number"])): r for r in _read_rows(pf, want, cols)}
                files_used[lang] = path[lang]
            except Exception as e:  # noqa: BLE001
                if lang == "bn_latn":
                    say(f"[data] {purpose}: ben_Latn unavailable ({type(e).__name__}); continuing without it")
                    continue
                raise
    except Exception as e:  # noqa: BLE001
        _skip(purpose, dcfg["id"], f"{type(e).__name__}: {e}")
        return None
    return _belebele_finish(purpose, cfg, dcfg, per_lang, cap, n,
                            f"column-select on refs/convert/parquet: first N eng_Latn rows; other languages located "
                            f"by (link, question_number) ID columns only; files={files_used}")


def _belebele_stream(purpose: str, cfg: dict, n: int, cap: int) -> list[dict] | None:
    from datasets import load_dataset

    dcfg = cfg["datasets"]["t1"]
    per_lang = {}
    for lang, conf in dcfg["configs"].items():
        try:
            ds = load_dataset(dcfg["id"], conf, split=dcfg["split"], streaming=True)
            per_lang[lang] = {(r["link"], str(r["question_number"])): r for r in itertools.islice(ds, n)}
        except Exception as e:  # noqa: BLE001
            if lang == "bn_latn":
                say(f"[data] {purpose}: ben_Latn unavailable ({type(e).__name__}); continuing without it")
                continue
            _skip(purpose, dcfg["id"], f"{conf}: {type(e).__name__}: {e}")
            return None
    return _belebele_finish(purpose, cfg, dcfg, per_lang, cap, n,
                            "streaming+islice(first N), aligned on (link, question_number)")


def _belebele_finish(purpose, cfg, dcfg, per_lang, cap, n, access) -> list[dict]:
    keys = [k for k in per_lang["en"] if all(k in per_lang[l] for l in per_lang)][:cap]
    rows = []
    for k in keys:
        row = {"sample_id": f"{k[0].rsplit('/', 1)[-1]}#{k[1]}", "link": k[0], "question_number": k[1]}
        for lang, d in per_lang.items():
            r = d[k]
            row[lang] = {"passage": r["flores_passage"], "question": r["question"],
                         "options": [r[f"mc_answer{i}"] for i in range(1, 5)]}
        row["gold"] = int(per_lang["en"][k]["correct_answer_num"])
        rows.append(row)
    _write_rows(purpose, rows)
    _save_manifest_entry(purpose, {
        "dataset": dcfg["id"], "config": [dcfg["configs"][l] for l in per_lang],
        "split": dcfg["split"], "seed": cfg["seed"], "access": access,
        "n_requested": n, "n": len(rows), "row_ids": [r["sample_id"] for r in rows], "status": "ok",
        "note": "ben_Latn is romanized (transliterated) Bangla, not natural code-mixed Banglish."})
    return rows


# --------------------------------------------------------------------------- T2 / L1 Global-MMLU-Lite
def _gmmlu(purpose: str, cfg: dict, n: int) -> list[dict] | None:
    dcfg = cfg["datasets"]["t2"]
    repo, idc = dcfg["id"], dcfg["id_column"]
    try:
        files = _list_files(repo)
        path = {lang: next(f for f in files if f.startswith(f"{c}/") and f.endswith(".parquet") and dcfg["split"] in f)
                for lang, c in dcfg["configs"].items()}
        pf = {lang: _open_parquet(repo, p) for lang, p in path.items()}
        ids_en = _read_column(pf["en"], idc)
        ids_bn = _read_column(pf["bn"], idc)
    except Exception as e:  # noqa: BLE001
        _skip(purpose, repo, f"{type(e).__name__}: {e}")
        return None
    # Seeded permutation of the en sample_ids; T2 and L1 take prefixes of the SAME permutation (reuse).
    common = [i for i in ids_en if i in set(ids_bn)]
    perm = sorted(common)
    random.Random(cfg["seed"]).shuffle(perm)
    chosen = perm[:n]
    pos_en = {v: i for i, v in enumerate(ids_en)}
    pos_bn = {v: i for i, v in enumerate(ids_bn)}
    cols = [idc, "subject", "question", "option_a", "option_b", "option_c", "option_d", "answer"]
    en_rows = _read_rows(pf["en"], [pos_en[i] for i in chosen], cols)
    bn_rows = _read_rows(pf["bn"], [pos_bn[i] for i in chosen], cols)
    rows = []
    for e, b in zip(en_rows, bn_rows):
        rows.append({"sample_id": e[idc], "subject": e.get("subject"), "gold": str(e["answer"]).strip().upper(),
                     "en": {"question": e["question"], "options": [e[f"option_{x}"] for x in "abcd"]},
                     "bn": {"question": b["question"], "options": [b[f"option_{x}"] for x in "abcd"]}})
    _write_rows(purpose, rows)
    _save_manifest_entry(purpose, {
        "dataset": repo, "config": list(dcfg["configs"].values()), "split": dcfg["split"], "seed": cfg["seed"],
        "access": f"column-select: read `{idc}` only, seeded permutation, read only chosen rows' row groups",
        "files": path, "n_requested": n, "n": len(rows), "row_ids": chosen, "status": "ok",
        "note": "Random sample, no subject filter (keeps the published-set subject mix)."})
    return rows


# --------------------------------------------------------------------------- T3 XL-Sum
def _xlsum(purpose: str, cfg: dict, n: int) -> list[dict] | None:
    """XL-Sum uses a loading script. Fetch only the bengali/english files and islice N test rows from each."""
    from huggingface_hub import hf_hub_download

    dcfg = cfg["datasets"]["t3"]
    repo = dcfg["id"]
    per_lang = {}
    try:
        # Prefer the auto-converted per-config parquet if present (smallest download, column-select possible).
        try:
            pfiles = _list_files(repo, revision="refs/convert/parquet")
        except Exception:  # noqa: BLE001
            pfiles = []
        files = _list_files(repo)
        say(f"[data] t3: repo lists {len(files)} files; parquet-branch files: {len(pfiles)}")
        for lang, conf in dcfg["configs"].items():
            pq_path = next((f for f in pfiles if f.startswith(f"{conf}/") and f"/{dcfg['split']}/" in f
                            and f.endswith(".parquet")), None)
            if pq_path:
                pf = _open_parquet(repo, pq_path, revision="refs/convert/parquet")
                per_lang[lang] = _read_rows(pf, list(range(min(n, pf.metadata.num_rows))),
                                            ["id", "title", "summary", "text"])
                per_lang[lang + "_access"] = f"parquet-branch column-select first N rows of {pq_path}"
                continue
            arc = next((f for f in files if f.lower().startswith(f"data/{conf}") or f"/{conf}_" in f.lower()), None)
            if arc is None:
                raise FileNotFoundError(f"no per-language file for {conf}")
            local = hf_hub_download(repo, arc, repo_type="dataset")
            per_lang[lang] = _islice_jsonl_from_archive(local, f"{conf}_{dcfg['split']}.jsonl", n)
            per_lang[lang + "_access"] = f"per-language file {arc}; islice first N lines of the {dcfg['split']} member"
    except Exception as e:  # noqa: BLE001
        _skip(purpose, repo, f"{type(e).__name__}: {e}")
        return None
    rows = []
    for lang in dcfg["configs"]:
        for r in per_lang[lang]:
            rows.append({"sample_id": f"{lang}:{r['id']}", "language": lang, "id": r["id"],
                         "title": r.get("title"), "text": r["text"], "summary": r["summary"]})
    _write_rows(purpose, rows)
    _save_manifest_entry(purpose, {
        "dataset": repo, "config": list(dcfg["configs"].values()), "split": dcfg["split"], "seed": cfg["seed"],
        "access": {l: per_lang[l + "_access"] for l in dcfg["configs"]}, "n_requested": n,
        "n": len(rows), "row_ids": [r["sample_id"] for r in rows], "status": "ok"})
    return rows


def _islice_jsonl_from_archive(path: str, member_suffix: str, n: int) -> list[dict]:
    opener = tarfile.open(path, "r:*") if tarfile.is_tarfile(path) else None
    if opener is None:
        op = bz2.open if path.endswith(".bz2") else open
        with op(path, "rt", encoding="utf-8") as f:
            return [json.loads(l) for l in itertools.islice(f, n)]
    with opener as tf:
        for m in tf:  # tar members are sequential; stop at the wanted member
            if m.name.endswith(member_suffix):
                f = io.TextIOWrapper(tf.extractfile(m), encoding="utf-8")
                return [json.loads(l) for l in itertools.islice(f, n)]
    raise FileNotFoundError(member_suffix)


# --------------------------------------------------------------------------- T4 Bangla OCR
def _bangla_ocr(purpose: str, cfg: dict, n: int) -> list[dict] | None:
    dcfg = cfg["datasets"]["t4"]
    repo = dcfg["id"]
    try:
        files = [f for f in _list_files(repo) if f.endswith(".parquet")]
        if len(files) != 1:
            say(f"[data] t4: expected 1 parquet file, found {len(files)}; using the first train file")
        path = next(f for f in files if "train" in f) if any("train" in f for f in files) else files[0]
        pf = _open_parquet(repo, path)
        schema = pf.schema_arrow
        names = schema.names
        img_col = dcfg.get("image_column") or next(
            (c for c in names if "image" in c.lower() or "img" in c.lower()), None)
        txt_col = dcfg.get("text_column") or next(
            (c for c in names if c not in (dcfg["type_column"], img_col) and str(schema.field(c).type) in ("string", "large_string")), None)
        if not img_col or not txt_col:
            raise ValueError(f"cannot identify image/text columns among {names}")
        types = _read_column(pf, dcfg["type_column"])  # ONLY the stratification column
    except Exception as e:  # noqa: BLE001
        _skip(purpose, repo, f"{type(e).__name__}: {e}")
        return None
    rng = random.Random(cfg["seed"])
    chosen = []
    for group in ("line", "page"):
        idx = [i for i, t in enumerate(types) if str(t).lower() == group]
        rng.shuffle(idx)
        chosen += [(group, i) for i in idx[: n // 2]]
    if len(chosen) < n and n % 2:
        say("[data] t4: odd N; groups get floor(N/2) each")
    recs = _read_rows(pf, [i for _, i in chosen], [img_col, txt_col, dcfg["type_column"]])
    rows = []
    for (group, i), r in zip(chosen, recs):
        p, w, h = _save_image(purpose, r[img_col], f"row{i}")
        rows.append({"sample_id": f"row{i}", "subgroup": group, "image_path": p, "image_w": w, "image_h": h,
                     "reference": r[txt_col]})
    _write_rows(purpose, rows)
    _save_manifest_entry(purpose, {
        "dataset": repo, "config": None, "split": dcfg["split"], "seed": cfg["seed"], "file": path,
        "access": f"column-select: read `{dcfg['type_column']}` only, seeded N/2 line + N/2 page indices, read only those rows",
        "columns": {"image": img_col, "text": txt_col}, "n_requested": n, "n": len(rows),
        "row_ids": [r["sample_id"] for r in rows], "status": "ok"})
    return rows


# --------------------------------------------------------------------------- T5 CORD
def _cord(purpose: str, cfg: dict, n: int) -> list[dict] | None:
    from datasets import load_dataset

    dcfg = cfg["datasets"]["t5"]
    try:
        ds = load_dataset(dcfg["id"], split=dcfg["split"], streaming=True)
        rows = []
        for i, r in enumerate(itertools.islice(ds, n)):
            gt = json.loads(r["ground_truth"])
            p, w, h = _save_image(purpose, r["image"], f"test{i}")
            rows.append({"sample_id": f"test{i}", "image_path": p, "image_w": w, "image_h": h,
                         "gt_parse": gt.get("gt_parse", {})})
    except Exception as e:  # noqa: BLE001
        _skip(purpose, dcfg["id"], f"{type(e).__name__}: {e}")
        return None
    _write_rows(purpose, rows)
    _save_manifest_entry(purpose, {"dataset": dcfg["id"], "config": None, "split": dcfg["split"],
                                   "seed": cfg["seed"], "access": "streaming+islice(first N)", "n_requested": n,
                                   "n": len(rows), "row_ids": [r["sample_id"] for r in rows], "status": "ok"})
    return rows


# --------------------------------------------------------------------------- T6 MVTec
def _mvtec(purpose: str, cfg: dict, n: int) -> list[dict] | None:
    from huggingface_hub import hf_hub_download

    dcfg = cfg["datasets"]["t6"]
    repo, cats = dcfg["id"], dcfg["categories"]
    try:
        files = _list_files(repo)
    except Exception as e:  # noqa: BLE001
        _skip(purpose, repo, f"{type(e).__name__}: {e}")
        return None
    rng = random.Random(cfg["seed"])
    if "samples.json" in files:
        return _mvtec_fiftyone(purpose, cfg, n, rng)
    img_ext = (".png", ".jpg", ".jpeg", ".bmp")
    imgs = [f for f in files if f.lower().endswith(img_ext) and "ground_truth" not in f.lower() and "/test/" in f.lower()]
    rows = []
    per_cat = max(1, n // len(cats))
    if imgs:
        # Layout: <category>/test/<good|defect_type>/<file>. Download only the sampled files.
        for ci, cat in enumerate(cats):
            k = per_cat + (1 if ci < n - per_cat * len(cats) else 0)
            cat_files = [f for f in imgs if f"{cat}/" in f.lower()]
            good = sorted(f for f in cat_files if "/good/" in f.lower())
            bad = sorted(f for f in cat_files if "/good/" not in f.lower())
            rng.shuffle(good)
            rng.shuffle(bad)
            pick = [(f, False) for f in good[: k // 2]] + [(f, True) for f in bad[: k - k // 2]]
            for f, is_def in pick:
                local = hf_hub_download(repo, f, repo_type="dataset")
                from PIL import Image

                with Image.open(local) as im:
                    p, w, h = _save_image(purpose, im, f.replace("/", "_"))
                rows.append({"sample_id": f, "subgroup": cat, "defect": is_def,
                             "defect_type": f.split("/")[-2], "image_path": p, "image_w": w, "image_h": h})
        access = "per-file download of seeded, category-balanced good/defect image files"
    else:
        pq_files = [f for f in files if f.endswith(".parquet") and any(c in f.lower() for c in cats)]
        if not pq_files:
            _skip(purpose, repo, "unrecognised layout: no per-category image files or per-category parquet files")
            return None
        try:
            for ci, cat in enumerate(cats):
                k = per_cat + (1 if ci < n - per_cat * len(cats) else 0)
                cf = [f for f in pq_files if cat in f.lower() and "test" in f.lower()] or [f for f in pq_files if cat in f.lower()]
                pf = _open_parquet(repo, cf[0])
                names = pf.schema_arrow.names
                lab = next((c for c in names if c.lower() in ("label", "defect", "is_anomaly", "anomaly")), None)
                img_col = next((c for c in names if "image" in c.lower() and "mask" not in c.lower()), None)
                if lab is None or img_col is None:
                    raise ValueError(f"no label/image column in {names}")
                labels = _read_column(pf, lab)
                good = [i for i, v in enumerate(labels) if str(v).lower() in ("0", "good", "false", "normal")]
                good_set = set(good)
                bad = [i for i in range(len(labels)) if i not in good_set]
                rng.shuffle(good)
                rng.shuffle(bad)
                pick = [(i, False) for i in good[: k // 2]] + [(i, True) for i in bad[: k - k // 2]]
                recs = _read_rows(pf, [i for i, _ in pick], [img_col])
                for (i, is_def), r in zip(pick, recs):
                    p, w, h = _save_image(purpose, r[img_col], f"{cat}_{i}")
                    rows.append({"sample_id": f"{cat}#{i}", "subgroup": cat, "defect": is_def, "defect_type": "NA",
                                 "image_path": p, "image_w": w, "image_h": h})
            access = "column-select on per-category parquet: label column only, then chosen rows"
        except Exception as e:  # noqa: BLE001
            _skip(purpose, repo, f"{type(e).__name__}: {e}")
            return None
    _write_rows(purpose, rows)
    _save_manifest_entry(purpose, {"dataset": repo, "config": cats, "split": "test", "seed": cfg["seed"],
                                   "access": access, "n_requested": n, "n": len(rows),
                                   "row_ids": [r["sample_id"] for r in rows], "status": "ok",
                                   "license": dcfg["license_note"]})
    return rows


def _mvtec_fiftyone(purpose: str, cfg: dict, n: int, rng: random.Random) -> list[dict] | None:
    """FiftyOne export: flat data/*.png + samples.json (filepath, category, defect label, split).

    samples.json is the label index (metadata only, the analogue of reading the stratification column);
    only the sampled image files are downloaded.
    """
    from huggingface_hub import hf_hub_download
    from PIL import Image

    dcfg = cfg["datasets"]["t6"]
    repo, cats = dcfg["id"], dcfg["categories"]
    try:
        with open(hf_hub_download(repo, "samples.json", repo_type="dataset"), encoding="utf-8") as f:
            index = json.load(f)["samples"]
        lab = lambda s, k: (s.get(k) or {}).get("label")  # noqa: E731
        split = "test" if any(s.get("split") == "test" for s in index) else None
        pool = [s for s in index if lab(s, "category") in cats and (split is None or s.get("split") == split)]
        rows = []
        per_cat = n // len(cats)
        for ci, cat in enumerate(cats):
            k = per_cat + (1 if ci < n - per_cat * len(cats) else 0)
            good = sorted((s for s in pool if lab(s, "category") == cat and lab(s, "defect") == "good"),
                          key=lambda s: s["filepath"])
            bad = sorted((s for s in pool if lab(s, "category") == cat and lab(s, "defect") != "good"),
                         key=lambda s: s["filepath"])
            rng.shuffle(good)
            rng.shuffle(bad)
            for s, is_def in [(s, False) for s in good[: k // 2]] + [(s, True) for s in bad[: k - k // 2]]:
                local = hf_hub_download(repo, s["filepath"], repo_type="dataset")
                with Image.open(local) as im:
                    p, w, h = _save_image(purpose, im, s["filepath"].replace("/", "_"))
                rows.append({"sample_id": s["filepath"], "subgroup": cat, "defect": is_def,
                             "defect_type": lab(s, "defect"), "image_path": p, "image_w": w, "image_h": h})
    except Exception as e:  # noqa: BLE001
        _skip(purpose, repo, f"{type(e).__name__}: {e}")
        return None
    _write_rows(purpose, rows)
    _save_manifest_entry(purpose, {"dataset": repo, "config": cats, "split": split or "all", "seed": cfg["seed"],
                                   "access": "label index samples.json (metadata) -> seeded category-balanced "
                                             "good/defect pick -> per-file download of chosen images only",
                                   "n_requested": n, "n": len(rows), "row_ids": [r["sample_id"] for r in rows],
                                   "status": "ok", "license": dcfg["license_note"]})
    return rows


# --------------------------------------------------------------------------- L1 FLORES+
def _flores(purpose: str, cfg: dict, n: int) -> list[dict] | None:
    dcfg = cfg["datasets"]["flores"]
    repo = dcfg["id"]
    try:
        files = _list_files(repo)
        split = next(s for s in dcfg["splits_preference"]
                     if any(f.startswith(f"{s}/") and f.endswith(f"{dcfg['configs']['en']}.parquet") for f in files))
        path = {l: next(f for f in files if f.startswith(f"{split}/") and f.endswith(f"{c}.parquet"))
                for l, c in dcfg["configs"].items()}
        pf = {l: _open_parquet(repo, p) for l, p in path.items()}
        ids = {l: _read_column(pf[l], "id") for l in pf}
    except Exception as e:  # noqa: BLE001
        _skip(purpose, repo, f"{type(e).__name__}: {e} (FLORES+ is gated; accept terms + `hf auth login` to include it)")
        return None
    common = sorted(set(ids["en"]) & set(ids["bn"]))
    random.Random(cfg["seed"]).shuffle(common)
    chosen = common[:n]
    pos = {l: {v: i for i, v in enumerate(ids[l])} for l in ids}
    en = _read_rows(pf["en"], [pos["en"][i] for i in chosen], ["id", "text"])
    bn = _read_rows(pf["bn"], [pos["bn"][i] for i in chosen], ["id", "text"])
    rows = [{"sample_id": str(e["id"]), "en": e["text"], "bn": b["text"]} for e, b in zip(en, bn)]
    _write_rows(purpose, rows)
    _save_manifest_entry(purpose, {"dataset": repo, "config": list(dcfg["configs"].values()), "split": split,
                                   "seed": cfg["seed"], "access": "column-select: id only, seeded sample, chosen rows",
                                   "n_requested": n, "n": len(rows), "row_ids": chosen, "status": "ok"})
    return rows


# =========================================================================== Bangladesh task set (1 Nov 2026)
def _hf_path(repo: str, path: str, revision: str | None = None) -> str:
    rev = f"@{revision.replace('/', '%2F')}" if revision else ""
    return f"datasets/{repo}{rev}/{path}"


def _read_bytes(repo: str, path: str, revision: str | None = None) -> bytes:
    """One small repo file (label file, label index, chosen image). Never a dataset shard."""
    return _hf_fs().cat_file(_hf_path(repo, path, revision))


def _open_text(repo: str, path: str, revision: str | None = None):
    """Streamed text handle (block reads); used with csv readers / islice so rows are never all held at once."""
    return _hf_fs().open(_hf_path(repo, path, revision), "r", encoding="utf-8", newline="", block_size=1 << 16)


def _round_robin(groups: list[list], n: int) -> list:
    """First n items taken round-robin across groups (any prefix stays balanced; raising n only appends)."""
    out, i = [], 0
    while len(out) < n and any(i < len(g) for g in groups):
        for g in groups:
            if i < len(g) and len(out) < n:
                out.append(g[i])
        i += 1
    return out


def _finish(purpose: str, cfg: dict, rows: list[dict], n: int, access: str, langs: list[str], **extra) -> list[dict]:
    d = cfg["datasets"][purpose]
    _write_rows(purpose, rows)
    entry = {"dataset": d["id"], "config": d.get("config"), "split": d.get("split"), "seed": cfg["seed"],
             "access": access, "n_requested": n, "n": len(rows), "row_ids": [r["sample_id"] for r in rows],
             "status": "ok", "license": d.get("license_note"), "cache_languages": langs}
    entry.update(extra)
    _save_manifest_entry(purpose, entry)
    return rows


def _seed(cfg: dict, *parts) -> random.Random:
    return random.Random(":".join([str(cfg["seed"])] + [str(p) for p in parts]))


# --------------------------------------------------------------------------- T4b printed Bangla OCR
def _indic_ocr(purpose: str, cfg: dict, n: int) -> list[dict] | None:
    d = cfg["datasets"][purpose]
    repo = d["id"]
    try:
        files = sorted(f for f in _list_files(repo) if f.startswith(f"{d['split']}/") and f.endswith(".parquet"))
        if not files:
            raise FileNotFoundError(f"no {d['split']}/*.parquet")
        pfs, cands = {}, []
        for f in files:
            pfs[f] = _open_parquet(repo, f)
            langs = _read_column(pfs[f], "language")  # the filter column only
            cands += [(f, i) for i, lang in enumerate(langs) if lang == d["language_filter"]]
        perm = list(cands)
        _seed(cfg, purpose).shuffle(perm)
        chosen = perm[:n]
        by_file: dict[str, list[int]] = {}
        for f, i in chosen:
            by_file.setdefault(f, []).append(i)
        recs = {}
        for f, idxs in by_file.items():
            for i, r in zip(idxs, _read_rows(pfs[f], idxs, ["image", "image_name", "gt"])):
                recs[(f, i)] = r
        rows = []
        for f, i in chosen:
            r = recs[(f, i)]
            sid = f"{Path(f).stem}#{i}"
            p, w, h = _save_image_bytes(purpose, _image_bytes(r["image"]), sid)
            rows.append({"sample_id": sid, "language": "bn", "image_name": r.get("image_name"), "image_path": p,
                         "image_w": w, "image_h": h, "reference": r["gt"]})
    except Exception as e:  # noqa: BLE001
        _skip(purpose, repo, f"{type(e).__name__}: {e}")
        return None
    return _finish(purpose, cfg, rows, n, f"column-select: read `language` only in {files}; seeded permutation of "
                   f"the {len(cands)} {d['language_filter']} rows; read only chosen rows' row groups", ["bn"],
                   pool_size=len(cands))


# --------------------------------------------------------------------------- T6b ISL knit-fabric faults
def _yolo_names(text: str) -> list[str]:
    """Class names from the `names:` block of a YOLO data.yml (index: name lines). The file carries extra
    non-YAML lines after the block, so it is parsed line by line rather than with a YAML loader."""
    names, inside = {}, False
    for line in text.splitlines():
        if re.match(r"^names\s*:", line):
            inside = True
            continue
        if inside:
            m = re.match(r"^\s+(\d+)\s*:\s*(.+?)\s*$", line)
            if m:
                names[int(m.group(1))] = m.group(2)
            elif names:
                break
    return [names[i] for i in sorted(names)]


def _isl(purpose: str, cfg: dict, n: int) -> list[dict] | None:
    from collections import Counter
    from concurrent.futures import ThreadPoolExecutor

    from prompts import T6B_CLASSES

    d = cfg["datasets"][purpose]
    repo, split = d["id"], d["split"]
    try:
        files = _list_files(repo)
        names = _yolo_names(_read_bytes(repo, "data.yml").decode("utf-8"))
        if names != T6B_CLASSES:
            raise ValueError(f"data.yml class names {names} differ from prompts.T6B_CLASSES")
        labels = sorted(f for f in files if f.startswith(f"{split}/labels/") and f.endswith(".txt"))
        imgs = {Path(f).stem: f for f in files
                if f.startswith(f"{split}/images/") and f.lower().endswith((".jpg", ".jpeg", ".png"))}
        perm = list(labels)
        _seed(cfg, purpose).shuffle(perm)
        scan = perm[: int(d["label_scan"])]  # fixed number of label files, independent of N
        with ThreadPoolExecutor(8) as ex:
            texts = list(ex.map(lambda f: _read_bytes(repo, f).decode("utf-8", "replace"), scan))
        per_class: dict[int, list[str]] = {c: [] for c in range(len(names))}
        stats = Counter()
        for f, txt in zip(scan, texts):
            cls = {int(float(line.split()[0])) for line in txt.splitlines() if line.strip()}
            stem = Path(f).stem
            if not cls:
                stats["no_label"] += 1
            elif len(cls) > 1:
                stats["multi_class"] += 1
            elif stem not in imgs:
                stats["no_image"] += 1
            elif next(iter(cls)) not in per_class:
                stats["unknown_class"] += 1
            else:
                per_class[next(iter(cls))].append(stem)
                stats["single_class"] += 1
        pick = _round_robin([per_class[c] for c in sorted(per_class)], n)
        cls_of = {s: c for c, v in per_class.items() for s in v}
        rows = []
        for stem in pick:
            p, w, h = _save_image_bytes(purpose, _read_bytes(repo, imgs[stem]), f"{split}_{stem}")
            c = cls_of[stem]
            rows.append({"sample_id": f"{split}/{stem}", "class_id": c, "gold": names[c], "subgroup": names[c],
                         "image_path": p, "image_w": w, "image_h": h})
    except Exception as e:  # noqa: BLE001
        _skip(purpose, repo, f"{type(e).__name__}: {e}")
        return None
    return _finish(purpose, cfg, rows, n, f"file listing; seeded scan of {len(scan)} of {len(labels)} {split} YOLO "
                   f"label files (metadata); single-class images round-robin over classes; per-file download of the "
                   f"chosen images only (original JPEG bytes)", ["img"], class_names=names,
                   scan_stats=dict(stats), single_class_per_class={names[c]: len(v) for c, v in per_class.items()},
                   note="Every image carries a fault (no defect-free class). Multi-class images are excluded.")


# --------------------------------------------------------------------------- T7 handwritten Bangla lines
def _bnhtr(purpose: str, cfg: dict, n: int) -> list[dict] | None:
    d = cfg["datasets"][purpose]
    repo = d["id"]
    try:
        files = sorted(f for f in _list_files(repo) if f.endswith(".parquet") and Path(f).name.startswith(d["split"]))
        pf = _open_parquet(repo, files[0])
        G = min(int(d["prefix_row_groups"]), pf.metadata.num_row_groups)
        by_page: dict[str, list[int]] = {}
        s = 0
        for g in range(G):  # bounded prefix; class/image_id columns only
            t = pf.read_row_group(g, columns=["class", "image_id"])
            for j, (c, im) in enumerate(zip(t.column("class").to_pylist(), t.column("image_id").to_pylist())):
                if c == "line":
                    by_page.setdefault(str(im), []).append(s + j)
            s += t.num_rows
        pages = sorted(by_page)
        _seed(cfg, purpose).shuffle(pages)
        groups = []
        for pg in pages:
            idx = list(by_page[pg])
            _seed(cfg, purpose, pg).shuffle(idx)
            groups.append(idx)
        pick = _round_robin(groups, n)
        recs = _read_rows(pf, pick, ["image", "text", "image_id", "line_id", "class"])
        rows = []
        for i, r in zip(pick, recs):
            b = _image_bytes(r["image"]) if r.get("image") is not None else None
            if not b or not (r.get("text") or "").strip():
                continue
            sid = f"{Path(files[0]).stem}#{i}"
            p, w, h = _save_image_bytes(purpose, b, sid)
            rows.append({"sample_id": sid, "language": "bn", "image_id": r.get("image_id"), "line_id": r.get("line_id"),
                         "image_path": p, "image_w": w, "image_h": h, "reference": r["text"]})
    except Exception as e:  # noqa: BLE001
        _skip(purpose, repo, f"{type(e).__name__}: {e}")
        return None
    writers = sorted({str(r["image_id"]).split("_")[0] for r in rows})
    return _finish(purpose, cfg, rows, n, f"bounded prefix: `class`/`image_id` columns of the first {G} row groups "
                   f"({s} rows) of {files[0]}; class=='line' ({sum(len(v) for v in by_page.values())} lines on "
                   f"{len(by_page)} pages); round-robin over seeded pages; read only chosen rows' row groups", ["bn"],
                   prefix_rows=s, n_pages_in_sample=len({r['image_id'] for r in rows}), n_writers_in_sample=len(writers))


# --------------------------------------------------------------------------- T8 BaFCo key -> value
def _bafco(purpose: str, cfg: dict, n: int) -> list[dict] | None:
    from metrics import kv_tokens

    d = cfg["datasets"][purpose]
    repo, kd = d["id"], d["kie_dir"]
    rows, stats = [], {}
    try:
        for lang in d["languages"]:
            forms = json.loads(_read_bytes(repo, f"{kd}/{lang}_annotations.json").decode("utf-8"))  # label index
            forms = sorted(forms, key=lambda f: int(f["id"]))
            order = list(range(len(forms)))
            _seed(cfg, purpose, lang).shuffle(order)
            groups, n_pairs, n_usable = [], 0, 0
            for fi in order:
                f = forms[fi]
                pages = f.get("local_images") or []
                cands = []
                for pg in f.get("annotations") or []:
                    page = int(pg.get("page", 0))
                    anns = pg.get("annotations") or []
                    keyc: dict[str, int] = {}
                    for a in anns:
                        k = " ".join(kv_tokens(a.get("key_text")))
                        keyc[k] = keyc.get(k, 0) + 1
                    for a in anns:
                        n_pairs += 1
                        kt = (a.get("key_text") or "").strip()
                        vt = (a.get("value_name") or "").strip()
                        if not kv_tokens(kt) or not kv_tokens(vt) or not 0 <= page < len(pages):
                            continue
                        if keyc[" ".join(kv_tokens(kt))] > 1:  # the same key twice on a page is ambiguous
                            continue
                        cands.append({"form_id": f["id"], "page": page, "key_id": str(a.get("key_id") or ""),
                                      "key": kt, "value": vt, "rel": pages[page]})
                n_usable += len(cands)
                cands.sort(key=lambda c: (c["page"], c["key_id"], c["key"]))
                _seed(cfg, purpose, lang, f["id"]).shuffle(cands)
                if cands:
                    groups.append(cands)
            n_done, fails = 0, 0
            for c in _round_robin(groups, n + 10):  # 10 spares cover a missing image file
                if n_done >= n:
                    break
                data = None
                for rel in dict.fromkeys([c["rel"], unicodedata.normalize("NFC", c["rel"]),
                                          unicodedata.normalize("NFD", c["rel"])]):
                    try:
                        data = _read_bytes(repo, f"{kd}/{rel}")
                        break
                    except Exception:  # noqa: BLE001
                        continue
                if data is None:
                    fails += 1
                    continue
                p, w, h = _save_image_bytes(purpose, data, f"{lang}_form{c['form_id']}_p{c['page']}")
                rows.append({"sample_id": f"{lang}:form{c['form_id']}:p{c['page']}:{c['key_id'] or c['key']}",
                             "language": lang, "form_id": c["form_id"], "page": c["page"], "key": c["key"],
                             "value": c["value"], "image_path": p, "image_w": w, "image_h": h})
                n_done += 1
            stats[lang] = {"forms": len(forms), "forms_with_usable_pairs": len(groups), "kv_pairs": n_pairs,
                           "usable_pairs": n_usable, "image_fetch_failures": fails,
                           "distinct_forms_in_sample": len({r["form_id"] for r in rows if r["language"] == lang})}
    except Exception as e:  # noqa: BLE001
        _skip(purpose, repo, f"{type(e).__name__}: {e}")
        return None
    return _finish(purpose, cfg, rows, n, "label index {lang}_annotations.json (metadata) flattened to (page, key) -> "
                   "value; empty keys/values and keys repeated on a page dropped; round-robin over seeded forms (one "
                   "item per distinct form first); per-file download of the chosen page images only",
                   list(d["languages"]), per_language=stats)


# --------------------------------------------------------------------------- T9 BankChatIntent
def _bankchat(purpose: str, cfg: dict, n: int) -> list[dict] | None:
    from prompts import T9_INTENTS

    d = cfg["datasets"][purpose]
    repo, path = d["id"], d["file"]
    try:
        meta = []
        with _open_text(repo, path) as f:  # pass 1: stratification columns only
            for i, r in enumerate(csv.DictReader(f)):
                meta.append((i, (r.get("script") or "").strip(), (r.get("intent") or "").strip()))
        labels = sorted({it for _, _, it in meta})
        if labels != sorted(T9_INTENTS):
            raise ValueError(f"intent set {labels} differs from prompts.T9_INTENTS")
        chosen = {}
        for s in d["languages"]:
            by_int: dict[str, list[int]] = {}
            for i, sc, it in meta:
                if sc == s:
                    by_int.setdefault(it, []).append(i)
            intents = sorted(by_int)
            _seed(cfg, purpose, s).shuffle(intents)
            groups = []
            for it in intents:
                idx = list(by_int[it])
                _seed(cfg, purpose, s, it).shuffle(idx)
                groups.append(idx)
            chosen[s] = _round_robin(groups, n)
        want = {i for idxs in chosen.values() for i in idxs}
        got = {}
        with _open_text(repo, path) as f:  # pass 2: chosen rows only
            for i, r in enumerate(csv.DictReader(f)):
                if i in want:
                    got[i] = (r["text"], r["intent"].strip())
        rows = [{"sample_id": f"test{i}", "language": s, "text": got[i][0], "gold": got[i][1]}
                for s in d["languages"] for i in chosen[s]]
    except Exception as e:  # noqa: BLE001
        _skip(purpose, repo, f"{type(e).__name__}: {e}")
        return None
    strata = {s: sum(1 for _, sc, _ in meta if sc == s) for s in sorted({sc for _, sc, _ in meta})}
    return _finish(purpose, cfg, rows, n, f"{path} streamed twice: pass 1 keeps only script/intent, pass 2 only the "
                   "chosen rows; per script stratum round-robin over seeded intents", list(d["languages"]),
                   strata_sizes=strata, dropped_strata=[s for s in strata if s not in d["languages"]],
                   note="SYNTHETIC template data (card); test accuracy overstates real-world accuracy.")


# --------------------------------------------------------------------------- T10 sentiment
def _sentiment(purpose: str, cfg: dict, n: int) -> list[dict] | None:
    from metrics import has_bengali
    from prompts import T10_POLARITIES

    d = cfg["datasets"][purpose]
    pool = int(d["candidate_pool_per_label"])
    rows, stats = [], {}
    try:
        for lang in d["languages"]:
            src = d["sources"][lang]
            lmap = {int(k): v for k, v in src["label_map"].items()}
            tc, lc = src["text_column"], src["label_column"]
            if src["file"].endswith(".parquet"):
                pf = _open_parquet(src["id"], src["file"], revision=src.get("revision"))
                labels = _read_column(pf, lc)  # stratification column only

                def fetch(idxs, pf=pf, tc=tc, lc=lc):
                    return {i: r for i, r in zip(idxs, _read_rows(pf, idxs, [tc, lc]))}
            else:
                labels = []
                with _open_text(src["id"], src["file"], src.get("revision")) as f:  # pass 1: label column only
                    for r in csv.DictReader(f):
                        labels.append(r.get(lc))

                def fetch(idxs, src=src):
                    want, out = set(idxs), {}
                    with _open_text(src["id"], src["file"], src.get("revision")) as f:  # pass 2: chosen rows
                        for i, r in enumerate(csv.DictReader(f)):
                            if i in want:
                                out[i] = r
                    return out
            by_pol: dict[str, list[int]] = {}
            for i, v in enumerate(labels):
                try:
                    pol = lmap.get(int(float(v)))
                except (TypeError, ValueError):
                    pol = None
                if pol:
                    by_pol.setdefault(pol, []).append(i)
            pools = {}
            for pol in T10_POLARITIES:  # fixed seeded pool per label (independent of N -> prefix-stable)
                idx = list(by_pol.get(pol, []))
                _seed(cfg, purpose, lang, pol).shuffle(idx)
                pools[pol] = idx[:pool]
            recs = fetch(sorted({i for v in pools.values() for i in v}))
            groups, dropped = [], 0
            for pol in T10_POLARITIES:
                keep = []
                for i in pools[pol]:
                    t = (recs[i].get(tc) or "").strip()
                    script_ok = (not has_bengali(t)) if lang == "bl" else has_bengali(t)
                    if t and script_ok:
                        keep.append((i, pol, t, recs[i].get(lc)))
                    else:
                        dropped += 1
                groups.append(keep)
            short = src["id"].split("/")[-1].lower()
            for i, pol, t, orig in _round_robin(groups, n):
                rows.append({"sample_id": f"{short}:{i}", "language": lang, "text": t, "gold": pol,
                             "orig_label": str(orig), "source": src["id"]})
            stats[lang] = {"source": src["id"], "file": src["file"], "label_counts": {p: len(v) for p, v in by_pol.items()},
                           "pool_per_label": pool, "dropped_by_script_filter": dropped,
                           "label_map": {str(k): v for k, v in lmap.items()}}
    except Exception as e:  # noqa: BLE001
        _skip(purpose, d["id"], f"{type(e).__name__}: {e}")
        return None
    return _finish(purpose, cfg, rows, n, "bl: BnSentMix parquet branch, column-select `Label`; bn: SentNoB Test.csv "
                   "two-pass (label column, then chosen rows). Fixed seeded pool per polarity, script filter "
                   "(bl = no Bengali-script characters, bn = Bengali script), round-robin over polarities",
                   list(d["languages"]), per_language=stats,
                   mapping_note="Common polarity set {positive, negative, neutral}. BnSentMix 1/2/3 -> positive/"
                                "negative/neutral; label 4 (Mixed) excluded. SentNoB 1/2/0 -> positive/negative/neutral.")


# --------------------------------------------------------------------------- T11 Bar Council exam
def _bar_exam(purpose: str, cfg: dict, n: int) -> list[dict] | None:
    from prompts import BN_OPTION_LETTERS

    d = cfg["datasets"][purpose]
    repo = d["id"]
    try:
        groups, keep, n_skip, files = [], {}, 0, []
        for y in d["years"]:
            path = d["split"].format(year=y)
            files.append(path)
            data = json.loads(_read_bytes(repo, path).decode("utf-8"))  # one 100-item JSON array per paper
            idx = []
            for j, it in enumerate(data):
                ans = unicodedata.normalize("NFC", str(it.get("correct_answer") or "")).strip()
                opts = it.get("options") or {}
                if ans in BN_OPTION_LETTERS and all(k in opts for k in BN_OPTION_LETTERS):
                    idx.append(j)
                else:
                    n_skip += 1  # cancelled ('বাতিল') or malformed
            _seed(cfg, purpose, y).shuffle(idx)
            groups.append([(y, j) for j in idx])
            keep[y] = data
        pick = _round_robin(groups, n)
        rows = []
        for y, j in pick:
            it = keep[y][j]
            rows.append({"sample_id": f"{y}#{j}", "language": "bn", "subgroup": str(y),
                         "question_no": str(it.get("question_no")), "question": it["question_text"],
                         "options": [it["options"][k] for k in BN_OPTION_LETTERS],
                         "gold": unicodedata.normalize("NFC", str(it["correct_answer"])).strip()})
        keep.clear()  # only the chosen items are kept
    except Exception as e:  # noqa: BLE001
        _skip(purpose, repo, f"{type(e).__name__}: {e}")
        return None
    return _finish(purpose, cfg, rows, n, f"per-paper JSON arrays {files} reduced to the answer key for selection; "
                   "cancelled/malformed items skipped; round-robin over seeded papers; only chosen items kept", ["bn"],
                   skipped_items=n_skip)


# --------------------------------------------------------------------------- T12 NTREX translation
def _ntrex(purpose: str, cfg: dict, n: int) -> list[dict] | None:
    d = cfg["datasets"][purpose]
    repo, P = d["id"], int(d["prefix_lines"])
    try:
        def head(path):
            with _open_text(repo, path) as f:
                return [line.rstrip("\r\n") for line in itertools.islice(f, P)]

        bn, en = head(d["files"]["bn"]), head(d["files"]["en"])
        m = min(len(bn), len(en))
        ok = [i for i in range(m) if d["min_words"] <= len(en[i].split()) <= d["max_words"] and bn[i].strip()]
        _seed(cfg, purpose).shuffle(ok)
        rows = [{"sample_id": f"line{i}", "line": i, "en": en[i].strip(), "bn": bn[i].strip()} for i in ok[:n]]
    except Exception as e:  # noqa: BLE001
        _skip(purpose, repo, f"{type(e).__name__}: {e}")
        return None
    return _finish(purpose, cfg, rows, n, f"islice first {P} lines of {d['files']['bn']} and {d['files']['en']} "
                   f"(line i <-> line i); English length {d['min_words']}-{d['max_words']} words; seeded permutation",
                   ["pair"], prefix_lines=P, eligible_lines=len(ok),
                   note="Each row is used in both directions (language codes en2bn and bn2en).")


# --------------------------------------------------------------------------- T13 INCLUDE Bangladesh MCQ
def _include(purpose: str, cfg: dict, n: int) -> list[dict] | None:
    d = cfg["datasets"][purpose]
    repo = d["id"]
    try:
        path = next(f for f in _list_files(repo) if f.startswith(f"{d['config']}/{d['split']}")
                    and f.endswith(".parquet"))
        pf = _open_parquet(repo, path)
        countries = _read_column(pf, "country")  # filter column only
        idx = [i for i, c in enumerate(countries) if c == d["country"]]
        _seed(cfg, purpose).shuffle(idx)
        chosen = idx[:n]
        cols = ["domain", "subject", "level", "question", "option_a", "option_b", "option_c", "option_d", "answer"]
        rows = []
        for i, r in zip(chosen, _read_rows(pf, chosen, cols)):
            rows.append({"sample_id": f"{d['config']}_{d['split']}#{i}", "language": "bn", "subgroup": r["domain"],
                         "subject": r["subject"], "level": r["level"], "question": r["question"],
                         "options": [r[f"option_{x}"] for x in "abcd"], "gold": "ABCD"[int(r["answer"])]})
    except Exception as e:  # noqa: BLE001
        _skip(purpose, repo, f"{type(e).__name__}: {e}")
        return None
    return _finish(purpose, cfg, rows, n, f"column-select: read `country` only in {path}; seeded permutation of the "
                   f"{len(idx)} {d['country']} rows; read only chosen rows", ["bn"], pool_size=len(idx),
                   note="Random sample, no domain stratification (keeps the published domain mix).")


NEW_LOADERS = {"t4b": _indic_ocr, "t6b": _isl, "t7": _bnhtr, "t8": _bafco, "t9": _bankchat, "t10": _sentiment,
               "t11": _bar_exam, "t12": _ntrex, "t13": _include}


# --------------------------------------------------------------------------- public API
def load(purpose: str, cfg: dict | None = None, refresh: bool = False) -> list[dict] | None:
    """Return the cached sample for a purpose, sampling it (network) only if the cache is missing/stale."""
    cfg = cfg or load_config()
    if purpose in TASK_PURPOSES:
        n = task_n(cfg, purpose)
    else:
        n = tokenizer_n(cfg)
    if not refresh and _cached_ok(purpose, n):
        return read_cache(purpose)
    e = _manifest().get(purpose)
    if not refresh and e and e.get("status") == "skipped" and e.get("n_requested", n) == n:
        return None
    say(f"[data] sampling {purpose} (N={n})")
    fn = {
        "t1": lambda: _belebele("t1", cfg, n, n),
        "t2": lambda: _gmmlu("t2", cfg, n),
        "t3": lambda: _xlsum("t3", cfg, n),
        "t4": lambda: _bangla_ocr("t4", cfg, n),
        "t5": lambda: _cord("t5", cfg, n),
        "t6": lambda: _mvtec("t6", cfg, n),
        "l1_flores": lambda: _flores("l1_flores", cfg, n),
        "l1_belebele": lambda: _belebele("l1_belebele", cfg, n, tokenizer_n(cfg)),
        "l1_gmmlu": lambda: _gmmlu("l1_gmmlu", cfg, min(n, cfg["tokenizer_max_sample_size"])),
        **{t: (lambda t=t: NEW_LOADERS[t](t, cfg, n)) for t in NEW_LOADERS},
    }[purpose]
    rows = fn()
    if rows is not None:
        _manifest_entry = _manifest()[purpose]
        _manifest_entry["n_requested"] = n
        _save_manifest_entry(purpose, _manifest_entry)
        say(f"[data] {purpose}: cached {len(rows)} sampled rows")
    return rows


def describe_schema(purpose: str) -> None:
    """Print only keys, the row count, and ONE example value per key truncated to 60 chars."""
    rows = read_cache(purpose)
    if not rows:
        say(f"{purpose}: no cache")
        return
    say(f"{purpose}: n={len(rows)}")
    for k, v in rows[0].items():
        say(f"  {k}: {type(v).__name__} e.g. {str(v)[:60]!r}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--purposes", "--tasks", dest="purposes", default=",".join(ALL_PURPOSES),
                    help="comma list (e.g. --tasks t4b,t6b,t7,t8,t9,t10,t11,t12,t13)")
    ap.add_argument("--refresh", action="store_true", help="re-sample (same seed) even if cached")
    ap.add_argument("--schema", action="store_true", help="print schema summary of the cache (no data rows)")
    a = ap.parse_args()
    cfg = load_config()
    for p in [x for x in a.purposes.split(",") if x]:
        if a.schema:
            describe_schema(p)
        else:
            load(p, cfg, refresh=a.refresh)


if __name__ == "__main__":
    main()

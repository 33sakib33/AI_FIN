"""Layer 3: task feasibility runs (Section 8) + the suite-wide --dry-run plan (Section 1.4).

  python run_tasks.py --dry-run            # resolve tags/dataset IDs, print plan, query count, wall-clock estimate
  python run_tasks.py --smoke              # N=2, LFM3-1.7B + LFM3-VL-2B, all applicable tasks -> results/smoke/
  python run_tasks.py [--models a,b] [--tasks t1,t2]

Resumable: rows already present in results/raw/requests.csv (same key) are skipped. The dry run reports, per plan
row, the planned queries, those already done (same cell in the raw log) and the new ones still to run.
Output to stdout: one line per (layer, model, task, language[, think]) batch. Everything else goes to disk.
"""
from __future__ import annotations

import argparse
import sys
import time
from collections import Counter

import load_public_datasets as lpd
from bench_common import (CACHE_DIR, LANG_LABELS, RESULTS_DIR, RawLog, append_manifest_run, clamp, lang_n,
                          load_config, load_run_manifest, new_run_id, results_dir, say, seeded_rng, task_n,
                          think_variants, tokenizer_n, usable_models)
from metrics import (T10_SYNONYMS, cer_wer, rouge_l, score_label, score_ocr, score_t1, score_t2, score_t5, score_t6,
                     score_t8, score_t11, score_t12, score_t13)
from prompts import T6B_CLASSES, T6B_CLASSES_BN, T9_INTENTS, T10_POLARITIES, TASK_LANGS, render, template_only
from session import BatchStats, Session

LEGACY_TASKS = ["t1", "t2", "t3", "t4", "t5", "t6"]
NEW_TASKS = ["t4b", "t6b", "t7", "t8", "t9", "t10", "t11", "t12", "t13"]   # Bangladesh task set (1 Nov 2026)
ALL_TASKS = LEGACY_TASKS + NEW_TASKS
TEXT_TASKS = {"t1", "t2", "t3", "t9", "t10", "t11", "t12", "t13"}
OCR_TASKS = {"t4", "t4b", "t7"}  # plain transcription: the only tasks an OCR-only model can run
SMOKE_MODELS = ["lfm3_1p7b", "lfm3_vl_2b"]
T6B_SYNONYMS = {bn: en for en, bn in T6B_CLASSES_BN.items()}


# --------------------------------------------------------------------------- applicability / plan
def _legacy_applicable(cfg: dict, m: dict) -> list[str]:
    if m.get("engine") == "easyocr":
        return ["t4"] + (["t5"] if cfg.get("ocr_models_run_t5") else [])
    mod = m.get("modality")
    if mod == "ocr":
        return ["t4"] + (["t5"] if cfg.get("ocr_models_run_t5") else [])
    if mod == "text":
        return ["t1", "t2", "t3"]
    return list(LEGACY_TASKS)


def applicable_tasks(cfg: dict, m: dict) -> list[str]:
    """Legacy tasks keep their modality rule. A dataset with `models:` runs only on those keys (and only where the
    modality allows it: text models never get image tasks, OCR-only models only plain-transcription tasks)."""
    legacy = set(_legacy_applicable(cfg, m))
    out = []
    for t in ALL_TASKS:
        d = cfg["datasets"].get(t)
        if d is None:
            continue
        allowed = d.get("models")
        if allowed is None:
            if t in legacy:
                out.append(t)
            continue
        mod = m.get("modality")
        if m["key"] not in allowed or m.get("engine") == "easyocr":
            continue
        if (mod == "text" and t not in TEXT_TASKS) or (mod == "ocr" and t not in OCR_TASKS):
            continue
        out.append(t)
    return out


def l3_think(m: dict) -> list[bool]:
    if m.get("engine") == "easyocr":
        return [False]
    if not m.get("caps_known", True):  # not pulled yet: upper bound from config
        v = m.get("think_l3", [False])
        return [False, True] if v == "auto" else [bool(x) for x in v]
    return think_variants(m, "think_l3") or [False]


def task_think(cfg: dict, task: str, m: dict) -> list[bool]:
    """Thinking variants for one task: `think: false` in the dataset entry forces thinking off."""
    if (cfg["datasets"].get(task) or {}).get("think") is False:
        return [False]
    return l3_think(m)


def sample_n(cfg: dict, task: str, smoke: bool, think: bool = False, lang: str | None = None) -> int:
    """Rows per language. Thinking-on runs use a smaller prefix of the same seeded sample (6 h budget)."""
    if smoke:
        return 2
    n = lang_n(cfg, task, lang) if lang else task_n(cfg, task)
    if think:
        n = min(n, int(cfg["anchor_think_sample_size"] if task == "t2" else cfg["think_sample_size"]))
    return n


def multi_n(cfg: dict, n: int, smoke: bool) -> int:
    return 1 if smoke else min(int(cfg["t3_multi_passage_samples"]), max(1, n // 2))


def n_items(cfg: dict, task: str, smoke: bool, think: bool = False, lang: str | None = None) -> int:
    n = sample_n(cfg, task, smoke, think, lang)
    return n + multi_n(cfg, n, smoke) if task == "t3" else n


def plan_l3(cfg: dict, models: list[dict], tasks: list[str], smoke: bool, ds_status: dict | None = None) -> list[dict]:
    plan = []
    for m in models:
        for t in applicable_tasks(cfg, m):
            if t not in tasks:
                continue
            skipped = ds_status and ds_status.get(t, {}).get("status") not in (None, "ok")
            for think in task_think(cfg, t, m):
                for lang in TASK_LANGS[t]:
                    plan.append({"layer": "L3", "model": m["key"], "task": t, "language": lang,
                                 "n": 0 if skipped else n_items(cfg, t, smoke, think, lang), "repeats": 1,
                                 "concurrency": 1, "think": think, "note": "dataset not ok: skipped" if skipped else ""})
    return plan


def done_counts(raw_dir) -> Counter:
    """Done measure rows per cell (layer, model, task, language, think, concurrency) from the raw log keys.
    Samples are prefix-stable, so a cell's done rows are a subset of its planned items."""
    c: Counter = Counter()
    for (layer, model, task, language, _sid, think, conc, _rep) in RawLog(raw_dir).done:
        c[(layer, model, task, language, think, conc)] += 1
    return c


def _cell(p: dict) -> tuple:
    return (p["layer"], p["model"], p["task"], p["language"], "true" if p["think"] else "false",
            str(p.get("concurrency", 1)))


def measured_seconds(cfg: dict, p: dict, large: bool) -> float:
    """Timing-calibrated wall-clock for one plan row (mean e2e measured on this machine)."""
    ms = cfg["measured_s_per_query"]
    if p["think"]:
        base = ms["thinking_large"] if large else ms["thinking"]
    else:
        base = ms["large"] if large else ms["default"]
    if p["task"] in ("t4", "t4b") and not p["think"]:
        base += 0.5 * ms["ocr_page_extra"]  # half of T4 items are full pages; t4b multi-line blocks (same allowance)
    if p["task"].startswith("L2_ctx"):
        base += int(p["task"][len("L2_ctx"):]) / 1000 * ms["per_1k_prompt_tokens"]
    if p.get("part") == "vl":
        base += 8  # fresh model load before each VL calibration request
    k = p.get("concurrency", 1)
    if k > 1:  # k requests run in parallel: time per batch, not per request
        return p["repeats"] * base * (1 + 0.25 * (k - 1))
    return p["n"] * p["repeats"] * base


def print_plan(cfg: dict, l2: list[dict], l3: list[dict], l1: dict | None = None,
               models: list[dict] | None = None, done: Counter | None = None) -> int:
    """Plan table + totals. `done` (cell -> done rows) splits each row's planned queries into done and new.
    The query cap counts ALL planned queries (done + new, L2 + L3; spec Section 1.4, unchanged). The wall-clock
    budget applies to the NEW queries only (a resumed run skips done keys)."""
    if l1:
        say(f"[plan] L1 tokenizer study (CPU): {l1['tokenizers']} tokenizers x {l1['corpora']} corpora, "
            f"N={l1['n']} aligned rows per corpus (cap {cfg['tokenizer_max_sample_size']}); 0 GPU queries")
    large = {m["key"]: bool(m.get("large")) for m in (models or cfg["models"])}
    done = done or Counter()
    total, secs, msecs, batches = 0, 0.0, 0.0, set()
    new_total, new_msecs, new_batches = 0, 0.0, set()
    per_layer = {"L2": [0, 0], "L3": [0, 0]}
    per_task: dict[str, list[int]] = {}
    for p in l2 + l3:
        q = p["n"] * p["repeats"]
        d = min(q, done.get(_cell(p), 0))
        new = q - d
        total += q
        new_total += new
        per_layer.setdefault(p["layer"], [0, 0])
        per_layer[p["layer"]][0] += q
        per_layer[p["layer"]][1] += new
        if p["layer"] == "L3":
            pt = per_task.setdefault(p["task"], [0, 0])
            pt[0] += q
            pt[1] += new
        secs += q * (cfg["dry_run_s_per_query_thinking"] if p["think"] else cfg["dry_run_s_per_query"])
        ms = measured_seconds(cfg, p, large.get(p["model"], False))
        msecs += ms
        batches.add((p["layer"], p["model"], p.get("concurrency", 1)))
        if new:
            new_msecs += ms * new / q
            new_batches.add((p["layer"], p["model"], p.get("concurrency", 1)))
        say(f"[plan] {p['layer']} {p['model']:<12} {p['task']:<22} {p['language']:<7} N={p['n']:<4} "
            f"rep={p['repeats']} k={p.get('concurrency', 1)} think={str(p['think']).lower():<5} q={q:<4} "
            f"done={d:<4} new={new}" + (f" ({p['note']})" if p.get("note") else ""))
    overhead = len(batches) * (2 * cfg["idle_baseline_s"] + cfg["rest_between_batches_s"])
    secs += overhead
    msecs += len(batches) * cfg["measured_s_per_query"]["per_model_batch_overhead"]
    new_msecs += len(new_batches) * cfg["measured_s_per_query"]["per_model_batch_overhead"]
    for t, (q, new) in per_task.items():
        say(f"[plan] L3 task {t:<4} planned={q:<5} done={q - new:<5} new={new}")
    say(f"[plan] TOTAL queries={total} (L2={per_layer['L2'][0]}, L3={per_layer['L3'][0]}); "
        f"max_total_queries={cfg['max_total_queries']}")
    say(f"[plan] already done (raw-log keys, skipped on resume)={total - new_total} "
        f"(L2={per_layer['L2'][0] - per_layer['L2'][1]}, L3={per_layer['L3'][0] - per_layer['L3'][1]}); "
        f"NEW queries to run={new_total} (L2={per_layer['L2'][1]}, L3={per_layer['L3'][1]})")
    say(f"[plan] wall-clock estimate, all planned (spec rule: 20 s/query, 60 s/query thinking) ~{secs / 3600:.1f} h")
    say(f"[plan] wall-clock estimate, all planned (timing-calibrated, measured on this machine) ~{msecs / 3600:.1f} h")
    say(f"[plan] wall-clock estimate, NEW queries only (timing-calibrated) ~{new_msecs / 3600:.1f} h; "
        f"budget {cfg['wall_clock_budget_h']} h")
    if total > cfg["max_total_queries"]:
        say("[plan] ABORT: total exceeds max_total_queries. Cut models or tasks in config.yaml.")
        return 3
    if new_msecs / 3600 > cfg["wall_clock_budget_h"]:
        say("[plan] ABORT: calibrated estimate exceeds wall_clock_budget_h. Reduce think_sample_size, "
            "anchor sizes or models in config.yaml.")
        return 4
    return 0


# --------------------------------------------------------------------------- items
def _o200k():
    try:
        import tiktoken

        return tiktoken.get_encoding("o200k_base")
    except Exception:  # noqa: BLE001
        return None


def _stratified(rows: list[dict], key, n: int) -> list[dict]:
    """First n rows taken round-robin across strata (keeps balance when a smaller prefix is used)."""
    groups: dict = {}
    for r in rows:
        groups.setdefault(key(r), []).append(r)
    out, i = [], 0
    while len(out) < n and any(i < len(g) for g in groups.values()):
        for g in groups.values():
            if i < len(g) and len(out) < n:
                out.append(g[i])
        i += 1
    return out


def build_items(cfg: dict, task: str, rows: list[dict], smoke: bool, think: bool = False) -> list[dict]:
    """Items: {sample_id, language, row(for render), gold, subgroup, reference}. Languages interleaved.

    Thinking-on runs use a smaller prefix (sample_n) of the same seeded sample, so every think item also
    has a think-off counterpart.
    """
    n = sample_n(cfg, task, smoke, think)
    items = []
    rng = seeded_rng(cfg, f"L3-{task}")
    img = lambda r: str(CACHE_DIR.parent / r["image_path"])  # noqa: E731
    if task in ("t1", "t2"):
        # per-language N (t1 bn_latn stays at its 16 done rows while en/bn grow to 30; same first-N rows)
        ln = {l: sample_n(cfg, task, smoke, think, l) for l in TASK_LANGS[task]}
        for i, r in enumerate(rows[:n]):
            langs = [l for l in TASK_LANGS[task] if r.get(l) and i < ln[l]]
            rng.shuffle(langs)
            items += [{"sample_id": r["sample_id"], "language": l, "row": r[l], "gold": r["gold"]} for l in langs]
    elif task in ("t4b", "t7"):
        for r in rows[:n]:
            items.append({"sample_id": r["sample_id"], "language": "bn", "row": {"image_path": img(r)},
                          "reference": r["reference"]})
    elif task == "t6b":
        for r in rows[:n]:  # the same images in both prompt languages
            langs = ["en", "bn"]
            rng.shuffle(langs)
            for l in langs:
                items.append({"sample_id": r["sample_id"], "language": l, "subgroup": r["subgroup"],
                              "row": {"image_path": img(r)}, "gold": r["gold"]})
    elif task in ("t8", "t9", "t10"):
        by_lang = {l: [r for r in rows if r["language"] == l][: sample_n(cfg, task, smoke, think, l)]
                   for l in TASK_LANGS[task]}
        for i in range(max((len(v) for v in by_lang.values()), default=0)):
            langs = [l for l in TASK_LANGS[task] if i < len(by_lang[l])]
            rng.shuffle(langs)
            for l in langs:
                r = by_lang[l][i]
                if task == "t8":
                    items.append({"sample_id": r["sample_id"], "language": l,
                                  "row": {"image_path": img(r), "key": r["key"]}, "gold": r["value"]})
                else:
                    items.append({"sample_id": r["sample_id"], "language": l, "row": {"text": r["text"]},
                                  "gold": r["gold"]})
    elif task in ("t11", "t13"):
        for r in rows[:n]:
            items.append({"sample_id": r["sample_id"], "language": "bn", "subgroup": r.get("subgroup"),
                          "row": {"question": r["question"], "options": r["options"]}, "gold": r["gold"]})
    elif task == "t12":
        for r in rows[:n]:  # the same sentences in both directions; language column = direction
            dirs = ["en2bn", "bn2en"]
            rng.shuffle(dirs)
            for dct in dirs:
                src, tgt = ("en", "bn") if dct == "en2bn" else ("bn", "en")
                items.append({"sample_id": r["sample_id"], "language": dct, "subgroup": dct,
                              "row": {"text": r[src]}, "reference": r[tgt]})
    elif task == "t3":
        by_lang = {l: [r for r in rows if r["language"] == l][:n] for l in ("en", "bn")}
        for i in range(n):
            langs = [l for l in ("en", "bn") if i < len(by_lang[l])]
            rng.shuffle(langs)
            for l in langs:
                r = by_lang[l][i]
                items.append({"sample_id": f"single:{r['id']}", "language": l, "subgroup": "single",
                              "row": {"text": r["text"], "mode": "single"}, "reference": r["summary"]})
        n_multi = multi_n(cfg, n, smoke)
        enc, target = _o200k(), cfg["t3_multi_passage_target_tokens"]
        for i in range(n_multi):
            for l in ("en", "bn"):
                arts = by_lang[l]
                if not arts:
                    continue
                text, refs, j = "", [], i
                while (len(enc.encode(text)) if enc else len(text) // 4) < target and j < i + len(arts):
                    a = arts[j % len(arts)]
                    text += ("\n\n" if text else "") + a["text"]
                    refs.append(a["summary"])
                    j += 1
                if enc:
                    ids = enc.encode(text)
                    text = enc.decode(ids[:target]) if len(ids) > target else text
                items.append({"sample_id": f"multi{i}", "language": l, "subgroup": "multi_passage_~1200tok",
                              "row": {"text": text, "mode": "multi"}, "reference": " ".join(refs)})
    elif task == "t4":
        n_line = n // 2
        lines = [r for r in rows if r["subgroup"] == "line"][:n_line]
        pages = [r for r in rows if r["subgroup"] == "page"][: n - n_line]
        for r in lines + pages:
            items.append({"sample_id": r["sample_id"], "language": "bn", "subgroup": r["subgroup"],
                          "row": {"image_path": str(CACHE_DIR.parent / r["image_path"])}, "reference": r["reference"]})
    elif task == "t5":
        for r in rows[:n]:
            items.append({"sample_id": r["sample_id"], "language": "en",
                          "row": {"image_path": str(CACHE_DIR.parent / r["image_path"])}, "gold": r["gt_parse"]})
    elif task == "t6":
        # round-robin over (category, good/defect) so any prefix stays balanced
        pick = _stratified(rows, lambda r: (r["subgroup"], r["defect"]), n)
        for r in pick:
            langs = ["en", "bn"]
            rng.shuffle(langs)
            for l in langs:
                items.append({"sample_id": r["sample_id"], "language": l, "subgroup": r["subgroup"],
                              "row": {"image_path": str(CACHE_DIR.parent / r["image_path"])}, "gold": r["defect"]})
    return items


def score_item(task: str, item: dict, content: str) -> dict:
    if task == "t1":
        return score_t1(content, item["gold"]) | {"score_metric": "accuracy"}
    if task == "t2":
        return score_t2(content, item["gold"]) | {"score_metric": "accuracy"}
    if task == "t3":
        s, how = rouge_l(content, item["reference"], item["language"])
        return {"score": s, "score_metric": how, "parse_fail": 0}
    if task == "t4":
        cer, wer = cer_wer(content, item["reference"])
        return {"score": cer, "score_metric": "cer_grapheme", "score2": wer, "score2_metric": "wer", "parse_fail": 0}
    if task == "t5":
        return score_t5(content, item["gold"]) | {"score_metric": "field_f1"}
    if task == "t6":
        return score_t6(content, item["gold"]) | {"score_metric": "accuracy"}
    if task in ("t4b", "t7"):
        return score_ocr(content, item["reference"]) | {"score_metric": "cer_grapheme"}
    if task == "t6b":
        return score_label(content, item["gold"], "fault_type", T6B_CLASSES, T6B_SYNONYMS) | {"score_metric": "accuracy"}
    if task == "t8":
        return score_t8(content, item["gold"]) | {"score_metric": "token_f1"}
    if task == "t9":
        return score_label(content, item["gold"], "intent", T9_INTENTS) | {"score_metric": "accuracy"}
    if task == "t10":
        return score_label(content, item["gold"], "sentiment", T10_POLARITIES, T10_SYNONYMS) | {"score_metric": "accuracy"}
    if task == "t11":
        return score_t11(content, item["gold"]) | {"score_metric": "accuracy"}
    if task == "t12":
        return score_t12(content, item["reference"]) | {"score_metric": "chrf"}
    if task == "t13":
        return score_t13(content, item["gold"]) | {"score_metric": "accuracy"}
    raise ValueError(task)


def write_prompt_templates() -> None:
    d = RESULTS_DIR / "prompt_templates"
    d.mkdir(parents=True, exist_ok=True)
    for t, langs in TASK_LANGS.items():
        body = "\n\n".join(f"### language={l}\n{template_only(t, l)}" for l in langs)
        (d / f"{t}.txt").write_text(body + "\n", encoding="utf-8")
    from prompts import T2_TEMPLATE

    (d / "t2.txt").write_text(
        "# Global-MMLU-Lite zero-shot template (identical for en and bn; options rendered A-D)\n"
        "# Sent via /api/chat as a single user message; temperature=0, seed=42; think=false unless noted.\n"
        "# Answer extraction: leading letter > 'answer is X' > last standalone A-D; num_predict=256.\n\n"
        + T2_TEMPLATE + "\n", encoding="utf-8")


# --------------------------------------------------------------------------- run
def run_model(s: Session, m: dict, tasks: list[str], smoke: bool) -> None:
    cfg = s.cfg
    todo = [t for t in applicable_tasks(cfg, m) if t in tasks]
    todo.sort(key=lambda t: cfg["datasets"][t]["num_ctx"])  # stable: groups equal num_ctx (fewer model reloads)
    data = {}
    for t in todo:
        rows = lpd.load(t, cfg)
        if rows is None:
            say(f"L3 {m['key']} {t}: dataset unavailable (see sample_manifest.json); skipped")
            continue
        data[t] = rows
    if not data:
        return
    first_ctx = cfg["datasets"][next(iter(data))]["num_ctx"]
    s.begin_model(m, first_ctx)
    cur_ctx = first_ctx
    for t, rows in data.items():
        dcfg = cfg["datasets"][t]
        for think in task_think(cfg, t, m):
            items = build_items(cfg, t, rows, smoke, think)
            ctx = dcfg.get("num_ctx_think", dcfg["num_ctx"]) if think else dcfg["num_ctx"]
            if ctx != cur_ctx:
                s.warmup(m, ctx)  # num_ctx change reloads the model -> new warm-up
                cur_ctx = ctx
            stats: dict = {}
            for it in items:
                key = dict(layer="L3", model=m["key"], task=t, language=it["language"], sample_id=it["sample_id"],
                           think=think, concurrency=1, repeat=0)
                if s.raw.is_done(**key):
                    continue
                p = render(t, it["language"], it["row"], m)
                npred = dcfg.get("num_predict_think", dcfg["num_predict"]) if think else dcfg["num_predict"]
                row, res = s.request(m, task=t, sector=dcfg["sector"], language=it["language"],
                                     sample_id=it["sample_id"], think=think, concurrency=1, repeat=0,
                                     num_ctx=ctx, num_predict=npred, text=p["text"],
                                     images=p["images"], fmt=p["format"])
                row["subgroup"] = it.get("subgroup")
                if row["status"] == "ok":
                    row.update(score_item(t, it, res.get("content", "")))
                s.raw.write(row, content=res.get("content"), thinking=res.get("thinking"))
                stats.setdefault(it["language"], BatchStats()).add(row)
            for lang, st in stats.items():
                label = LANG_LABELS[lang] if lang == "bn_latn" else lang
                say(st.line(f"L3 {m['key']} {t} {label} think={str(think).lower()}"))
    s.end_model(m)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--models", default="")
    ap.add_argument("--tasks", default=",".join(ALL_TASKS))
    ap.add_argument("--quiet-agent", action=argparse.BooleanOptionalAction, default=True)
    ap.add_argument("--idle-s", type=float, default=None, help="smoke only: shorter idle baselines")
    a = ap.parse_args()
    cfg = load_config()
    tasks = [t for t in a.tasks.split(",") if t]
    only = [x for x in a.models.split(",") if x] or (SMOKE_MODELS if a.smoke else None)
    if a.idle_s is not None and not a.smoke:
        raise SystemExit("--idle-s is only allowed with --smoke")

    if a.dry_run:
        import calibrate_energy
        import verify_env
        from bench_common import Ollama

        say("[dry-run] resolving model tags and dataset IDs (no data is downloaded)")
        client = Ollama(cfg["ollama_url"])
        manifest = {"models": verify_env.resolve_models(cfg, client, pull=False, load_test=False)}
        from bench_common import RUN_MANIFEST
        import json

        if RUN_MANIFEST.exists():  # carry over load-test failures (e.g. unsupported architecture) from verify_env
            prev = json.loads(RUN_MANIFEST.read_text(encoding="utf-8")).get("models", {})
            for k, e in manifest["models"].items():
                p = prev.get(k, {})
                if p.get("tag") == e.get("tag") and p.get("load_test") == "error":
                    e["status"] = p["status"] if p["status"] != "ok" else "load_failed"
        for k, e in manifest["models"].items():
            say(f"[dry-run] model {k:<14} {e['status']:<16} {e.get('tag')} local={e.get('local')}")
        ds = verify_env.resolve_datasets(cfg)
        for k, e in ds.items():
            say(f"[dry-run] dataset {k:<8} {e['status']:<16} {e['id']}")
        models = usable_models(cfg, manifest, only, require_local=False, report=False)
        l2 = calibrate_energy.plan_l2(cfg, models, calibrate_energy.DEFAULT_PARTS + ["concurrency"], a.smoke)
        easy = usable_models(cfg, manifest, only, engine="easyocr", report=False)
        for m in easy:
            m["caps_known"] = True
        l3 = plan_l3(cfg, models + easy, tasks, a.smoke, ds)
        n_tok = len(cfg["tokenizer_repos"]) + len(cfg["proxy_tokenizers"])
        done = done_counts(results_dir(a.smoke) / "raw")
        rc = print_plan(cfg, l2, l3, {"tokenizers": n_tok, "corpora": 5, "n": tokenizer_n(cfg)}, models + easy, done)
        sys.exit(rc)

    manifest = load_run_manifest()
    models = usable_models(cfg, manifest, only)
    rc = print_plan(cfg, [], plan_l3(cfg, models, tasks, a.smoke), done=done_counts(results_dir(a.smoke) / "raw")) \
        if not a.quiet_agent else 0
    if rc:
        sys.exit(rc)
    write_prompt_templates()
    rdir = results_dir(a.smoke)
    raw = RawLog(rdir / "raw")
    run_id = new_run_id("L3-smoke" if a.smoke else "L3")
    s = Session(cfg, raw, run_id, "L3", idle_s=a.idle_s)
    started = time.strftime("%Y-%m-%dT%H:%M:%S")
    order = list(models)
    seeded_rng(cfg, "L3-model-order").shuffle(order)
    for m in order:
        run_model(s, m, tasks, a.smoke)
    append_manifest_run({"run_id": run_id, "layer": "L3", "smoke": a.smoke, "tasks": tasks,
                         "models": [m["key"] for m in order], "start": started,
                         "end": time.strftime("%Y-%m-%dT%H:%M:%S"), "telemetry_source": s.tele.source,
                         "idle_baseline_s": s.idle_s})


if __name__ == "__main__":
    main()

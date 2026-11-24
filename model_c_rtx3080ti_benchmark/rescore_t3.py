"""Offline re-scoring of T3 (XL-Sum) summaries: ROUGE-L with a whitespace tokenizer and chrF, en and bn.

Streams results/raw/responses.jsonl READ-ONLY (one line at a time, never printed) and writes
results/t3_rescored.csv: row key (run_id + Section 9 key fields) + rougeL_ws + chrf. Raw logs are never rewritten.
References come from the cached T3 sample (hf_slice_cache/t3/rows.jsonl, no network), rebuilt with the same
`run_tasks.build_items` used at run time (separately for thinking off/on and for smoke, because multi-passage
references depend on the prefix length).

  python rescore_t3.py [--smoke]          # --smoke: results/smoke/ in, results/smoke/t3_rescored.csv out

Metrics (metrics.py): rougeL_ws = ROUGE-L F1 over whitespace tokens after NFC, lowercasing and punctuation removal
(no stemming, identical for en and bn); chrf = sentence chrF2 on a 0-100 scale (sacrebleu definition).
analyze_and_export.py merges this file into task_quality.csv as metrics rougeL_ws_{en,bn} and chrf_{en,bn}.
"""
from __future__ import annotations

import argparse
import csv
import json

import load_public_datasets as lpd
from bench_common import KEY_FIELDS, load_config, results_dir, say
from metrics import chrf, rouge_l_ws

OUT_COLUMNS = ["run_id"] + list(KEY_FIELDS) + ["subgroup", "rougeL_ws", "chrf", "ref_found"]


def references(cfg: dict, smoke: bool) -> dict:
    """(language, sample_id, think) -> (reference, subgroup), rebuilt from the cached sample."""
    from run_tasks import build_items

    rows = lpd.read_cache("t3")
    if not rows:
        raise SystemExit("hf_slice_cache/t3/rows.jsonl missing: run `python load_public_datasets.py --tasks t3`.")
    out = {}
    for think in (False, True):
        for it in build_items(cfg, "t3", rows, smoke, think):
            out[(it["language"], str(it["sample_id"]), "true" if think else "false")] = (it["reference"],
                                                                                         it.get("subgroup"))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    cfg = load_config()
    rdir = results_dir(a.smoke)
    src = rdir / "raw" / "responses.jsonl"
    if not src.exists():
        raise SystemExit(f"{src} not found")
    refs = references(cfg, a.smoke)
    latest: dict[tuple, dict] = {}
    n_lines = 0
    with open(src, encoding="utf-8") as f:  # read-only stream
        for line in f:
            n_lines += 1
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if rec.get("layer") != "L3" or rec.get("task") != "t3" or rec.get("phase") != "measure":
                continue
            key = tuple(str(rec.get(k)) for k in ("run_id",) + KEY_FIELDS)
            latest[key] = {"run_id": rec.get("run_id"), **{k: rec.get(k) for k in KEY_FIELDS},
                           "_content": rec.get("content") or ""}
    out_rows, missing = [], 0
    for r in latest.values():
        ref = refs.get((r["language"], str(r["sample_id"]), str(r["think"]).lower()))
        content = r.pop("_content")
        if ref is None:
            missing += 1
            out_rows.append(r | {"subgroup": "NA", "rougeL_ws": "NA", "chrf": "NA", "ref_found": 0})
            continue
        rl, cf = rouge_l_ws(content, ref[0]), chrf(content, ref[0])
        out_rows.append(r | {"subgroup": ref[1], "rougeL_ws": "NA" if rl is None else f"{rl:.6f}",
                             "chrf": "NA" if cf is None else f"{cf:.4f}", "ref_found": 1})
    dst = rdir / "t3_rescored.csv"
    with open(dst, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=OUT_COLUMNS)
        w.writeheader()
        w.writerows(out_rows)
    say(f"[rescore_t3] read {n_lines} response lines; T3 measure rows re-scored={len(out_rows) - missing}, "
        f"reference not found={missing} -> {dst}")


if __name__ == "__main__":
    main()

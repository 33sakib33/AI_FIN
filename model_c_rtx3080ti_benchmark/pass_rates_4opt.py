"""Item-level pass rates for the four-option cost model (aggregates only).

Streams results/raw/requests.csv READ-ONLY with the csv module (never loads or prints rows) and applies the success
rules of inputs/task_registry.csv to each L3 item: layer=L3, phase=measure, status=ok, think=false. Writes one row
per model x task x subgroup x language x rule to results/task_pass_rates.csv, plus run dates and L3 e2e means used
only as a cross-check (rows measured after the localhost-wait fix date in cost_inputs_4opt.yaml).

  python pass_rates_4opt.py

Rules: correct -> score == 1; '<metric><=x' / '<metric>>=x' -> item score compared with x; none -> no pass rate.
The rule is applied to the item `score` (correctness 1/0; CER for OCR; token F1 for t8; chrF 0-100 for t12);
metric_mismatch only counts items whose score_metric does not start with the registry success_metric prefixes.
pass_rate = n_success / n_scored (scored items only); n_ok and n_requests are reported alongside.
macro_f1 (tasks whose quality_metric_2 is macro_f1): macro-F1 over the gold label set from pred_label / gold_label;
a missing prediction counts as an error.
"""
from __future__ import annotations

import csv
import math
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import yaml

from cost_model_4opt import (ROOT, _prefixes, as_bool, item_success, macro_f1, parse_rule, read_csv_commented,
                             rule_variants)

RAW = ROOT / "results" / "raw" / "requests.csv"
OUT = ROOT / "results" / "task_pass_rates.csv"


def _f(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(v) else v


def _date(ts):
    v = _f(ts)
    return datetime.fromtimestamp(v, tz=timezone.utc).strftime("%Y-%m-%d") if v is not None else None


def load_rules() -> dict:
    reg = read_csv_commented(ROOT / "inputs" / "task_registry.csv")
    ci = yaml.safe_load((ROOT / "inputs" / "cost_inputs_4opt.yaml").read_text(encoding="utf-8")) or {}
    opt = (ci.get("pass_rules") or {}).get("generative_optional_threshold") or {}
    opt_on = as_bool(opt.get("enabled")) is True
    rules = {}
    for r in ([] if reg is None else reg.to_dict("records")):
        rv = rule_variants(r)
        if opt_on and not rv:
            thr = _f((opt.get(r["task"]) or {}).get("value"))
            if thr is not None:
                rv = [("optional", f"{(_prefixes(r.get('success_metric')) or ['score'])[0].lower()}>={thr:g}")]
        rules[r["task"]] = {"metric": str(r.get("success_metric") or ""), "variants": rv,
                            "metric_prefixes": _prefixes(r.get("success_metric")),
                            "quality_prefixes": _prefixes(r.get("quality_metric")) or _prefixes(r.get("success_metric")),
                            "macro_f1": "macro_f1" in _prefixes(r.get("quality_metric_2"))}
    fix = (ci.get("model_c") or {}).get("localhost_wait_fixed_date") or {}
    return {"rules": rules, "fix_date": fix.get("value")}


def main():
    cfg = load_rules()
    rules, fix_date = cfg["rules"], cfg["fix_date"]
    agg = defaultdict(lambda: {"n_requests": 0, "n_ok": 0, "n_scored": 0, "metric_mismatch": 0, "sum_score": 0.0,
                               "succ": defaultdict(int), "dates": set(), "runs": set(), "e2e": [], "e2e_post": [],
                               "labels": []})
    n_seen = n_bad = 0
    with open(RAW, newline="", encoding="utf-8") as f:   # read-only stream
        rd = csv.DictReader(f)
        while True:
            try:
                r = next(rd)
            except StopIteration:
                break
            except csv.Error:
                n_bad += 1
                continue
            if r.get("layer") != "L3" or r.get("phase") != "measure" or str(r.get("think")).lower() != "false":
                continue
            n_seen += 1
            key = (r.get("model"), r.get("task"), r.get("subgroup") or "all", r.get("language"))
            a = agg[key]
            a["n_requests"] += 1
            if r.get("status") != "ok":
                continue
            a["n_ok"] += 1
            d = _date(r.get("t_start_unix"))
            if d:
                a["dates"].add(d)
            a["runs"].add(r.get("run_id") or "")
            e2e = _f(r.get("e2e_s"))
            if e2e is not None:
                a["e2e"].append(e2e)
                if fix_date and d and d >= str(fix_date):
                    a["e2e_post"].append(e2e)
            rule = rules.get(key[1])
            if rule and rule["macro_f1"]:
                a["labels"].append((r.get("pred_label"), r.get("gold_label")))
            s = _f(r.get("score"))
            metric = r.get("score_metric") or ""
            if s is None:
                continue
            if rule and rule["metric_prefixes"] and not any(metric.startswith(p) for p in rule["metric_prefixes"]):
                a["metric_mismatch"] += 1   # diagnostic only: the rule still applies to `score`
            a["n_scored"] += 1
            a["sum_score"] += s
            for role, rs in (rule["variants"] if rule else []):
                if item_success(parse_rule(rs), s):
                    a["succ"][role] += 1
    # pooled 'all' row per model x task x language when the raw rows carry subgroup labels (task_quality.csv pools
    # some tasks across subgroups; the cost model looks up whichever level its Model C row uses)
    pooled = defaultdict(list)
    for (m, t, sg, lang), a in agg.items():
        if sg != "all":
            pooled[(m, t, "all", lang)].append(a)
    for k, parts in pooled.items():
        if k in agg:
            continue
        p = agg[k]
        for a in parts:
            for f in ("n_requests", "n_ok", "n_scored", "metric_mismatch", "sum_score"):
                p[f] += a[f]
            for role, n in a["succ"].items():
                p["succ"][role] += n
            p["dates"] |= a["dates"]
            p["runs"] |= a["runs"]
            p["e2e"] += a["e2e"]
            p["e2e_post"] += a["e2e_post"]
            p["labels"] += a["labels"]
    rows = []
    for (m, t, sg, lang), a in sorted(agg.items()):
        rule = rules.get(t) or {"metric": "", "variants": []}
        base = {"model": m, "think": "false", "task": t, "subgroup": sg, "language": lang,
                "success_metric": rule["metric"] or "NA", "n_requests": a["n_requests"], "n_ok": a["n_ok"],
                "n_scored": a["n_scored"], "metric_mismatch": a["metric_mismatch"],
                "mean_score": a["sum_score"] / a["n_scored"] if a["n_scored"] else None,
                "first_run_date": min(a["dates"]) if a["dates"] else None,
                "last_run_date": max(a["dates"]) if a["dates"] else None,
                "run_ids": ";".join(sorted(x for x in a["runs"] if x)),
                "l3_e2e_mean_s": sum(a["e2e"]) / len(a["e2e"]) if a["e2e"] else None,
                "l3_e2e_postfix_mean_s": sum(a["e2e_post"]) / len(a["e2e_post"]) if a["e2e_post"] else None,
                "n_postfix": len(a["e2e_post"]),
                "macro_f1": macro_f1(a["labels"]) if rules.get(t, {}).get("macro_f1") else None}
        variants = rule["variants"] or [("none", "none")]
        for role, rs in variants:
            ns = a["succ"].get(role, 0)
            ok = rs != "none" and a["n_scored"] > 0
            rows.append({**base, "rule_role": role, "success_rule": rs, "n_success": ns if rs != "none" else None,
                         "pass_rate": ns / a["n_scored"] if ok else None})
    df = pd.DataFrame(rows)
    df.to_csv(OUT, index=False, na_rep="NA", float_format="%.6g")
    # consistency check against task_quality.csv for 'correct' rules (aggregate only)
    msg = ""
    tq = ROOT / "results" / "task_quality.csv"
    if tq.exists() and len(df):
        q = pd.read_csv(tq, keep_default_na=False, na_values=["NA", ""])
        q = q[q["think"].astype(str).str.lower() == "false"]
        # one quality metric per key: keep the task_quality rows whose metric matches the registry quality_metric
        keep = [any(str(mt).startswith(p) for p in (rules.get(t, {}).get("quality_prefixes") or [str(mt)]))
                for t, mt in zip(q["task"], q["metric"])]
        q = q[keep]
        mm = df[df["success_rule"] == "correct"].merge(q, on=["model", "task", "subgroup", "language"], how="inner")
        if len(mm):
            msg = f"; 'correct' pass vs task_quality mean: {len(mm)} keys, max |diff| = {(mm['pass_rate'] - mm['mean']).abs().max():.2e}"
    print(f"[pass_rates] L3 think=false rows streamed: {n_seen} (malformed skipped: {n_bad}); keys: {len(agg)}; "
          f"rows written: {len(df)} -> {OUT.name}{msg}")


if __name__ == "__main__":
    main()

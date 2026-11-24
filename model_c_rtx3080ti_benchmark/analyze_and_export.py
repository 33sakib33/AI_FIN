"""Layer 4: analysis and exports (Section 11). The ONLY place economics happens.

Reads raw physics logs + Layer 1 outputs + economics_scenarios.yaml + published_reference.csv and writes the
Track 3 handoff (model_c_parameters.csv) and the tables. Every null input propagates to NA and is traced in
missing_inputs.md. No "typical" values are ever substituted.

  python analyze_and_export.py [--smoke]
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from bench_common import LANG_LABELS, ROOT, SAMPLE_MANIFEST, load_config
from metrics import bootstrap_ci, macro_f1, macro_recall, precision_recall

ACC_TASKS = ("t1", "t2", "t6")  # tasks whose score is a pass/fail rate usable in cost_per_success


# --------------------------------------------------------------------------- NA handling
def na(x) -> bool:
    return x is None or (isinstance(x, float) and math.isnan(x))


class Missing:
    def __init__(self):
        self.items: dict[str, set] = defaultdict(set)

    def need(self, value, key: str, output: str):
        if na(value):
            self.items[key].add(output)
            return None
        return value

    def note(self, key: str, output: str):
        self.items[key].add(output)


def prod(*xs):
    if any(na(x) for x in xs):
        return None
    out = 1.0
    for x in xs:
        out *= x
    return out


def fmt(x, d=3):
    return "NA" if na(x) else f"{x:.{d}f}"


# --------------------------------------------------------------------------- loading
def load_raw(rdir: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    p, q = rdir / "raw" / "requests.csv", rdir / "raw" / "idle.csv"
    req = pd.read_csv(p, na_values=["NA"], keep_default_na=False, low_memory=False) if p.exists() else pd.DataFrame()
    idle = pd.read_csv(q, na_values=["NA"], keep_default_na=False) if q.exists() else pd.DataFrame()
    if not req.empty:
        req["think"] = req["think"].astype(str).str.lower().eq("true")
        req["spill_flag"] = req["spill_flag"].astype(str).str.lower().eq("true")
        for c in ("concurrency", "repeat"):
            req[c] = pd.to_numeric(req[c], errors="coerce").fillna(1).astype(int)
    return req, idle


def ok_measure(req: pd.DataFrame, layer: str) -> pd.DataFrame:
    if req.empty:
        return req
    return req[(req["layer"] == layer) & (req["phase"] == "measure") & (req["status"] == "ok")]


def econ_value(e: dict, key: str):
    v = e.get(key)
    return v.get("value") if isinstance(v, dict) else v


# --------------------------------------------------------------------------- L2 fits
def ols(df: pd.DataFrame) -> dict:
    from scipy import stats

    d = df.dropna(subset=["energy_j_nvml", "prompt_eval_count", "eval_count"])
    n = len(d)
    out = {"fit_n": n}
    if n < 4:
        return out | {"fit_note": f"insufficient rows (n={n})"}
    X = np.column_stack([np.ones(n), d["prompt_eval_count"].to_numpy(float), d["eval_count"].to_numpy(float)])
    y = d["energy_j_nvml"].to_numpy(float)
    if np.linalg.matrix_rank(X) < 3:
        return out | {"fit_note": "design not identifiable (single T_in/T_out cell)"}
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    dof = n - 3
    s2 = resid @ resid / dof
    cov = s2 * np.linalg.inv(X.T @ X)
    se = np.sqrt(np.diag(cov))
    tc = stats.t.ppf(0.975, dof)
    r2 = 1 - (resid @ resid) / ((y - y.mean()) @ (y - y.mean())) if n > 1 else float("nan")
    for i, name in enumerate(("c0", "e_pre", "e_dec")):
        out[name], out[f"{name}_ci_lo"], out[f"{name}_ci_hi"] = beta[i], beta[i] - tc * se[i], beta[i] + tc * se[i]
    out["r2"] = r2
    out["fit_note"] = "OLS E_req[J] = c0 + e_pre*prompt_eval_count + e_dec*eval_count (actual counts)"
    return out


def energy_fits(l2: pd.DataFrame, headline: str) -> pd.DataFrame:
    rows = []
    if l2.empty:
        return pd.DataFrame()
    base = l2[~l2["think"]]
    for model, g in base[base["task"].str.startswith("L2_len_")].groupby("model"):
        r = {"model": model, "concurrency": 1, "fit_kind": "length_grid_ols"} | ols(g)
        h = g[g["task"] == headline]
        r["e_req_headline_mean_j"] = h["energy_j_nvml"].mean() if len(h) else None
        r["source_rows"] = len(g)
        r["run_id"] = ";".join(sorted(g["run_id"].unique()))
        rows.append(r)
    conc = base[base["task"].str.startswith("L2_conc_")]
    for (model, k), g in conc.groupby(["model", "concurrency"]):
        rows.append({"model": model, "concurrency": int(k), "fit_kind": "concurrency_cell", "fit_n": len(g),
                     "fit_note": "single headline cell at k: OLS not identifiable; cost uses headline-ratio scaling",
                     "e_req_headline_mean_j": g["energy_j_nvml"].mean(), "source_rows": len(g),
                     "run_id": ";".join(sorted(g["run_id"].unique()))})
    return pd.DataFrame(rows)


def cell_table(l2: pd.DataFrame) -> pd.DataFrame:
    if l2.empty:
        return pd.DataFrame()
    g = l2.groupby(["model", "task", "language", "concurrency", "think"])
    return g.agg(n=("energy_j_nvml", "size"), energy_j_mean=("energy_j_nvml", "mean"),
                 prompt_eval_count_mean=("prompt_eval_count", "mean"), eval_count_mean=("eval_count", "mean"),
                 thinking_tokens_mean=("thinking_tokens", "mean"), prefill_tps_mean=("prefill_tps", "mean"),
                 decode_tps_mean=("decode_tps", "mean"), ttft_content_ms_mean=("ttft_content_ms", "mean"),
                 ttft_thinking_ms_mean=("ttft_thinking_ms", "mean"), e2e_s_mean=("e2e_s", "mean"),
                 gpu_power_mean_w=("gpu_power_mean_w", "mean"), gpu_power_peak_w=("gpu_power_peak_w", "max"),
                 vram_peak_mb=("vram_peak_mb", "max"), gpu_temp_c_max=("gpu_temp_c", "max"),
                 t_img_est=("t_img_est", "mean")).reset_index()


def context_sweep(l2: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    if l2.empty:
        return pd.DataFrame(), {}
    c = l2[l2["task"].str.startswith("L2_ctx")].copy()
    if c.empty:
        return pd.DataFrame(), {}
    c["context"] = c["task"].str.replace("L2_ctx", "").astype(int)
    t = c.groupby(["model", "context", "language"]).agg(
        n=("energy_j_nvml", "size"), num_ctx=("num_ctx", "max"), prompt_eval_count_mean=("prompt_eval_count", "mean"),
        vram_peak_mb=("vram_peak_mb", "max"), ollama_gpu_pct_min=("ollama_gpu_pct", "min"),
        spill=("spill_flag", "any"), prefill_tps_mean=("prefill_tps", "mean"), decode_tps_mean=("decode_tps", "mean"),
        ttft_content_ms_mean=("ttft_content_ms", "mean"), energy_j_mean=("energy_j_nvml", "mean")).reset_index()
    thr = {}
    for m, g in t.groupby("model"):
        sp = g[g["spill"]]
        thr[m] = int(sp["context"].min()) if len(sp) else f"none<= {int(g['context'].max())}"
    t["spill_threshold"] = t["model"].map(thr)
    return t, thr


def concurrency_sweep(l2: pd.DataFrame) -> pd.DataFrame:
    if l2.empty:
        return pd.DataFrame()
    c = l2[l2["task"].str.startswith("L2_conc_")]
    rows = []
    for (m, k), g in c.groupby(["model", "concurrency"]):
        b = g.groupby("batch_id").agg(wall=("batch_wall_s", "first"), out_tok=("eval_count", "sum"), n=("model", "size"))
        b = b[b["n"] == k]  # only complete batches
        if b.empty:
            continue
        rps, lo, hi, nb = bootstrap_ci((k / b["wall"]).tolist())
        tps, tlo, thi, _ = bootstrap_ci((b["out_tok"] / b["wall"]).tolist())
        rows.append({"model": m, "concurrency": int(k), "n_batches": nb, "n_requests": len(g),
                     "throughput_req_per_s": rps, "req_per_s_ci_lo": lo, "req_per_s_ci_hi": hi,
                     "output_tok_per_s": tps, "output_tok_per_s_ci_lo": tlo, "output_tok_per_s_ci_hi": thi,
                     "e_req_mean_j": g["energy_j_nvml"].mean(), "decode_tps_per_stream": g["decode_tps"].mean(),
                     "vram_peak_mb": g["vram_peak_mb"].max(), "spill_any": bool(g["spill_flag"].any()),
                     "energy_attribution": "batch NVML delta split equally over k"})
    return pd.DataFrame(rows)


def wall_k(cfg: dict, l2: pd.DataFrame) -> tuple[float | None, str]:
    p = cfg.get("wall_meter_csv")
    if not p or l2.empty:
        return None, "SCENARIO (no wall_meter_csv)"
    wm = pd.read_csv(ROOT / p)
    ts = pd.to_numeric(wm["timestamp"], errors="coerce")
    if ts.isna().all():
        ts = pd.to_datetime(wm["timestamp"]).astype("int64") / 1e9
    wm = pd.DataFrame({"t": ts, "w": wm["watts"].astype(float)}).sort_values("t")
    e_wall = e_gpu = 0.0
    for _, r in l2.dropna(subset=["t_start_unix", "t_end_unix", "energy_j_nvml"]).iterrows():
        s = wm[(wm["t"] >= r["t_start_unix"]) & (wm["t"] <= r["t_end_unix"])]
        if len(s) < 2:
            continue
        e_wall += np.trapz(s["w"], s["t"])
        e_gpu += r["energy_j_nvml"] * (s["t"].iloc[-1] - s["t"].iloc[0]) / max(1e-9, r["t_end_unix"] - r["t_start_unix"])
    if e_gpu <= 0:
        return None, "SCENARIO (wall meter did not overlap requests)"
    return e_wall / e_gpu, "MEASURED (wall meter)"


# --------------------------------------------------------------------------- L3 quality
def task_quality(l3all: pd.DataFrame, nb: int, seed: int) -> pd.DataFrame:
    rows = []
    if l3all.empty:
        return pd.DataFrame()
    meas = l3all[(l3all["layer"] == "L3") & (l3all["phase"] == "measure")].copy()
    meas["subgroup"] = meas["subgroup"].fillna("all")
    keys = ["model", "task", "language", "think"]
    for k, g in meas.groupby(keys):
        groups = [("all", g)]
        if k[1] in ("t3", "t4"):
            groups = [(sg, gg) for sg, gg in g.groupby("subgroup")]
        for sg, gg in groups:
            ok = gg[gg["status"] == "ok"]
            mean, lo, hi, n = bootstrap_ci(ok["score"].tolist(), nb, seed)
            r = dict(zip(keys, k)) | {
                "subgroup": sg, "language_label": LANG_LABELS.get(k[2], k[2]),
                "metric": ok["score_metric"].dropna().iloc[0] if ok["score_metric"].notna().any() else "NA",
                "n": n, "mean": mean, "ci_lo": lo, "ci_hi": hi, "n_requests": len(gg),
                "n_timeout": int((gg["status"] == "timeout").sum()), "n_error": int((gg["status"] == "error").sum()),
                "parse_fail_rate": ok["parse_fail"].mean() if len(ok) else None,
                "json_valid_rate": ok["json_valid"].mean() if ok["json_valid"].notna().any() else None,
                "mean_eval_count": ok["eval_count"].mean(), "mean_prompt_eval_count": ok["prompt_eval_count"].mean(),
                "mean_energy_j": ok["energy_j_nvml"].mean(), "mean_e2e_s": ok["e2e_s"].mean(),
                "note": "pilot/indicative",
            }
            if k[1] in ("t4", "t4b", "t7"):
                r["wer_mean"] = ok["score2"].mean()
            if k[1] == "t6":
                p, rc = precision_recall(ok["pred_label"].tolist(), ok["gold_label"].tolist())
                r["precision_defect"], r["recall_defect"] = p, rc
            if k[1] == "t8":
                r["em_mean"] = pd.to_numeric(ok["score2"], errors="coerce").mean()  # score = token F1
            if k[1] in ("t6b", "t9", "t10"):
                # item-level labels -> aggregate macro-F1 over the gold label set (unparseable = wrong)
                lab = lambda s: [None if na(v) else str(v) for v in s]  # noqa: E731
                pr, gd = lab(ok["pred_label"]), lab(ok["gold_label"])
                r["macro_f1"] = macro_f1(pr, gd)
                if k[1] == "t6b":
                    r["macro_recall"] = macro_recall(pr, gd)
            rows.append(r)
    return pd.DataFrame(rows)


def t3_rescored_rows(req: pd.DataFrame, rdir: Path, nb: int, seed: int) -> list[dict]:
    """task_quality rows for the offline T3 re-score (rescore_t3.py -> <rdir>/t3_rescored.csv): metrics
    rougeL_ws_{lang} and chrf_{lang}, joined to raw rows on run_id + key so only status-ok rows count."""
    p = rdir / "t3_rescored.csv"
    if req.empty or not p.exists() or not p.stat().st_size:
        return []
    rs = pd.read_csv(p, na_values=["NA"], keep_default_na=False, dtype={"sample_id": str, "run_id": str})
    rs["think"] = rs["think"].astype(str).str.lower().eq("true")
    keys = ["run_id", "model", "task", "language", "sample_id", "think"]
    base = req[(req["layer"] == "L3") & (req["phase"] == "measure") & (req["task"] == "t3")].copy()
    if base.empty:
        return []
    base["sample_id"], base["run_id"] = base["sample_id"].astype(str), base["run_id"].astype(str)
    m = base.merge(rs[keys + ["rougeL_ws", "chrf"]], on=keys, how="left")
    m["subgroup"] = m["subgroup"].fillna("all")
    out = []
    for (model, task, lang, think), g in m.groupby(["model", "task", "language", "think"]):
        for sg, gg in g.groupby("subgroup"):
            ok = gg[gg["status"] == "ok"]
            for col in ("rougeL_ws", "chrf"):
                mean, lo, hi, n = bootstrap_ci(pd.to_numeric(ok[col], errors="coerce").tolist(), nb, seed)
                out.append({"model": model, "task": task, "language": lang, "think": think, "subgroup": sg,
                            "language_label": LANG_LABELS.get(lang, lang), "metric": f"{col}_{lang}",
                            "n": n, "mean": mean, "ci_lo": lo, "ci_hi": hi, "n_requests": len(gg),
                            "n_timeout": int((gg["status"] == "timeout").sum()),
                            "n_error": int((gg["status"] == "error").sum()),
                            "parse_fail_rate": ok["parse_fail"].mean() if len(ok) else None, "json_valid_rate": None,
                            "mean_eval_count": ok["eval_count"].mean(),
                            "mean_prompt_eval_count": ok["prompt_eval_count"].mean(),
                            "mean_energy_j": ok["energy_j_nvml"].mean(), "mean_e2e_s": ok["e2e_s"].mean(),
                            "note": "offline re-score (rescore_t3.py); chrF on a 0-100 scale"})
    return out


# --------------------------------------------------------------------------- published reference
def load_published(path: Path, miss: Missing) -> pd.DataFrame:
    if not path.exists():
        miss.note("published_reference.csv", "Model A costs, anchor comparison")
        return pd.DataFrame()
    pub = pd.read_csv(path, na_values=["NA", ""], keep_default_na=False)
    if pub.empty:
        miss.note("published_reference.csv (no rows)", "Model A costs, anchor comparison, breakeven")
        return pub
    pub["usable"], pub["unpaired_reason"] = True, ""
    need = ["score", "price_in_usd_per_mtok", "price_out_usd_per_mtok", "mode", "access_date"]
    for i, r in pub.iterrows():
        miss_f = [c for c in need if na(r.get(c)) or r.get(c) == ""]
        if miss_f:
            pub.at[i, "usable"], pub.at[i, "unpaired_reason"] = False, "missing " + ",".join(miss_f)
    for _, g in pub.groupby(["provider", "model", "mode"]):
        if g["access_date"].nunique() > 1 or g["price_in_usd_per_mtok"].nunique() > 1 or g["price_out_usd_per_mtok"].nunique() > 1:
            pub.loc[g.index, "usable"] = False
            pub.loc[g.index, "unpaired_reason"] = "score/prices/mode not from the same snapshot date"
    return pub


def score_frac(s):
    if na(s):
        return None
    s = float(s)
    return s / 100 if s > 1 else s


# --------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    cfg = load_config()
    rdir = ROOT / "results" / ("smoke" if a.smoke else "")
    rdir.mkdir(parents=True, exist_ok=True)
    l1dir = ROOT / "results"
    econ = yaml.safe_load((ROOT / "economics_scenarios.yaml").read_text(encoding="utf-8"))
    miss = Missing()
    nb, seed = cfg["tokenizer_study"]["bootstrap_resamples"], cfg["seed"]
    hl = cfg["calibration"]["headline"]
    headline = f"L2_len_in{hl['t_in']}_out{hl['t_out']}"

    req, idle = load_raw(rdir)
    l2 = ok_measure(req, "L2")
    fits = energy_fits(l2, headline)
    cells = cell_table(l2)
    ctx, spill_thr = context_sweep(l2)
    conc = concurrency_sweep(l2)
    tq = task_quality(req, nb, seed) if not req.empty else pd.DataFrame()
    t3r = t3_rescored_rows(req, rdir, nb, seed)
    if t3r:
        tq = pd.concat([tq, pd.DataFrame(t3r)], ignore_index=True)
    elif not req.empty and (req["task"] == "t3").any():
        miss.note("t3_rescored.csv (run `python rescore_t3.py`)", "task_quality rougeL_ws_{en,bn} / chrf_{en,bn}")
    kwall_meas, kwall_status = wall_k(cfg, l2)

    fert = pd.read_csv(l1dir / "token_fertility.csv") if (l1dir / "token_fertility.csv").exists() and \
        (l1dir / "token_fertility.csv").stat().st_size else pd.DataFrame()
    over = pd.read_csv(l1dir / "template_overhead_tokens.csv") if (l1dir / "template_overhead_tokens.csv").exists() and \
        (l1dir / "template_overhead_tokens.csv").stat().st_size else pd.DataFrame()
    if fert.empty:
        miss.note("results/token_fertility.csv (run tokenizer_study.py)", "phi_in/phi_out, Bangla workload costs")

    tsq = cfg["tokenizer_study"]
    def phi(tokenizer: str, corpus: str, pair="bn/en"):
        if fert.empty:
            return None
        f = fert[(fert["tokenizer"] == tokenizer) & (fert["corpus"] == corpus) & (fert["pair"] == pair)]
        return float(f["phi_mean"].iloc[0]) if len(f) else None

    def phi_in(tokenizer):
        v = phi(tokenizer, tsq["phi_in_corpus"])
        return v if v is not None else phi(tokenizer, "belebele_passage")

    def phi_out(tokenizer):
        return phi(tokenizer, tsq["phi_out_corpus"])

    def t_fixed(tokenizer):
        if over.empty:
            return None
        o = over[(over["tokenizer"] == tokenizer) & (over["task"] == tsq["standard_query_template_task"])
                 & (over["language"] == "en")]
        return float(o["template_tokens"].iloc[0]) if len(o) else None

    # ---------------- economics inputs (analysis only)
    sq = econ["standard_query"]
    t_in_en, t_out_en = sq["t_in_en"], sq["t_out_en"]
    tariffs = {k: v.get("value") for k, v in econ["grid_tariff_bdt_per_kwh"].items()}
    diesel, sfc, om = (econ_value(econ, k) for k in ("diesel_bdt_per_litre", "generator_sfc_l_per_kwh",
                                                       "generator_om_bdt_per_kwh"))
    alphas = econ["alpha_backup_share"]["values"]
    pues = econ["pue_edge"]["values"]
    k_wall = kwall_meas if kwall_meas is not None else econ_value(econ, "k_wall")
    if kwall_meas is None and k_wall is not None:
        kwall_status = str(econ["k_wall"].get("status", "SCENARIO"))
    fx, gamma = econ_value(econ, "fx_bdt_per_usd"), econ_value(econ, "api_friction_gamma")
    capex, tti = econ_value(econ, "hardware_capex_bdt_cif"), econ_value(econ, "hardware_tti")
    M, ucap = econ_value(econ, "amortization_months"), econ_value(econ, "utilization_cap")
    always_on = econ_value(econ, "always_on")
    for key, v in (("generator_sfc_l_per_kwh", sfc), ("generator_om_bdt_per_kwh", om), ("diesel_bdt_per_litre", diesel)):
        miss.need(v, key, "T_blended -> c_C, F_C, breakeven")
    miss.need(k_wall, f"k_wall ({kwall_status})", "c_C, F_C")
    miss.need(fx, "fx_bdt_per_usd", "C_A_bdt, breakeven")
    miss.need(gamma, "api_friction_gamma", "C_A_bdt, breakeven")
    miss.need(capex, "hardware_capex_bdt_cif", "F_C, breakeven")
    miss.need(tti, "hardware_tti", "F_C, breakeven")
    for cat, v in tariffs.items():
        miss.need(v, f"grid_tariff_bdt_per_kwh.{cat}", f"T_blended[{cat}]")

    def t_blended(tg, alpha):
        if not na(tg) and alpha == 0:
            return tg  # grid-only scenario: no generator inputs needed
        gen = None if any(na(x) for x in (diesel, sfc, om)) else diesel * sfc + om
        if na(tg) or gen is None:
            return None
        return (1 - alpha) * tg + alpha * gen

    # ---------------- idle baselines
    def idle_w(model, kind, k=1):
        if idle.empty:
            return None
        g = idle[(idle["model"] == model) & (idle["kind"] == kind)]
        gk = g[pd.to_numeric(g["concurrency"], errors="coerce") == k]
        g = gk if len(gk) else g
        return float(g["power_mean_w"].mean()) if len(g) else None

    # ---------------- per-model parameters (Track 3 handoff)
    manifest = json.loads((ROOT / "results" / "run_manifest.json").read_text(encoding="utf-8")) \
        if (ROOT / "results" / "run_manifest.json").exists() else {}
    mres = manifest.get("models", {})
    params = []
    # k=1 parameters come from the length-grid OLS only; the k=1 concurrency cell (different num_ctx/language)
    # is the denominator of the headline-ratio scaling, never a replacement for the fit.
    fit1 = {r["model"]: r for r in fits.to_dict("records")
            if r["concurrency"] == 1 and r.get("fit_kind") == "length_grid_ols"} if not fits.empty else {}
    conc_by = {(r["model"], r["concurrency"]): r for r in conc.to_dict("records")} if not conc.empty else {}
    head_cells = cells[(cells["task"] == headline) & (~cells["think"])] if not cells.empty else pd.DataFrame()
    l3ok = req[(req["layer"] == "L3") & (req["phase"] == "measure")] if not req.empty else pd.DataFrame()
    models = sorted((set(fits["model"]) if not fits.empty else set()) | (set(tq["model"]) if not tq.empty else set()))
    for m in models:
        ks = sorted({1} | {k for (mm, k) in conc_by if mm == m})
        h = head_cells[head_cells["model"] == m] if not head_cells.empty else pd.DataFrame()
        hrows = l2[(l2["model"] == m) & (l2["task"] == headline) & (~l2["think"])] if not l2.empty else pd.DataFrame()
        for k in ks:
            f = fit1.get(m, {}) if k == 1 else next((r for r in fits.to_dict("records")
                                                     if r["model"] == m and r["concurrency"] == k
                                                     and r.get("fit_kind") == "concurrency_cell"), {})
            if k == 1:
                thr = conc_by.get((m, 1), {}).get("throughput_req_per_s")
                thr_method = "concurrency sweep k=1 batches" if thr is not None else "1/mean e2e_s at headline cell (k=1)"
                if thr is None and len(hrows):
                    thr = 1.0 / hrows["e2e_s"].mean()
            else:
                thr, thr_method = conc_by.get((m, k), {}).get("throughput_req_per_s"), f"concurrency sweep k={k}"
            q_max = prod(ucap, 30 * 86400, thr)
            src = int(f.get("source_rows") or 0)
            r = {"model": m, "model_tag": mres.get(m, {}).get("tag", "NA"), "model_digest": mres.get(m, {}).get("digest", "NA"),
                 "quant": mres.get(m, {}).get("quant", "NA"), "hardware": cfg["hardware"]["label"], "concurrency": k}
            for c in ("e_pre", "e_dec", "c0"):
                r[c], r[f"{c}_ci_lo"], r[f"{c}_ci_hi"] = f.get(c), f.get(f"{c}_ci_lo"), f.get(f"{c}_ci_hi")
            r.update({"fit_r2": f.get("r2"), "fit_n": f.get("fit_n"), "fit_note": f.get("fit_note", "no L2 rows"),
                      "e_req_headline_mean_j": f.get("e_req_headline_mean_j"),
                      "P_idle_base_w": idle_w(m, "P_idle_base", k), "P_idle_loaded_w": idle_w(m, "P_idle_loaded", k),
                      "prefill_tps": h["prefill_tps_mean"].mean() if len(h) else None,
                      "decode_tps": h["decode_tps_mean"].mean() if len(h) else None,
                      "ttft_ms": h["ttft_content_ms_mean"].mean() if len(h) else None,
                      "peak_vram_mb": (l2[l2["model"] == m]["vram_peak_mb"].max() if not l2.empty else None),
                      "spill_threshold": spill_thr.get(m, "NA (not in context sweep)"),
                      "throughput_req_per_s": thr, "throughput_method": thr_method, "Q_max_per_month": q_max})
            miss.need(thr, f"throughput for {m} k={k} (L2 not run)", "Q_max")
            # pass rates (think=false) with n and CI
            n_l3 = 0
            if not tq.empty:
                for t in ACC_TASKS:
                    for lang in ("en", "bn", "bn_latn"):
                        q = tq[(tq["model"] == m) & (tq["task"] == t) & (tq["language"] == lang) & (~tq["think"])]
                        if len(q):
                            q = q.iloc[0]
                            r[f"pass_{t}_{lang}"], r[f"pass_{t}_{lang}_n"] = q["mean"], q["n"]
                            r[f"pass_{t}_{lang}_ci"] = f"[{fmt(q['ci_lo'])}, {fmt(q['ci_hi'])}]"
                n_l3 = int(len(l3ok[l3ok["model"] == m])) if not l3ok.empty else 0
            tok = m  # local tokenizer key == model key
            for corpus in (sorted(fert["corpus"].unique()) if not fert.empty else []):
                for pair in ("bn/en", "bn_latn/en"):
                    v = phi(tok, corpus, pair)
                    if v is not None:
                        r[f"phi_{corpus}_{pair.replace('/', '_')}"] = v
            r["phi_in_local"], r["phi_out_local"], r["T_in_fixed_local"] = phi_in(tok), phi_out(tok), t_fixed(tok)
            n_idle = int(len(idle[idle["model"] == m])) if not idle.empty else 0
            r["source_rows"] = src + n_l3 + n_idle
            runs = set((f.get("run_id") or "").split(";")) - {""}
            if not l3ok.empty:
                runs |= set(l3ok[l3ok["model"] == m]["run_id"].dropna().unique())
            r["run_id"] = ";".join(sorted(runs)) or "NA"
            params.append(r)
    params_df = pd.DataFrame(params)

    # ---------------- Model A token/cost inputs (no API calls)
    pub = load_published(ROOT / "published_reference.csv", miss)
    proxy_map = {"o200k": "proxy_o200k", "gemma": "proxy_gemma", "anthropic_count": "proxy_anthropic_count"}
    a_rows = []
    usable = pub[pub["usable"]] if not pub.empty else pd.DataFrame()
    for (prov, model, mode), g in (usable.groupby(["provider", "model", "mode"]) if not usable.empty else []):
        r0 = g.iloc[0]
        tokn = proxy_map.get(str(r0.get("tokenizer_proxy")))
        if tokn is None:
            miss.note(f"tokenizer_proxy for {prov}/{model}", "Model A Bangla token counts")
        rr = r0.get("reasoning_multiplier_r")
        if na(rr) and mode == "non_reasoning":
            rr, r_note = 1.0, "r=1 by definition (non_reasoning)"
        else:
            r_note = "user-supplied"
        miss.need(rr, f"reasoning_multiplier_r for {prov}/{model}", "T_out_A")
        for wl in ("en", "bn"):
            tf = t_fixed(tokn) if tokn else None
            if wl == "en":
                tin, tout = float(t_in_en), prod(t_out_en, rr)
            else:
                pi, po = (phi_in(tokn), phi_out(tokn)) if tokn else (None, None)
                miss.need(pi, f"phi_in for proxy {tokn}", f"T_in_A[bn] {prov}/{model}")
                miss.need(tf, f"template overhead for proxy {tokn}", f"T_in_A[bn] {prov}/{model}")
                tin = None if any(na(x) for x in (tf, pi)) else tf + pi * max(0.0, t_in_en - tf)
                tout = prod(po, t_out_en, rr)
            t_img = 0.0  # standard query is text-only; image formulas apply only to image tasks
            c_usd = None if any(na(x) for x in (tin, tout)) else (
                tin * r0["price_in_usd_per_mtok"] / 1e6 + tout * r0["price_out_usd_per_mtok"] / 1e6
                + t_img * r0["price_in_usd_per_mtok"] / 1e6)
            def pscore(lang):
                s = g[(g["benchmark"].str.contains("MMLU", case=False, na=False)) & (g["language"] == lang)]
                return score_frac(s["score"].iloc[0]) if len(s) else None
            a_rows.append({"provider": prov, "model": model, "mode": mode, "workload": wl,
                           "tokenizer_proxy": tokn or "none", "T_in_fixed_A": tf, "T_in_A": tin, "T_out_A": tout,
                           "reasoning_multiplier_r": rr, "r_note": r_note, "T_img_A": t_img,
                           "C_A_usd": c_usd, "C_A_bdt": prod(c_usd, fx, None if na(gamma) else 1 + gamma),
                           "published_gmmlu_score": pscore(wl), "access_date": r0["access_date"]})
    a_df = pd.DataFrame(a_rows)
    if cfg.get("api_image_token_formulas") is None:
        miss.note("api_image_token_formulas", "T_img_A for image tasks (standard query is text-only, T_img_A=0)")

    # ---------------- cost scenarios
    cost_rows = []
    combos = list(itertools.product(tariffs.items(), alphas, pues, ("en", "bn")))
    for pr in params:
        m, k = pr["model"], pr["concurrency"]
        f1 = fit1.get(m, {})
        c0, ep, ed = f1.get("c0"), f1.get("e_pre"), f1.get("e_dec")
        scale, scale_note = 1.0, "fit at k=1"
        if k != 1:
            e1 = conc_by.get((m, 1), {}).get("e_req_mean_j")
            ek = conc_by.get((m, k), {}).get("e_req_mean_j")
            scale = None if any(na(x) for x in (e1, ek)) or not e1 else ek / e1
            scale_note = "k=1 fit x (E_head(k)/E_head(1)) headline-ratio scaling"
        tf, pin, pout = pr["T_in_fixed_local"], pr["phi_in_local"], pr["phi_out_local"]
        for (cat, tg), alpha, pue, wl in combos:
            if wl == "en":
                e_j = None if any(na(x) for x in (c0, ep, ed)) else c0 + ep * t_in_en + ed * t_out_en
            else:
                e_j = None if any(na(x) for x in (c0, ep, ed, tf, pin, pout)) else \
                    c0 + ep * (tf + pin * max(0.0, t_in_en - tf)) + ed * (pout * t_out_en)
            e_j = prod(e_j, scale)
            e_kwh = None if na(e_j) else e_j / 3.6e6
            tb = t_blended(tg, alpha)
            c_c = prod(e_kwh, k_wall, pue, tb)
            capex_part = None if any(na(x) for x in (capex, tti, M)) else capex * (1 + tti) / M
            idle_part = 0.0 if not always_on else prod(pr["P_idle_loaded_w"], 730 / 1000, k_wall, pue, tb)
            f_c = None if any(na(x) for x in (capex_part, idle_part)) else capex_part + idle_part
            base = {"model": m, "concurrency": k, "tariff_category": cat, "alpha": alpha, "pue_edge": pue,
                    "workload": wl, "E_q_J": e_j, "E_q_kWh": e_kwh, "energy_scaling": scale_note,
                    "T_blended_bdt_per_kwh": tb, "k_wall": k_wall, "k_wall_status": kwall_status,
                    "c_C_bdt": c_c, "F_C_bdt_per_month": f_c, "Q_max_per_month": pr["Q_max_per_month"]}
            for t in ACC_TASKS:
                base[f"pass_C_{t}"] = pr.get(f"pass_{t}_{wl}")
                base[f"cps_C_{t}"] = None if na(c_c) or na(pr.get(f"pass_{t}_{wl}")) or not pr.get(f"pass_{t}_{wl}") \
                    else c_c / pr[f"pass_{t}_{wl}"]
            arows = a_df[a_df["workload"] == wl].to_dict("records") if not a_df.empty else [None]
            for ar in arows:
                row = dict(base)
                if ar:
                    c_a = ar["C_A_bdt"]
                    row.update({"modelA_provider": ar["provider"], "modelA": ar["model"], "modelA_mode": ar["mode"],
                                "C_A_bdt": c_a})
                    for t in ACC_TASKS:
                        if t == "t2" and not na(ar["published_gmmlu_score"]):
                            pa, basis = ar["published_gmmlu_score"], "published Global-MMLU-Lite score"
                        else:
                            pa, basis = 1.0, "ASSUMPTION_BOUND (no published score; pass=1.0 biases against Model C)"
                        row[f"pass_A_{t}"], row[f"pass_A_{t}_basis"] = pa, basis
                        row[f"cps_A_{t}"] = None if na(c_a) else c_a / pa
                    if any(na(x) for x in (c_a, c_c, f_c)):
                        row["breakeven_Q_per_month"], row["nodes_needed"] = None, None
                    elif c_a <= c_c:
                        row["breakeven_Q_per_month"], row["nodes_needed"] = "C never cheaper", None
                    else:
                        q = f_c / (c_a - c_c)
                        row["breakeven_Q_per_month"] = q
                        qm = pr["Q_max_per_month"]
                        row["nodes_needed"] = (math.ceil(q / qm) if q > qm else 1) if not na(qm) and qm else None
                cost_rows.append(row)
    cost_df = pd.DataFrame(cost_rows)

    # ---------------- anchor comparison
    anc = []
    if not tq.empty:
        for r in tq[tq["task"] == "t2"].to_dict("records"):
            anc.append({"source": "local (this harness)", "model": r["model"], "think": r["think"],
                        "language": r["language"], "score": r["mean"], "ci_lo": r["ci_lo"], "ci_hi": r["ci_hi"],
                        "n": r["n"]})
    if not pub.empty:
        for r in pub[pub["benchmark"].str.contains("MMLU", case=False, na=False)].to_dict("records"):
            anc.append({"source": f"published ({r['provider']})", "model": r["model"], "think": r["mode"],
                        "language": r["language"], "score": score_frac(r["score"]), "n": r.get("n_items"),
                        "usable": r["usable"], "unpaired_reason": r["unpaired_reason"],
                        "source_url": r.get("source_url"), "access_date": r.get("access_date")})
    warnings = []
    acm = cfg.get("anchor_calibration_model")
    if acm:
        tag = mres.get(acm, {}).get("tag", acm) if acm in mres else mres.get("anchor_calibration", {}).get("tag", acm)
        for lang in ("bn", "en"):
            loc = tq[(tq["model"].isin([acm, "anchor_calibration"])) & (tq["task"] == "t2") & (tq["language"] == lang)
                     & (~tq["think"])] if not tq.empty else pd.DataFrame()
            pb = pub[(pub["model"].isin([acm, tag])) & (pub["language"] == lang)
                     & pub["benchmark"].str.contains("MMLU", case=False, na=False)] if not pub.empty else pd.DataFrame()
            if len(loc) and len(pb):
                lv, ps = loc.iloc[0], score_frac(pb.iloc[0]["score"])
                gap = (lv["mean"] - ps) * 100
                inside = lv["ci_lo"] <= ps <= lv["ci_hi"]
                anc.append({"source": "reproduction_gap", "model": acm, "language": lang, "score": gap,
                            "ci_lo": lv["ci_lo"], "ci_hi": lv["ci_hi"], "n": lv["n"],
                            "unpaired_reason": "gap in points (local - published)"
                                               + ("" if inside else "; PUBLISHED OUTSIDE LOCAL 95% CI")})
                if not inside:
                    warnings.append(f"Anchor check ({lang}): published score {ps:.3f} lies outside the local 95% CI "
                                    f"[{lv['ci_lo']:.3f}, {lv['ci_hi']:.3f}] for {acm}; the harness is not yet "
                                    "comparable to the published scores.")
            else:
                miss.note(f"anchor_calibration_model local T2 run or published row ({lang})", "anchor reproduction gap")
    else:
        miss.note("anchor_calibration_model (config.yaml)", "anchor reproduction gap")
    anc_df = pd.DataFrame(anc)

    # ---------------- write outputs
    def w(df, name):
        (rdir / name).write_text(df.to_csv(index=False, na_rep="NA") if not df.empty else "", encoding="utf-8")

    w(params_df, "model_c_parameters.csv")
    w(fits, "energy_calibration_fits.csv")
    w(cells, "energy_calibration_cells.csv")
    w(ctx, "context_sweep.csv")
    w(conc, "concurrency_sweep.csv")
    w(tq, "task_quality.csv")
    w(anc_df, "anchor_comparison.csv")
    w(a_df, "model_a_token_cost_inputs.csv")
    w(cost_df, "cost_scenarios.csv")
    write_summaries(rdir, req, fits, tq, cost_df, params_df, cfg)
    write_missing(rdir, miss, warnings, cost_df)
    write_tex(rdir, fert, params_df, tq, anc_df, econ, pub, cfg, warnings, kwall_status)
    print(f"[L4] params={len(params_df)} fits={len(fits)} task_quality={len(tq)} cost_rows={len(cost_df)} "
          f"missing_keys={len(miss.items)} -> {rdir}")


# --------------------------------------------------------------------------- summaries / self-check
def write_summaries(rdir, req, fits, tq, cost_df, params_df, cfg):
    if not req.empty:
        s = req.groupby(["layer", "phase", "model", "status"]).size().reset_index(name="rows")
        s.to_csv(rdir / "summary_raw.csv", index=False)
    if not fits.empty:
        cols = [c for c in ("model", "concurrency", "fit_n", "c0", "e_pre", "e_dec", "r2", "e_req_headline_mean_j",
                            "fit_note") if c in fits.columns]
        fits[cols].round(6).to_csv(rdir / "summary_L2.csv", index=False, na_rep="NA")
    if not tq.empty:
        cols = ["model", "task", "language", "think", "subgroup", "metric", "n", "mean", "ci_lo", "ci_hi",
                "n_timeout", "n_error", "parse_fail_rate"]
        tq[cols].round(4).to_csv(rdir / "summary_L3.csv", index=False, na_rep="NA")
    if not cost_df.empty:
        cols = [c for c in ("model", "concurrency", "workload", "c_C_bdt", "F_C_bdt_per_month", "C_A_bdt",
                            "breakeven_Q_per_month") if c in cost_df.columns]
        g = cost_df[cols].copy()
        nn = g.notna().sum().to_frame("non_NA_rows").reset_index().rename(columns={"index": "column"})
        nn.to_csv(rdir / "summary_L4.csv", index=False)

    # Section 13 self-check
    checks = []
    man = json.loads(SAMPLE_MANIFEST.read_text(encoding="utf-8")) if SAMPLE_MANIFEST.exists() else {}
    caps = {"t2": cfg["anchor_max_sample_size"], "l1_flores": cfg["tokenizer_max_sample_size"],
            "l1_belebele": cfg["tokenizer_max_sample_size"], "l1_gmmlu": cfg["tokenizer_max_sample_size"]}
    for p, e in man.items():
        if e.get("status") != "ok":
            checks.append({"check": f"dataset {p}", "ok": "skipped", "detail": e.get("reason", "")[:120]})
            continue
        # t3 caches N per language (2 langs); new tasks record their per-language cache strata in cache_languages
        cap = caps.get(p, cfg["max_sample_size"] * (2 if p == "t3" else max(1, len(e.get("cache_languages") or [1]))))
        cache = ROOT / "hf_slice_cache" / p / "rows.jsonl"
        n_lines = sum(1 for _ in open(cache, encoding="utf-8")) if cache.exists() else -1
        checks.append({"check": f"rows<=cap {p}", "ok": e["n"] <= cap, "detail": f"n={e['n']} cap={cap}"})
        checks.append({"check": f"cache==manifest {p}", "ok": n_lines == e["n"] == len(e.get("row_ids", [])),
                       "detail": f"cache_rows={n_lines} manifest_n={e['n']}"})
    forbidden = ("bdt", "tariff", "pue", "tti", "fx", "price")
    raw_cols = [c.lower() for c in req.columns] if not req.empty else []
    checks.append({"check": "no BDT/PUE/TTI/FX columns in raw logs", "ok": not any(
        any(f == part for part in c.split("_")) for c in raw_cols for f in forbidden), "detail": ""})
    if not req.empty:
        meas = req[req["phase"] == "measure"]
        checks.append({"check": "raw measure rows", "ok": True,
                       "detail": f"total={len(meas)} ok={int((meas['status'] == 'ok').sum())} "
                                 f"timeout={int((meas['status'] == 'timeout').sum())} error={int((meas['status'] == 'error').sum())}"})
    if not params_df.empty:
        checks.append({"check": "model_c_parameters rows have source_rows", "ok":
                       bool((params_df["source_rows"].fillna(0) > 0).all()), "detail": ""})
    checks.append({"check": "anthropic_count_tokens off (zero API model calls)",
                   "ok": cfg.get("anthropic_count_tokens") is not True, "detail": ""})
    pd.DataFrame(checks).to_csv(rdir / "summary_selfcheck.csv", index=False)


def write_missing(rdir, miss: Missing, warnings: list[str], cost_df):
    lines = ["# Missing inputs", "",
             "Every NA in the exported tables traces to one of the inputs below. No typical/default values were "
             "substituted. Fill the input (economics_scenarios.yaml, published_reference.csv or config.yaml) and "
             "re-run `python analyze_and_export.py`.", ""]
    if warnings:
        lines += ["## Warnings", ""] + [f"- {w}" for w in warnings] + [""]
    lines += ["| Missing input | Affected outputs |", "|---|---|"]
    for k in sorted(miss.items):
        lines.append(f"| `{k}` | {', '.join(sorted(miss.items[k]))} |")
    if not cost_df.empty and "c_C_bdt" in cost_df:
        lines += ["", f"cost_scenarios.csv: {int(cost_df['c_C_bdt'].notna().sum())}/{len(cost_df)} rows have c_C."]
    (rdir / "missing_inputs.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------- LaTeX
def tex_escape(s) -> str:
    return str(s).replace("\\", "\\textbackslash{}").replace("_", "\\_").replace("%", "\\%").replace("&", "\\&").replace("#", "\\#")


def ci_cell(m, lo, hi, d=3):
    if na(m):
        return "NA"
    if na(lo) or na(hi):
        return f"{m:.{d}f}"
    return f"{m:.{d}f} [{lo:.{d}f}, {hi:.{d}f}]"


def write_tex(rdir, fert, params, tq, anc, econ, pub, cfg, warnings, kwall_status):
    out = ["% Auto-generated by analyze_and_export.py. Requires \\usepackage{booktabs,threeparttable}.", ""]
    n_tok = cfg["tokenizer_sample_size"]
    pricing_date = "NA (published_reference.csv empty)"
    if not pub.empty and pub["access_date"].notna().any():
        pricing_date = ", ".join(sorted(pub["access_date"].dropna().astype(str).unique()))
    common_notes = [
        "ben\\_Latn is romanized (transliterated) Bangla from Belebele, not natural code-mixed Banglish.",
        "The Gemma tokenizer is used as a proxy for Gemini; o200k\\_base as a proxy for OpenAI models (marked $^\\dagger$).",
        "ASSUMPTION\\_BOUND: where no published Model A score exists, Model A's pass rate is set to 1.0, biasing the comparison against Model C.",
        f"Pricing snapshot date(s): {tex_escape(pricing_date)}.",
        f"PUE\\textsubscript{{edge}} is a SCENARIO parameter (values {econ['pue_edge']['values']}, unsourced); "
        f"$\\alpha$ (backup share) is a SCENARIO parameter (values {econ['alpha_backup_share']['values']}); "
        f"k\\textsubscript{{wall}}: {tex_escape(kwall_status)}.",
    ] + [tex_escape(w) for w in warnings]

    # Table 1: fertility
    out += ["\\begin{table}[t]\\centering\\small", "\\begin{threeparttable}",
            "\\caption{Cross-lingual token fertility $\\varphi$ = tokens(BN)/tokens(EN), mean [95\\% bootstrap CI].}",
            "\\begin{tabular}{llrr}", "\\toprule", "Tokenizer & Corpus & $n$ & $\\varphi$ (bn/en) \\\\", "\\midrule"]
    if not fert.empty:
        for r in fert[fert["pair"] == "bn/en"].to_dict("records"):
            name = tex_escape(r["tokenizer"]) + ("$^\\dagger$" if r["is_proxy"] else "")
            out.append(f"{name} & {tex_escape(r['corpus'])} & {r['n']} & {ci_cell(r['phi_mean'], r['phi_ci_lo'], r['phi_ci_hi'], 2)} \\\\")
    else:
        out.append("\\multicolumn{4}{c}{NA: Layer 1 not run} \\\\")
    out += ["\\bottomrule", "\\end{tabular}", "\\begin{tablenotes}\\footnotesize",
            f"\\item Raw text, no chat template or special tokens; up to N={n_tok} aligned rows per corpus (seeded sample).",
            ] + [f"\\item {x}" for x in common_notes] + ["\\end{tablenotes}", "\\end{threeparttable}", "\\end{table}", ""]

    # Table 2: Model C energy / throughput
    out += ["\\begin{table}[t]\\centering\\small", "\\begin{threeparttable}",
            "\\caption{Model C (RTX 3080 Ti) energy fit, throughput, VRAM and monthly capacity. Coefficients with 95\\% fit CIs.}",
            "\\begin{tabular}{lrlllrrrr}", "\\toprule",
            "Model & $k$ & $e_{pre}$ (J/tok) & $e_{dec}$ (J/tok) & $c_0$ (J) & Prefill TPS & Decode TPS & VRAM (MB) & $Q_{max}$/mo \\\\",
            "\\midrule"]
    if not params.empty:
        for r in params.to_dict("records"):
            out.append(f"{tex_escape(r['model'])} & {r['concurrency']} & {ci_cell(r.get('e_pre'), r.get('e_pre_ci_lo'), r.get('e_pre_ci_hi'), 4)} & "
                       f"{ci_cell(r.get('e_dec'), r.get('e_dec_ci_lo'), r.get('e_dec_ci_hi'), 4)} & "
                       f"{ci_cell(r.get('c0'), r.get('c0_ci_lo'), r.get('c0_ci_hi'), 1)} & {fmt(r.get('prefill_tps'), 0)} & "
                       f"{fmt(r.get('decode_tps'), 1)} & {fmt(r.get('peak_vram_mb'), 0)} & {fmt(r.get('Q_max_per_month'), 0)} \\\\")
    out += ["\\bottomrule", "\\end{tabular}", "\\begin{tablenotes}\\footnotesize",
            "\\item Energy is the NVML total-energy-counter delta per request (GPU only). $k>1$ rows: batch energy split equally over $k$; "
            "OLS coefficients are fitted at $k=1$ only.",
            f"\\item $Q_{{max}}$ = utilization\\_cap $\\times$ 30 d $\\times$ 86400 s $\\times$ throughput (utilization\\_cap = {econ['utilization_cap']['value']}, ASSUMPTION).",
            ] + [f"\\item {x}" for x in common_notes] + ["\\end{tablenotes}", "\\end{threeparttable}", "\\end{table}", ""]

    # Table 3: task feasibility + anchor
    out += ["\\begin{table}[t]\\centering\\small", "\\begin{threeparttable}",
            "\\caption{Task feasibility (pilot/indicative): mean [95\\% bootstrap CI] and $n$, thinking off.}",
            "\\begin{tabular}{lllllr}", "\\toprule", "Model & Task & Language & Metric & Score & $n$ \\\\", "\\midrule"]
    ns = {}
    if not tq.empty:
        for r in tq[~tq["think"]].sort_values(["model", "task", "language"]).to_dict("records"):
            ns.setdefault(r["task"], set()).add(int(r["n"]))
            lang = tex_escape(r["language"]) + (" (translit.)" if r["language"] == "bn_latn" else "")
            sg = "" if r["subgroup"] == "all" else f" [{tex_escape(r['subgroup'])}]"
            out.append(f"{tex_escape(r['model'])} & {tex_escape(r['task'])}{sg} & {lang} & {tex_escape(r['metric'])} & "
                       f"{ci_cell(r['mean'], r['ci_lo'], r['ci_hi'])} & {int(r['n'])} \\\\")
    if not anc.empty:
        out.append("\\midrule")
        out.append("\\multicolumn{6}{l}{\\emph{Anchor: Global-MMLU-Lite (published Model A rows)}} \\\\")
        for r in anc[anc["source"] != "local (this harness)"].to_dict("records"):
            out.append(f"{tex_escape(r['model'])} & t2 & {tex_escape(r['language'])} & {tex_escape(r['source'])} & "
                       f"{fmt(r.get('score'))} & {r.get('n') if not na(r.get('n')) else 'NA'} \\\\")
    n_note = "; ".join(f"{t}: n={sorted(v)}" for t, v in sorted(ns.items())) or "NA"
    out += ["\\bottomrule", "\\end{tabular}", "\\begin{tablenotes}\\footnotesize",
            f"\\item N per task (seeded samples): {tex_escape(n_note)}. OCR (t4) is reported separately for line and page images (CER over grapheme clusters, lower is better).",
            "\\item No per-subject or per-domain accuracy with $n<20$ is reported.",
            ] + [f"\\item {x}" for x in common_notes] + ["\\end{tablenotes}", "\\end{threeparttable}", "\\end{table}", ""]
    (rdir / "paper_tables.tex").write_text("\n".join(out), encoding="utf-8")


if __name__ == "__main__":
    main()

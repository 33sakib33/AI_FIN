"""Four-option LLM deployment cost model for Bangladesh (RQ1-RQ3).

Options
  A1  offshore API, billed per token
  A2  rented cloud GPU, billed per server-hour
  B   owned / colocated server
  C   small quantised model on a local GPU box (the measured RTX 3080 Ti)

  python cost_model_4opt.py [--mc N] [--mc-check M] [--seed 42]

Reads inputs/ (templates), ../economics_scenarios.yaml (shared Track 1 values, frozen at 15 Sep 2026) and the results
summary CSVs written by analyze_and_export.py, the token-count study and pass_rates_4opt.py (item pass rates; run it
first when results/raw/requests.csv changes). This module never reads results/raw/ and never calls a model.
Writes
  results/four_option_costs.csv      option x model x task x language x scenario (headline: BDT per successful task)
  results/crossover_volumes.csv      break-even volume, payback and NPV between options (cheapest config per option)
  results/archetype_feasibility.csv  RQ3 feasibility and RQ2 hurdle per organisation archetype
  results/missing_inputs_4opt.md     every NA traced to the input(s) that caused it
  and, when inputs allow: results/forecast_costs.csv; with --mc N (RQ3 headline keys, cost_inputs_4opt.yaml `rq3`):
  results/mc_summary.csv, mc_prob_c_le_a1.csv, mc_crossover.csv, sobol_indices.csv, mc_convergence.csv (--mc-check M),
  mc_summary_<date>.md and results/mc_decision_tree.txt (only if scikit-learn imports).
  feasibility_maps.py reuses build_engine() / headline_targets() for the deterministic RQ3 grids.

Every unknown is null and propagates to NA. Each value carries its evidence status and, when NA, the input keys that
caused it (V class below); the `missing` column lists them as short codes (M### = input key, named = structural reason)
defined once in missing_inputs_4opt.md. "n/a" = not applicable to that option (never traced). No typical/default
value is ever substituted.
"""
from __future__ import annotations

import argparse
import io
import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field, replace
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent
OPTIONS = ("A1", "A2", "B", "C")
PAIRS = tuple((OPTIONS[i], OPTIONS[j]) for i in range(4) for j in range(i + 1, 4))
PRICE_BASES = (("on_demand", "on_demand_usd_per_hour"), ("commit_1yr", "commit_1yr_usd_per_hour"),
               ("commit_3yr", "commit_3yr_usd_per_hour"), ("spot", "spot_usd_per_hour"))
COMMIT_BASES = {"commit_1yr", "commit_3yr"}
WILD = "*"
# strongest -> weakest; the WEB-* labels are the 2-Nov-2026 web-input labels (loading_decisions_2026-11-02.md)
STATUS_ORDER = ("VERIFIED", "WEB-OFFICIAL", "VERIFIED-SECONDARY", "WEB-RETAIL", "DERIVED", "WEB-SECONDARY", "ASSUMPTION",
                "ASSUMPTION_BOUND", "SCENARIO", "WEB-SNIPPET", "EXAMPLE", "OPEN")
F_ECON, F_CI, F_HW = "economics_scenarios.yaml", "inputs/cost_inputs_4opt.yaml", "inputs/hardware_profiles.yaml"
F_ARCH, F_RET, F_FC, F_MC = ("inputs/org_archetypes.yaml", "inputs/returns_inputs.yaml", "inputs/forecast_paths.yaml",
                             "inputs/mc_distributions.yaml")
F_REG = "inputs/task_registry.csv"
F_PR = "results/task_pass_rates.csv"


def code(c: str) -> str:
    """Structural NA reason (not an input gap); written as the bare code in the `missing` column."""
    return f"code:{c}"


CODE_DESC = {
    "no_item_pass_rule": "generative task without an item-level pass rule (optional threshold off): cost per success not defined; see cost per task and mean_quality_score",
    "think_pass_na": "item-level aggregates (threshold pass rates, macro-F1) are computed for think=false only",
    "missing_api_tokens_new_tasks": "results/api_token_counts.csv has no A1 token counts for this task x language yet (new tasks)",
    "l2_wait": "the k=1 L2 run predates localhost_wait_fixed_date, so its timing residual includes the ~2 s localhost wait: load-free overhead unknown (variants c_overhead=zero_lower_bound / l2_residual_incl_wait bound it)",
    "no_postfix_l3": "no L3 rows measured after localhost_wait_fixed_date (cross-check column only)",
    "pass0": "pass rate = 0: cost per success undefined",
    "succ0": "zero successful tasks: hurdle value undefined",
    "div0": "division by zero (zero seconds, capacity or volume)",
    "no_config": "no configuration of that option exists for this task / language",
    "parallel": "equal variable cost: cost lines are parallel, no crossover",
    "no_crossover": "RQ3: A1 is cheaper per success at every volume (C margin per task or per full box is not positive)",
    "no_saving": "no positive monthly saving at full load: payback / NPV undefined",
    "api_uncapped": "A1 is not capacity-bound (API rate limits not modelled)",
    "not_computed": "value not produced by this option's formula",
    "non_finite": "non-finite arithmetic",
    "unspecified": "unknown (no reason recorded)",
}
FLAG_DESC = {
    "energy_floor": "Model C energy per task floored at P_idle_loaded_w x seconds_per_task (the k=1 OLS fit, c0 <= 0, fell below it)",
    "vl_extrap": "image task: the L2 energy fit is text-only, image prefill energy extrapolated",
    "think_tout": "think=true: T_out = Ollama eval_count including thinking tokens",
    "img_text_only": "A1 image task without a published image-token formula: cost_per_task NA; cost_per_task_text_only_bdt excludes images",
    "img_formula": "A1 image tokens = image_count x formula(mean sent W, H) (api_image_tokens.csv)",
    "think_billed": "A1 scenario a1_think=on: thinking billed as output via t_think_multiplier (SCENARIO)",
    "thinking_excluded_lb": "A1 base: answer tokens only; thinking tokens (billed as output by this provider) are not counted (lower bound)",
    "price_scenario": "A1 dated price change / off-peak price scenario applied",
    "speed_scaled_energy_measured": "Model C box with throughput_scale != 1: speed scaled by memory bandwidth (SCENARIO); energy per task is the measured RTX 3080 Ti value",
    "gamma_lb": "gamma at the lower bound (no friction)",
    "pass_bound": "A1 pass = 1.0 ASSUMPTION_BOUND (biases against B / C)",
    "price_in": "A2 price is region-specific (India)", "price_us": "A2 price is a US list price",
    "price_other": "A2 price region not stated / not itemised",
}
PASS_BASIS_DESC = {
    "item_rule": "item rule on L3 scores (results/task_pass_rates.csv, think=false)",
    "tq_mean_think": "task_quality.csv mean (think=true; 'correct' rule only)",
    "tq_mean": "task_quality.csv mean (equivalent to the 'correct' item rule; task_pass_rates.csv row absent)",
    "no_item_pass_rule": "generative task: no item pass rule", "no_registry_row": "task absent from task_registry.csv",
    "api_quality": "inputs/api_quality.csv", "published": "published_reference.csv score",
    "ASSUMPTION_BOUND": "no API quality: pass = 1.0", "server_perf": "inputs/server_performance.csv",
    "c_same_model": "Model C item pass rate of the same model key (quantisation may differ)",
}
NOT_CAP = code("api_uncapped")


# =========================================================================== value with provenance
def _num(x):
    if isinstance(x, np.ndarray):
        return x.astype(float)
    if x is None or isinstance(x, (bool, np.bool_)):
        return None
    if isinstance(x, str):
        x = x.strip()
        if x.lower() in ("", "na", "nan", "null", "none"):
            return None
    try:
        f = float(x)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(f) else f


class V:
    """A number (float or numpy array for Monte Carlo) with provenance.

    v    value, or None when unknown
    miss frozenset of input keys that made it unknown (empty when v is known)
    st   frozenset of evidence statuses of every input that went into it
    Arithmetic propagates both: any unknown operand makes the result unknown and unions the keys.
    """
    __slots__ = ("v", "miss", "st")

    def __init__(self, v=None, miss=(), st=()):
        self.v = _num(v)
        self.st = frozenset(st)
        if self.v is None:
            m = frozenset(miss)
            self.miss = m if m else frozenset({"code:unspecified"})
        else:
            self.miss = frozenset()

    @property
    def ok(self) -> bool:
        return self.v is not None

    def __repr__(self):
        return f"V({self.v!r}, miss={sorted(self.miss)}, st={sorted(self.st)})"

    def _bin(self, o, f):
        o = lift(o)
        st = self.st | o.st
        if self.v is None or o.v is None:
            return V(None, self.miss | o.miss, st)
        with np.errstate(all="ignore"):
            return V(f(self.v, o.v), ("code:non_finite",), st)

    def __add__(self, o):
        return self._bin(o, lambda a, b: a + b)

    def __radd__(self, o):
        return lift(o)._bin(self, lambda a, b: a + b)

    def __sub__(self, o):
        return self._bin(o, lambda a, b: a - b)

    def __rsub__(self, o):
        return lift(o)._bin(self, lambda a, b: a - b)

    def __mul__(self, o):
        return self._bin(o, lambda a, b: a * b)

    def __rmul__(self, o):
        return lift(o)._bin(self, lambda a, b: a * b)

    def __pow__(self, o):
        return self._bin(o, lambda a, b: a ** b)

    def __rpow__(self, o):
        return lift(o)._bin(self, lambda a, b: a ** b)

    def __neg__(self):
        return self * -1.0

    def __truediv__(self, o):
        return vdiv(self, o)

    def __rtruediv__(self, o):
        return vdiv(lift(o), self)


def lift(x) -> V:
    return x if isinstance(x, V) else V(x)


def na(key: str, st=()) -> V:
    return V(None, (key,), st)


ZERO, ONE = V(0.0), V(1.0)


def vdiv(a, b, reason="code:div0") -> V:
    a, b = lift(a), lift(b)
    st = a.st | b.st
    if not a.ok or not b.ok:
        return V(None, a.miss | b.miss, st)
    if isinstance(b.v, np.ndarray) or isinstance(a.v, np.ndarray):
        with np.errstate(all="ignore"):
            out = np.where(np.asarray(b.v) != 0, np.asarray(a.v) / np.where(np.asarray(b.v) != 0, b.v, 1.0), np.nan)
        return V(out, (), st)
    if b.v == 0:
        return V(None, (reason,), st)
    return V(a.v / b.v, (), st)


def vceil(a: V) -> V:
    return V(np.ceil(a.v) if isinstance(a.v, np.ndarray) else float(math.ceil(a.v - 1e-9)), (), a.st) if a.ok else a


def vmax(a: V, lo: float) -> V:
    return V(np.maximum(a.v, lo), (), a.st) if a.ok else a


def vsum(xs) -> V:
    out = ZERO
    for x in xs:
        out = out + x
    return out


def vge(a: V, b: V):
    """a >= b as True / False / None (unknown); scalars only."""
    if not (a.ok and b.ok):
        return None
    return bool(float(a.v) >= float(b.v) - 1e-12)


def tv_and(*xs):
    if any(x is False for x in xs):
        return False
    if any(x is None for x in xs):
        return None
    return True


# =========================================================================== pure formulas (unit-tested)
def straight_line_monthly(capex, life_years, salvage=0.0):
    """Straight-line capital charge per month: capex x (1 - salvage) / (life_years x 12)."""
    return capex * (1 - salvage) / (life_years * 12)


def annuity_monthly(capex, life_years, annual_rate, salvage=0.0):
    """Capital recovery per month: (capex - PV(salvage)) x (r/12) / (1 - (1 + r/12)^-months)."""
    r = annual_rate / 12.0
    n = life_years * 12
    pv_salvage = capex * salvage / (1 + r) ** n
    return (capex - pv_salvage) * r / (1 - (1 + r) ** (-n))


def capacity_per_month(seconds_per_task, utilization_cap, hours_per_month=730.0):
    """Tasks one box can serve per month: 3600 x hours x utilization_cap / seconds_per_task."""
    return 3600.0 * hours_per_month * utilization_cap / seconds_per_task


def boxes_needed(q, capacity):
    return int(math.ceil(q / capacity - 1e-9))


def crossover_volume(f_i, c_i, f_j, c_j):
    """Monthly volume where options i and j cost the same: Q* = (F_i - F_j) / (c_j - c_i); None if parallel."""
    dc = c_j - c_i
    return None if dc == 0 else (f_i - f_j) / dc


def crossover_with_steps(f_box, f_site, cap, c_var, pass_c, a1_cps):
    """First monthly volume Q* (C tasks) at which C cost per success <= A1 cost per success, with step costs.

    C cost per success at Q = (ceil(Q / cap) x f_box + f_site + Q x c_var) / (Q x pass_c); A1 cost per success is flat.
    With margin d = pass_c x a1_cps - c_var per C task, k boxes break even at Q_k = (k f_box + f_site) / d, which must lie
    within k x cap; the first such k is max(1, ceil(f_site / (d x cap - f_box))). No crossover when d <= 0 or
    d x cap <= f_box (A1 cheaper at every volume). Works on scalars or numpy arrays.
    Returns (q_star, no_crossover, k_boxes): q_star NaN where there is no crossover or an input is not finite;
    no_crossover True only where every input is finite and no crossover exists.
    """
    f_box, f_site, cap, c_var, pass_c, a1 = np.broadcast_arrays(*(np.asarray(x, float) for x in
                                                                  (f_box, f_site, cap, c_var, pass_c, a1_cps)))
    with np.errstate(all="ignore"):
        fin = (np.isfinite(f_box) & np.isfinite(f_site) & np.isfinite(cap) & np.isfinite(c_var) & np.isfinite(pass_c)
               & np.isfinite(a1))
        d = pass_c * a1 - c_var
        slope = d * cap - f_box
        ok = fin & (d > 0) & (slope > 0)
        k = np.where(ok, np.maximum(1.0, np.ceil(f_site / np.where(ok, slope, 1.0) - 1e-9)), np.nan)
        q = np.where(ok, (k * f_box + f_site) / np.where(ok, d, 1.0), np.nan)
    return q, fin & ~ok, k


def prob_le(a, b):
    """Share of draws with a <= b among draws where both are finite; (share or None, n_valid)."""
    a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float))
    ok = np.isfinite(a) & np.isfinite(b)
    n = int(ok.sum())
    return (float(np.mean(a[ok] <= b[ok] + 1e-15)) if n else None), n


def breakeven_multiplier(c_cps, a1_cps):
    """Factor by which A1 cost per success would have to rise for C (full load) to match it: C cps / A1 cps."""
    return c_cps / a1_cps


def b_required_tasks_per_s(f_month, a1_cost_per_task, hours_per_month=730.0, utilization_cap=0.70):
    """Busy-time throughput (tasks/s) at which a B server's fixed monthly cost per task equals A1's cost per task:
    F_B / (c_A1 x 3600 x hours x u_cap). Energy is excluded from F_B, so this is a lower bound."""
    return f_month / (a1_cost_per_task * 3600.0 * hours_per_month * utilization_cap)


def a2_required_tasks_per_s(price_usd_per_hour, gamma, fx, a1_cost_per_task, utilization_cap=1.0):
    """Busy-time throughput (tasks/s) at which a rented GPU matches A1's cost per task:
    price x gamma x FX / (c_A1 x 3600 x u_cap) (USD per hour, BDT per USD, BDT per task).
    utilization_cap = u_cap: rented 24/7, useful work in u_cap of the paid hours (as B). utilization_cap = 1 (default):
    on-demand hours matched to load, a lower bound."""
    return price_usd_per_hour * gamma * fx / (a1_cost_per_task * 3600.0 * utilization_cap)


def quality_flag(best_pass, threshold) -> str:
    """'quality_limited' when the best local pass rate is below the reporting threshold, else 'ok'; 'NA' when unknown.
    A reporting label only: it excludes nothing."""
    bp = lift(best_pass) if best_pass is not None else V(None, ("code:unspecified",))
    th = _num(threshold)
    if not bp.ok or th is None:
        return "NA"
    return "quality_limited" if float(bp.v) < th - 1e-12 else "ok"


def a1_cost_per_task_bdt(t_in, t_out, p_in, p_out, fx, gamma, think_multiplier=1.0, t_img=0.0):
    """(T_in x p_in + T_out x think_multiplier x p_out + T_img x p_in) / 1e6 x FX x gamma (prices in USD per 1M tokens)."""
    return (t_in * p_in + t_out * think_multiplier * p_out + t_img * p_in) / 1e6 * fx * gamma


def seconds_per_task(t_in, t_out, prefill_tps, decode_tps, overhead_s=0.0):
    """Capacity timing: T_in / prefill_tps + T_out / decode_tps + load-free overhead (k=1 L2 parameters)."""
    return t_in / prefill_tps + t_out / decode_tps + overhead_s


def energy_floor(e_fit, e_floor):
    """Energy per task = max(OLS fit, P_idle_loaded x seconds_per_task); a fit with c0 <= 0 can go below the idle
    draw (or negative) for very short outputs. Returns (energy, floor_binds). Unknown floor -> unknown energy."""
    if isinstance(e_fit, V) or isinstance(e_floor, V):
        a, b = lift(e_fit), lift(e_floor)
        if not (a.ok and b.ok):
            return V(None, a.miss | b.miss, a.st | b.st), False
        binds = bool(np.any(np.asarray(b.v) > np.asarray(a.v)))
        return V(np.maximum(a.v, b.v) if isinstance(a.v, np.ndarray) or isinstance(b.v, np.ndarray)
                 else max(a.v, b.v), (), a.st | b.st), binds
    return max(e_fit, e_floor), e_floor > e_fit


RULE_RE = re.compile(r"^\s*([a-z0-9_]+)\s*(<=|>=)\s*([0-9]*\.?[0-9]+)\s*$")


def parse_rule(rule):
    """'correct' -> ('correct', None, None); 'cer<=0.10' -> ('cer', '<=', 0.10); 'none' / blank -> None."""
    r = str(rule or "").strip().lower()
    if r in ("", "none", "nan"):
        return None
    if r == "correct":
        return ("correct", None, None)
    m = RULE_RE.match(r)
    if not m:
        raise ValueError(f"unparseable success rule: {rule!r}")
    return (m.group(1), m.group(2), float(m.group(3)))


def item_success(rule, score) -> bool:
    """One item passes the rule (score: accuracy 0/1, CER, field F1, ...)."""
    kind, op, thr = rule
    if kind == "correct":
        return score >= 1.0 - 1e-9
    return score <= thr + 1e-12 if op == "<=" else score >= thr - 1e-12


def rule_variants(reg_row: dict) -> list[tuple[str, str]]:
    """[(role, rule)] from a task_registry row: base rule plus sens1, sens2 ... thresholds; [] for 'none'."""
    base = parse_rule(reg_row.get("success_rule"))
    if base is None:
        return []
    out = [("base", str(reg_row.get("success_rule")).strip().lower())]
    sens = str(reg_row.get("success_sensitivity") or "").strip()
    if base[0] != "correct" and sens and sens.lower() != "nan":
        for i, s in enumerate(x for x in sens.split(";") if x.strip()):
            out.append((f"sens{i + 1}", f"{base[0]}{base[1]}{float(s):.2f}"))
    return out


def _prefixes(x) -> list[str]:
    return [p.strip() for p in str(x or "").split(";") if p.strip() and p.strip().lower() not in ("nan", "none")]


def macro_f1(pairs):
    """Macro-F1 over the gold label set from (pred, gold) pairs; a missing / unparsed prediction counts as an error
    (it is not added as a class). None when no gold labels."""
    def clean(x):
        s = "" if x is None else str(x).strip()
        return None if s.lower() in ("", "na", "nan", "none") else s
    pp = [(clean(p), clean(gl)) for p, gl in pairs]
    pp = [(p, gl) for p, gl in pp if gl is not None]
    if not pp:
        return None
    f1s = []
    for c in sorted({gl for _, gl in pp}):
        tp = sum(1 for p, gl in pp if p == c and gl == c)
        fp = sum(1 for p, gl in pp if p == c and gl != c)
        fn = sum(1 for p, gl in pp if gl == c and p != c)
        f1s.append(0.0 if tp == 0 else 2 * tp / (2 * tp + fp + fn))
    return sum(f1s) / len(f1s)


def pick_quality_rows(tq: pd.DataFrame, treg: dict):
    """One task_quality.csv row per (model, task, subgroup, language, think): the metric row preferred by
    task_registry.csv quality_metric (prefixes in order); a quality_metric_2 row (task_quality metric) is returned as the
    second quality value. Returns ([(row, row2_or_None)], stats)."""
    t = tq.copy()
    t["subgroup"] = t["subgroup"].fillna("all").astype(str) if "subgroup" in t else "all"
    keys = ["model", "task", "subgroup", "language", "think"]
    out, stats = [], {"keys": 0, "multi_metric_keys": 0, "ambiguous_keys": 0, "ambiguous_examples": []}
    for k, gr in t.groupby(keys, sort=False, dropna=False):
        rows = gr.to_dict("records")
        reg = treg.get(k[1]) or {}
        prefs, p2 = _prefixes(reg.get("quality_metric")), _prefixes(reg.get("quality_metric_2"))
        main = rows[0]
        if len(rows) > 1:
            stats["multi_metric_keys"] += 1
            cand = []
            for p in prefs:
                cand = [r for r in rows if str(r.get("metric")).startswith(p)]
                if cand:
                    break
            if len(cand) != 1:
                stats["ambiguous_keys"] += 1
                if len(stats["ambiguous_examples"]) < 5:
                    stats["ambiguous_examples"].append("/".join(map(str, k)) + f" metrics={[r.get('metric') for r in rows]}")
            main = cand[0] if cand else rows[0]
        second = None
        if p2 and p2[0] != "macro_f1":
            s = [r for r in rows if r is not main and str(r.get("metric")).startswith(p2[0])]
            second = s[0] if s else None
        out.append((main, second))
        stats["keys"] += 1
    return out, stats


def image_tokens(formula: str, w: float, h: float):
    """Billed tokens for one W x H image (planning/web_inputs/api_image_tokens.csv, provider docs read 2-Nov-2026).
    Returns None for an unknown formula."""
    if formula == "anthropic_28px":            # ceil(W/28) x ceil(H/28); downscale if long edge > 2576 px or > 4784 tokens
        s = min(1.0, 2576.0 / max(w, h))
        w2, h2 = w * s, h * s
        t = math.ceil(w2 / 28 - 1e-9) * math.ceil(h2 / 28 - 1e-9)
        if t > 4784:
            f = math.sqrt(4784.0 / t)
            t = math.ceil(w2 * f / 28 - 1e-9) * math.ceil(h2 * f / 28 - 1e-9)
        return float(t)
    if formula == "openai_patch32_x1.2":       # gpt-6-astra: ceil(ceil(W/32) x ceil(H/32) x 1.2), detail auto (no cap)
        return float(math.ceil(math.ceil(w / 32 - 1e-9) * math.ceil(h / 32 - 1e-9) * 1.2 - 1e-9))
    if formula == "qwen_32px_plus2":           # round(W/32) x round(H/32) (half to even), pixel caps, + 2 markers
        hb, wb = round(h / 32) * 32, round(w / 32) * 32
        if hb * wb > 2621440:
            f = math.sqrt(2621440 / (hb * wb))
            hb, wb = math.floor(h * f / 32) * 32, math.floor(w * f / 32) * 32
        if hb * wb < 4 * 32 * 32:
            f = math.sqrt(4 * 32 * 32 / max(1.0, hb * wb))
            hb, wb = math.ceil(h * f / 32) * 32, math.ceil(w * f / 32) * 32
        return hb * wb / 1024 + 2
    if formula == "gemini_fixed_1120":         # Gemini 4 / 3.x media_resolution default
        return 1120.0
    if formula == "gemini_legacy_tile_768":    # legacy rule: 258 if both sides <= 384, else 258 per crop tile (rounded up)
        if w <= 384 and h <= 384:
            return 258.0
        crop = math.floor(min(w, h) / 1.5)
        return 258.0 * math.ceil(w / crop - 1e-9) * math.ceil(h / crop - 1e-9)
    return None


def quality_feasible(pass_rate, threshold):
    """Infeasible when pass rate < threshold, regardless of cost. None when either is unknown."""
    if pass_rate is None or threshold is None:
        return None
    return bool(pass_rate >= threshold - 1e-12)


def residency_feasible(option, data_must_stay_in_bd):
    """A1 / A2 are excluded when data must stay in Bangladesh (no cloud region in Bangladesh)."""
    if option in ("B", "C"):
        return True
    if data_must_stay_in_bd is None:
        return None
    return not data_must_stay_in_bd


def npv_with_tax_shield(components, annual_saving, tax_rate, discount_rate, years, salvage_share=0.0):
    """NPV of an owned option vs an alternative. components: [(landed_cost, wdv_rate)], one per tax class.

    NPV = -sum(landed) + sum_y [S - t (S - D_y)] / (1 + r)^y + salvage x sum(landed) / (1 + r)^N,
    D_y = sum_c wdv_rate_c x WDV_c(y) (Income Tax Act 2023 written-down value), S = annual pre-tax cash saving.
    """
    total = vsum([c for c, _ in components]) if isinstance(components[0][0], V) else sum(c for c, _ in components)
    wdv = [c for c, _ in components]
    npv = -total
    for y in range(1, int(years) + 1):
        dep = 0.0
        for k, (_, rate) in enumerate(components):
            charge = rate * wdv[k]
            dep = charge + dep
            wdv[k] = wdv[k] - charge
        cf = annual_saving - tax_rate * (annual_saving - dep)
        npv = npv + cf / (1 + discount_rate) ** y
    return npv + salvage_share * total / (1 + discount_rate) ** int(years)


# --------------------------------------------------------------------------- Sobol (Saltelli sampling)
def saltelli_matrices(n: int, d: int, rng) -> tuple[np.ndarray, np.ndarray, list[np.ndarray]]:
    """A, B ~ U(0,1)^(n x d); AB_i = A with column i taken from B."""
    a, b = rng.random((n, d)), rng.random((n, d))
    abs_ = []
    for i in range(d):
        m = a.copy()
        m[:, i] = b[:, i]
        abs_.append(m)
    return a, b, abs_


def sobol_indices(f_a, f_b, f_ab, n_boot=200, rng=None):
    """First-order (Saltelli 2010) and total (Jansen 1999) indices with bootstrap 95% intervals.

    f_a, f_b: (n,) outputs at A and B; f_ab: list of d arrays, outputs at AB_i.
    Returns dict of arrays S1, S1_lo, S1_hi, ST, ST_lo, ST_hi and n_valid.
    """
    f_a, f_b = np.asarray(f_a, float), np.asarray(f_b, float)
    f_ab = [np.asarray(x, float) for x in f_ab]
    ok = np.isfinite(f_a) & np.isfinite(f_b)
    for x in f_ab:
        ok &= np.isfinite(x)
    f_a, f_b, f_ab = f_a[ok], f_b[ok], [x[ok] for x in f_ab]
    n, d = len(f_a), len(f_ab)
    out = {k: np.full(d, np.nan) for k in ("S1", "S1_lo", "S1_hi", "ST", "ST_lo", "ST_hi")}
    out["n_valid"] = n
    if n < 4:
        return out
    var = np.var(np.concatenate([f_a, f_b]))
    if not var > 0:
        return out
    rng = rng or np.random.default_rng(0)
    idx = rng.integers(0, n, (n_boot, n)) if n_boot else None
    if idx is not None:
        var_b = np.var(np.concatenate([f_a[idx], f_b[idx]], axis=1), axis=1)
        var_b[var_b <= 0] = np.nan
    for i, fab in enumerate(f_ab):
        out["S1"][i] = np.mean(f_b * (fab - f_a)) / var
        out["ST"][i] = 0.5 * np.mean((f_a - fab) ** 2) / var
        if idx is not None:
            s1b = np.mean(f_b[idx] * (fab[idx] - f_a[idx]), axis=1) / var_b
            stb = 0.5 * np.mean((f_a[idx] - fab[idx]) ** 2, axis=1) / var_b
            out["S1_lo"][i], out["S1_hi"][i] = np.nanpercentile(s1b, [2.5, 97.5])
            out["ST_lo"][i], out["ST_hi"][i] = np.nanpercentile(stb, [2.5, 97.5])
    return out


def sample_from_u(spec: dict, u: np.ndarray) -> np.ndarray:
    """Inverse-CDF transform of U(0,1) draws for the distributions allowed in mc_distributions.yaml."""
    from scipy import stats
    d, p = spec["dist"], spec["params"]
    if d == "uniform":
        return p["low"] + u * (p["high"] - p["low"])
    if d == "triangular":
        lo, mo, hi = p["low"], p["mode"], p["high"]
        return stats.triang(c=(mo - lo) / (hi - lo), loc=lo, scale=hi - lo).ppf(u)
    if d == "normal":
        return stats.norm(p["mean"], p["sd"]).ppf(u)
    if d == "lognormal":
        return np.exp(p["mu"] + p["sigma"] * stats.norm.ppf(u))
    if d == "discrete":
        vals, probs = np.asarray(p["values"], float), np.asarray(p.get("probs") or [1] * len(p["values"]), float)
        cum = np.cumsum(probs / probs.sum())
        return vals[np.minimum(np.searchsorted(cum, u, side="right"), len(vals) - 1)]
    raise ValueError(f"unsupported distribution {d}")


def valid_dist(spec) -> bool:
    if not isinstance(spec, dict) or not spec.get("dist") or not isinstance(spec.get("params"), dict):
        return False
    need = {"uniform": ("low", "high"), "triangular": ("low", "mode", "high"), "normal": ("mean", "sd"),
            "lognormal": ("mu", "sigma"), "discrete": ("values",)}.get(spec["dist"])
    return bool(need) and all(spec["params"].get(k) is not None for k in need)


# =========================================================================== status / IO helpers
def norm_status(s) -> str:
    t = str(s or "").upper().replace("—", "-").replace("–", "-")
    t = re.sub(r"\s*-\s*", "-", t).strip()
    for k in ("WEB-OFFICIAL", "WEB-RETAIL", "WEB-SECONDARY", "WEB-SNIPPET", "VERIFIED-SECONDARY", "ASSUMPTION_BOUND",
              "VERIFIED", "DERIVED", "ASSUMPTION", "SCENARIO", "EXAMPLE", "OPEN", "MEASURED"):
        if t.startswith(k):
            return "DERIVED" if k == "MEASURED" else k
    return "UNLABELLED"


def weakest(sts) -> str:
    known = [s for s in sts if s in STATUS_ORDER]
    return max(known, key=STATUS_ORDER.index) if known else "NA"


def gv(d, *path):
    for p in path:
        if not isinstance(d, dict):
            return None
        d = d.get(p)
    return d


def as_bool(x):
    if isinstance(x, dict):
        x = x.get("value")
    if isinstance(x, (bool, np.bool_)):
        return bool(x)
    if isinstance(x, str) and x.strip().lower() in ("true", "false", "yes", "no", "1", "0"):
        return x.strip().lower() in ("true", "yes", "1")
    return None


def read_csv_commented(path: Path) -> pd.DataFrame | None:
    """CSV whose leading '#' lines are header comments (units, provenance)."""
    if not path.exists():
        return None
    lines = [ln for ln in path.read_text(encoding="utf-8-sig").splitlines() if not ln.lstrip().startswith("#")]
    if not lines or not lines[0].strip():
        return pd.DataFrame()
    return pd.read_csv(io.StringIO("\n".join(lines)), dtype=str, keep_default_na=False,
                       na_values=["", "NA", "null", "None"])


def fmt(x) -> str:
    if isinstance(x, V):
        x = x.v
    if x is None:
        return "NA"
    if isinstance(x, str):
        return x
    if isinstance(x, (bool, np.bool_)):
        return "true" if x else "false"
    if isinstance(x, (int, np.integer)):
        return str(int(x))
    xf = float(x)
    if math.isnan(xf):
        return "NA"
    if math.isinf(xf):
        return "inf"
    return f"{xf:.6g}"


# =========================================================================== context: inputs + provenance registry
class Ctx:
    def __init__(self, root: Path = ROOT):
        self.root, self.inputs, self.results = root, root / "inputs", root / "results"
        self.checked_profiles: set = set()
        self.gap_filled: list = []
        self.reg: dict[str, dict] = {}
        self.notes: list[str] = []
        self.skipped: list[tuple[str, str]] = []
        self.files: list[tuple[str, str]] = []
        self.econ = self._yaml(root / "economics_scenarios.yaml")
        self.ci = self._yaml(self.inputs / "cost_inputs_4opt.yaml")
        self.hw = self._yaml(self.inputs / "hardware_profiles.yaml")
        self.arch = self._yaml(self.inputs / "org_archetypes.yaml")
        self.ret = self._yaml(self.inputs / "returns_inputs.yaml")
        self.fc = self._yaml(self.inputs / "forecast_paths.yaml")
        self.mcd = self._yaml(self.inputs / "mc_distributions.yaml")
        self.gpu = self._csv(self.inputs / "gpu_rental_prices.csv")
        self.api = self._csv(self.inputs / "api_prices.csv")
        self.apiq = self._csv(self.inputs / "api_quality.csv")
        self.perf = self._csv(self.inputs / "server_performance.csv")
        self.treg = self._csv(self.inputs / "task_registry.csv")
        self.pub = self._csv(root / "published_reference.csv")

    def _rec(self, p: Path):
        rel = p.relative_to(self.root).as_posix() if p.is_relative_to(self.root) else str(p)
        mt = datetime.fromtimestamp(p.stat().st_mtime).strftime("%Y-%m-%d %H:%M") if p.exists() else "MISSING"
        self.files.append((rel, mt))

    def _yaml(self, p: Path) -> dict:
        self._rec(p)
        return (yaml.safe_load(p.read_text(encoding="utf-8")) or {}) if p.exists() else {}

    def _csv(self, p: Path):
        self._rec(p)
        return read_csv_commented(p)

    def res_csv(self, name: str, usecols=None):
        """Results summary CSVs only (never results/raw/)."""
        p = self.results / name
        self._rec(p)
        if not p.exists() or p.stat().st_size == 0:
            return None
        return pd.read_csv(p, keep_default_na=False, na_values=["NA", ""], usecols=usecols, low_memory=False)

    def register(self, key: str, status, source=None, note=None):
        self.reg.setdefault(key, {"status": norm_status(status) if status else "UNLABELLED", "source": source,
                                  "note": note})

    def inp(self, fname: str, key: str, entry) -> V:
        """Input leaf {value, status, source} -> V traced under 'fname:key'."""
        k = f"{fname}:{key}"
        if isinstance(entry, dict):
            val, st, src, note = entry.get("value"), entry.get("status"), entry.get("source"), entry.get("note")
        else:
            val, st, src, note = entry, None, None, None
            if entry is None:
                st, note = "OPEN", "key absent from the input file"
        self.register(k, st, src, note)
        v = _num(val)
        return V(v, (k,), (norm_status(st),) if (v is not None and st) else ())

    def inp_bool(self, fname: str, key: str, entry):
        k = f"{fname}:{key}"
        st = entry.get("status") if isinstance(entry, dict) else ("OPEN" if entry is None else None)
        self.register(k, st, entry.get("source") if isinstance(entry, dict) else None)
        return as_bool(entry), k

    def meas(self, fname: str, key: str, value, status="DERIVED", note=None) -> V:
        k = f"{fname}:{key}"
        v = _num(value)
        if v is None:
            self.register(k, "OPEN", fname, note or "not available in the results file")
        return V(v, (k,), (status,) if v is not None else ())


# =========================================================================== global parameters
def scenario_values(ctx: Ctx, fname: str, key: str, entry, status_default="SCENARIO") -> list[V]:
    vals = entry.get("value") if isinstance(entry, dict) else entry
    st = norm_status(entry.get("status")) if isinstance(entry, dict) and entry.get("status") else status_default
    if vals is None:
        ctx.register(f"{fname}:{key}", "OPEN", None)
        return []
    return [V(x, (), (st,)) for x in (vals if isinstance(vals, list) else [vals]) if _num(x) is not None]


def econ_or_fill(ctx: Ctx, key: str, entry) -> V:
    """Track 1 value from economics_scenarios.yaml; only when it is null, the cost_inputs_4opt.yaml track1_gap_fills entry."""
    v = ctx.inp(F_ECON, key, entry)
    fill = gv(ctx.ci, "track1_gap_fills", key)
    if not v.ok and fill is not None:
        f = ctx.inp(F_CI, f"track1_gap_fills.{key}", fill)
        if f.ok:
            ctx.gap_filled.append((key, f.v, norm_status(fill.get("status")) if isinstance(fill, dict) else ""))
            return f
    return v


def load_globals(ctx: Ctx) -> dict:
    e, ci = ctx.econ, ctx.ci
    ctx.gap_filled = []
    g = {"H": ctx.inp(F_CI, "hours_per_month", ci.get("hours_per_month"))}
    g["fx_base"] = ctx.inp(F_ECON, "fx_bdt_per_usd", e.get("fx_bdt_per_usd"))
    g["fx_sens"] = scenario_values(ctx, F_CI, "fx_bdt_per_usd.sensitivity_values", gv(ci, "fx_bdt_per_usd", "sensitivity_values"))
    g["fx_sheet"] = _num(gv(ci, "fx_bdt_per_usd", "spreadsheet_value", "value"))
    g["gamma_base"] = econ_or_fill(ctx, "api_friction_gamma", e.get("api_friction_gamma"))
    opf = ci.get("offshore_payment_friction") or {}
    g["gamma_scen"] = {k: ctx.inp(F_CI, f"offshore_payment_friction.gamma_scenarios.{k}", ent)
                       for k, ent in (opf.get("gamma_scenarios") or {}).items()}
    g["gamma_lb"] = scenario_values(ctx, F_CI, "offshore_payment_friction.lower_bound_values", opf.get("lower_bound_values")) \
        if opf.get("lower_bound_values") is not None else []
    es = ci.get("electricity_scenarios") or {}
    g["tou_hours"] = ctx.inp(F_CI, "electricity_scenarios.tou_peak_hours_per_day", es.get("tou_peak_hours_per_day"))
    g["tou"] = {}
    for cat, ent in (es.get("tou") or {}).items():
        st = (norm_status(ent.get("status")),)
        pk, op = V(ent.get("peak"), (f"{F_CI}:electricity_scenarios.tou.{cat}.peak",), st), \
            V(ent.get("offpeak"), (f"{F_CI}:electricity_scenarios.tou.{cat}.offpeak",), st)
        g["tou"][cat] = (g["tou_hours"] * pk + (24 - g["tou_hours"]) * op) / 24.0
        ctx.register(f"{F_CI}:electricity_scenarios.tou.{cat}.peak", ent.get("status"), ent.get("source"))
    g["elec_vat"] = ctx.inp(F_CI, "electricity_scenarios.electricity_vat", es.get("electricity_vat"))
    fr = {}
    for k in ("reverse_charge_vat_rate", "withholding_rate_nonresident", "bank_fx_spread", "card_fee"):
        fr[k] = ctx.inp(F_CI, f"offshore_payment_friction.{k}", opf.get(k))
    for k in ("vat_reclaimable_if_registered", "payer_grosses_up_withholding"):
        fr[k] = ctx.inp_bool(F_CI, f"offshore_payment_friction.{k}", opf.get(k))
    g["friction"] = fr
    g["tariffs"] = {cat: econ_or_fill(ctx, f"grid_tariff_bdt_per_kwh.{cat}", ent)
                    for cat, ent in (e.get("grid_tariff_bdt_per_kwh") or {}).items()}
    g["diesel"] = ctx.inp(F_ECON, "diesel_bdt_per_litre", e.get("diesel_bdt_per_litre"))
    g["sfc"] = econ_or_fill(ctx, "generator_sfc_l_per_kwh", e.get("generator_sfc_l_per_kwh"))
    g["om"] = econ_or_fill(ctx, "generator_om_bdt_per_kwh", e.get("generator_om_bdt_per_kwh"))
    al = e.get("alpha_backup_share") or {}
    al_st = norm_status(al.get("status"))
    g["alpha_base"] = ctx.inp(F_ECON, "alpha_backup_share.base", {"value": al.get("base"), "status": al.get("status")})
    g["alpha_values"] = [V(x, (), (al_st,)) for x in (al.get("values") or [])]
    g["k_wall"] = ctx.inp(F_ECON, "k_wall", e.get("k_wall"))
    cs = ctx.res_csv("cost_scenarios.csv", usecols=lambda c: c in ("k_wall", "k_wall_status"))
    if cs is not None and len(cs) and "k_wall_status" in cs and str(cs["k_wall_status"].iloc[0]).upper().startswith("MEASURED"):
        g["k_wall"] = ctx.meas("results/cost_scenarios.csv", "k_wall (wall meter)", cs["k_wall"].iloc[0])
    g["u_cap"] = ctx.inp(F_ECON, "utilization_cap", e.get("utilization_cap"))
    g["always_on"], g["always_on_key"] = ctx.inp_bool(F_ECON, "always_on", e.get("always_on"))
    g["capex_cif_econ"] = ctx.inp(F_ECON, "hardware_capex_bdt_cif", e.get("hardware_capex_bdt_cif"))
    g["tti_econ"] = ctx.inp(F_ECON, "hardware_tti", e.get("hardware_tti"))
    g["a2_util"] = ctx.inp(F_CI, "a2_utilization", ci.get("a2_utilization"))
    fin = ci.get("finance") or {}
    g["lending"] = ctx.inp(F_CI, "finance.lending_rate_annual", fin.get("lending_rate_annual"))
    g["discount"] = ctx.inp(F_CI, "finance.discount_rate_annual", fin.get("discount_rate_annual"))
    g["tax"] = ctx.inp(F_CI, "finance.corporate_tax_rate", fin.get("corporate_tax_rate"))
    g["tax_listed"] = ctx.inp(F_CI, "finance.corporate_tax_rate_listed", fin.get("corporate_tax_rate_listed")) \
        if fin.get("corporate_tax_rate_listed") is not None else None
    g["rate_low"] = ctx.inp(F_CI, "finance.rate_low_case", fin.get("rate_low_case")) \
        if fin.get("rate_low_case") is not None else None
    g["wdv"] = {k: ctx.inp(F_CI, f"finance.tax_depreciation_wdv.{k}", ent)
                for k, ent in (fin.get("tax_depreciation_wdv") or {}).items()}
    ds = ci.get("depreciation_sensitivity") or {}
    g["life_values"] = scenario_values(ctx, F_CI, "depreciation_sensitivity.life_years_values", ds.get("life_years_values"))
    g["salvage_values"] = scenario_values(ctx, F_CI, "depreciation_sensitivity.salvage_share_values", ds.get("salvage_share_values"))
    g["maint_values"] = scenario_values(ctx, F_CI, "depreciation_sensitivity.maintenance_share_values", ds.get("maintenance_share_values"))
    g["volumes"] = scenario_values(ctx, F_CI, "volume_grid_tasks_per_month", ci.get("volume_grid_tasks_per_month"))
    mc_ = ci.get("model_c") or {}
    g["c_tin"], g["c_tin_alts"] = gv(mc_, "token_basis", "value") or "l3_measured", gv(mc_, "token_basis", "alternatives") or []
    g["c_ovh"], g["c_ovh_alts"] = (gv(mc_, "overhead_basis", "value") or "l2_residual",
                                   gv(mc_, "overhead_basis", "alternatives") or [])
    g["wait_fixed_date"] = str(gv(mc_, "localhost_wait_fixed_date", "value") or "")
    pr_ = ci.get("pass_rules") or {}
    g["gen_opt_on"] = as_bool(gv(pr_, "generative_optional_threshold", "enabled")) is True
    g["gen_opt"] = gv(pr_, "generative_optional_threshold") or {}
    a1 = ci.get("model_a1") or {}
    g["a1_proxy"], g["a1_proxy_alts"] = gv(a1, "token_proxy", "value") or "o200k", gv(a1, "token_proxy", "alternatives") or []
    g["a1_tin_src"] = gv(a1, "t_in_source_model", "value") or "prompt"
    g["a1_tout_src"] = gv(a1, "t_out_source_model", "value") or "pooled"
    g["a1_tout_stat"], g["a1_tout_alts"] = (gv(a1, "t_out_statistic", "value") or "median",
                                            gv(a1, "t_out_statistic", "alternatives") or [])
    g["a1_schema"] = as_bool(a1.get("include_schema_tokens"))
    g["a1_think_stat"] = gv(a1, "t_think_multiplier_statistic", "value") or "mean"
    g["a1_think_src"] = a1.get("t_think_multiplier_source_by_task") or {}
    g["a1_l2_cell"] = gv(a1, "l2_think_cell_task", "value") or "L2_think_in1200_out400"
    g["a1_think"], g["a1_think_alts"] = (str(gv(a1, "thinking", "value") or "off"),
                                         [str(x) for x in (gv(a1, "thinking", "alternatives") or [])])
    g["a1_band"], g["a1_band_alts"] = gv(a1, "pass_band", "value") or "band_high", gv(a1, "pass_band", "alternatives") or []
    g["a1_price_scen"] = ci.get("a1_price_scenarios") or {}
    pco = ci.get("post_cutoff_overrides") or {}
    g["post_cutoff_enabled"] = as_bool(pco.get("enabled")) is True
    g["post_cutoff_cases"] = pco.get("cases") or {}
    hl = ci.get("headline") or {}
    g["headline"] = {"volumes": scenario_values(ctx, F_CI, "headline.volumes", hl.get("volumes")),
                     "c_profile": gv(hl, "c_profile", "value"), "tariff_category": gv(hl, "tariff_category", "value"),
                     "exclude_prefix": gv(hl, "exclude_family_prefix", "value") or "appendix_"}
    ret = ctx.ret or {}
    hrs = ctx.inp(F_RET, "working_hours_per_month", ret.get("working_hours_per_month"))
    g["wage_per_min"] = {occ: ctx.inp(F_RET, f"wage_bdt_per_month.{occ}", ent) / (hrs * 60.0)
                         for occ, ent in (ret.get("wage_bdt_per_month") or {}).items()}
    g["minutes_saved"] = {t: ctx.inp(F_RET, f"minutes_saved_per_successful_task.{t}", ent)
                          for t, ent in (ret.get("minutes_saved_per_successful_task") or {}).items()}
    g["value_occ"] = {t: gv(ent, "value") for t, ent in (ret.get("value_occupation_by_task") or {}).items()}
    return g


def wage_per_minute(ctx: Ctx, g: dict, occ) -> V:
    w = g["wage_per_min"].get(occ)
    if w is None:
        k = f"{F_RET}:wage_bdt_per_month.{occ} (absent)"
        ctx.register(k, "OPEN")
        return na(k)
    return w


def value_per_success(ctx: Ctx, g: dict, task: str, occ=None) -> V:
    """minutes saved per successful task x wage per minute of the occupation (task default: value_occupation_by_task)."""
    occ = occ or g["value_occ"].get(task)
    mins = g["minutes_saved"].get(task)
    if mins is None:
        k = f"{F_RET}:minutes_saved_per_successful_task.{task} (absent)"
        ctx.register(k, "OPEN")
        mins = na(k)
    if occ is None:
        k = f"{F_RET}:value_occupation_by_task.{task} (absent)"
        ctx.register(k, "OPEN")
        return V(None, mins.miss | {k})
    return mins * wage_per_minute(ctx, g, occ)


def gamma_components(g: dict, vat_registered, vat_key: str | None = None) -> V:
    """Effective offshore payment multiplier from its components (see cost_inputs_4opt.yaml)."""
    fr = g["friction"]
    reclaim, reclaim_key = fr["vat_reclaimable_if_registered"]
    gross, gross_key = fr["payer_grosses_up_withholding"]
    if vat_registered is None:
        vatf = na(vat_key or "organisation vat_registered (null)")
    elif vat_registered and reclaim is True:
        vatf = ONE
    elif vat_registered and reclaim is None:
        vatf = na(reclaim_key)
    else:
        vatf = 1 + fr["reverse_charge_vat_rate"]
    if gross is True:
        whtf = vdiv(ONE, 1 - fr["withholding_rate_nonresident"])
    elif gross is False:
        whtf = ONE
    else:
        whtf = na(gross_key)
    return (1 + fr["bank_fx_spread"]) * (1 + fr["card_fee"]) * vatf * whtf


# =========================================================================== data: items (option x config x task key)
def load_task_registry(ctx: Ctx) -> dict:
    t = ctx.treg
    return {} if t is None or t.empty else {r["task"]: r for r in t.to_dict("records")}


def task_rules(g: dict, treg: dict, task: str):
    """[(role, rule)] for a task; [] = generative (no item rule); None = task absent from the registry."""
    r = treg.get(task)
    if r is None:
        return None
    rv = rule_variants(r)
    if not rv and g["gen_opt_on"]:
        thr = _num(gv(g["gen_opt"], task, "value"))
        if thr is not None:
            rv = [("optional", f"{(_prefixes(r.get('success_metric')) or ['score'])[0].lower()}>={thr:g}")]
    return rv


class PassRates:
    """Item pass rates (think=false) from results/task_pass_rates.csv (written by pass_rates_4opt.py)."""

    def __init__(self, ctx: Ctx):
        self.ctx = ctx
        df = ctx.res_csv("task_pass_rates.csv")
        self.ok = df is not None
        self.rate, self.meta = {}, {}
        for r in ([] if df is None else df.to_dict("records")):
            k = (r["model"], r["task"], str(r.get("subgroup") or "all"), r["language"])
            self.rate[k + (r["rule_role"],)] = (r.get("pass_rate"), str(r.get("success_rule")).lower())
            self.meta[k] = r

    def get(self, key4: tuple, role: str, rule: str) -> V:
        if not self.ok:
            k = f"{F_PR} (missing: run pass_rates_4opt.py)"
            self.ctx.register(k, "OPEN", None, "item pass rates aggregated from results/raw/requests.csv")
            return na(k)
        hit = self.rate.get(key4 + (role,))
        if hit is None or hit[1] != rule:
            k = f"{F_PR}: no row for {'/'.join(key4)} rule {rule} (re-run pass_rates_4opt.py)"
            self.ctx.register(k, "OPEN")
            return na(k)
        return self.ctx.meas(F_PR, f"{'/'.join(key4)}.{role}.pass_rate", hit[0])


def c_pass_values(ctx: Ctx, prs: PassRates, rules, key4, think: bool, tq_row: dict, kid: str):
    """Pass rate per rule role for one Model C key: item rule on L3 scores (think=false)."""
    FQ = "results/task_quality.csv"
    if rules is None:
        k = f"{F_REG}: no row for task {key4[1]} (add its success rule)"
        ctx.register(k, "OPEN")
        return {"base": na(k)}, {"base": "NA"}, "no_registry_row"
    if not rules:
        return {"base": na(code("no_item_pass_rule"))}, {"base": "none"}, "no_item_pass_rule"
    passd, rulesd, basis = {}, {}, "item_rule"
    for role, rule in rules:
        rulesd[role] = rule
        if think:
            passd[role] = ctx.meas(FQ, f"{kid}.mean", tq_row.get("mean")) if rule == "correct" \
                else na(code("think_pass_na"))
            basis = "tq_mean_think"
        else:
            v = prs.get(key4, role, rule)
            if not v.ok and rule == "correct" and _num(tq_row.get("mean")) is not None:
                v = ctx.meas(FQ, f"{kid}.mean", tq_row.get("mean"))  # identical to the item rule for 'correct'
                basis = "tq_mean"
            passd[role] = v
    return passd, rulesd, basis



def l2_overhead(ctx: Ctx, g: dict, fit_runs: dict) -> dict:
    """Load-free per-request overhead per model: median over k=1 L2 length-grid cells of
    e2e - T_in / prefill_tps - T_out / decode_tps. Flagged when the L2 run predates localhost_wait_fixed_date."""
    FC = "results/energy_calibration_cells.csv"
    cells = ctx.res_csv("energy_calibration_cells.csv")
    out = {}
    if cells is None:
        return out
    c = cells[cells["task"].astype(str).str.startswith("L2_len_")
              & (pd.to_numeric(cells["concurrency"], errors="coerce") == 1)
              & (cells["think"].astype(str).str.lower() == "false")]
    summ = []
    for m, gg in c.groupby("model"):
        res = (gg["e2e_s_mean"] - gg["prompt_eval_count_mean"] / gg["prefill_tps_mean"]
               - gg["eval_count_mean"] / gg["decode_tps_mean"]).dropna()
        raw = V(max(0.0, float(res.median())), (), ("DERIVED",)) if len(res) else na(f"{FC}: no k=1 L2 length cells for {m}")
        dates = sorted({f"{d[:4]}-{d[4:6]}-{d[6:]}" for rid in fit_runs.get(m, set())
                        for d in re.findall(r"(\d{8})T", rid)})
        fixed = g["wait_fixed_date"]
        contaminated = bool(fixed) and (not dates or dates[0] < fixed)
        out[m] = {"overhead": na(code("l2_wait")) if (contaminated and raw.ok) else raw,
                  "overhead_raw": raw, "contaminated": contaminated}
        summ.append(f"{m} {fmt(raw)} s{' (includes wait)' if contaminated else ''}")
    ctx.notes.append("Model C L2 timing residual (median over k=1 length cells; base overhead only when the L2 run is on or "
                     f"after localhost_wait_fixed_date {g['wait_fixed_date'] or 'NA'}): " + "; ".join(summ) + ".")
    return out


def c_pass_lookup(c_items):
    """(model, task, subgroup, language) -> {role: pass V} of think=false Model C keys (reused by A2 / B)."""
    out = {}
    for it in c_items:
        if not it["think"]:
            out.setdefault((it["model"], it["task"], it["subgroup"], it["language"]), it["kd"]["pass"])
    return out


def best_local_pass(c_items) -> dict:
    """(task, language) -> best Model C base-rule pass rate over models, think modes and subgroups (A1 pass band low)."""
    best = {}
    for it in c_items:
        p = it["kd"]["pass"].get("base")
        if p is None or not p.ok:
            continue
        k = (it["task"], it["language"])
        if k not in best or float(p.v) > float(best[k][0].v):
            best[k] = (p, it["model"])
    return {k: (V(v.v, (), v.st | {"DERIVED"}), m) for k, (v, m) in best.items()}


def load_c_items(ctx: Ctx, g: dict, treg: dict, prs: PassRates) -> list[dict]:
    tq = ctx.res_csv("task_quality.csv")
    if tq is None:
        ctx.skipped.append(("Model C rows", "results/task_quality.csv missing"))
        return []
    fits = ctx.res_csv("energy_calibration_fits.csv")
    params = ctx.res_csv("model_c_parameters.csv")
    tmpl = ctx.res_csv("template_overhead_tokens.csv")
    FF, FP, FT, FQ = ("results/energy_calibration_fits.csv", "results/model_c_parameters.csv",
                      "results/template_overhead_tokens.csv", "results/task_quality.csv")
    fitd, run_ids, fit_runs = {}, set(), {}
    if fits is not None:
        f1 = fits[(fits["fit_kind"] == "length_grid_ols") & (pd.to_numeric(fits["concurrency"], errors="coerce") == 1)]
        for r in f1.to_dict("records"):
            fitd[r["model"]] = {c: ctx.meas(FF, f"{r['model']}.{c}", r.get(c)) for c in ("c0", "e_pre", "e_dec")}
            fit_runs[r["model"]] = set(str(r.get("run_id") or "").split(";")) - {"", "nan"}
            run_ids |= fit_runs[r["model"]]
    elif params is not None:
        for r in params[pd.to_numeric(params["concurrency"], errors="coerce") == 1].to_dict("records"):
            fitd[r["model"]] = {c: ctx.meas(FP, f"{r['model']}.{c}", r.get(c)) for c in ("c0", "e_pre", "e_dec")}
    ctx.notes.append(f"Model C energy fits: {FF if fits is not None else FP} (k=1 length_grid_ols), run_id(s) "
                     f"{', '.join(sorted(run_ids)) or 'NA'}; read as found at run time. Energy per task is floored at "
                     "P_idle_loaded_w x seconds_per_task (flag energy_floor) because fits with c0 <= 0 can undershoot.")
    pard = {}
    if params is not None:
        for r in params[pd.to_numeric(params["concurrency"], errors="coerce") == 1].to_dict("records"):
            m = r["model"]
            pard[m] = {"p_idle": ctx.meas(FP, f"{m}.P_idle_loaded_w", r.get("P_idle_loaded_w")),
                       "prefill": ctx.meas(FP, f"{m}.prefill_tps", r.get("prefill_tps")),
                       "decode": ctx.meas(FP, f"{m}.decode_tps", r.get("decode_tps")),
                       "hardware": str(r.get("hardware") or "NA")}
    tmd = {}
    if tmpl is not None:
        for r in tmpl.to_dict("records"):
            tmd[(r["tokenizer"], r["task"], r["language"])] = r.get("template_tokens")
    ovh = l2_overhead(ctx, g, fit_runs)
    if not prs.ok:
        ctx.notes.append(f"{F_PR} not found: threshold pass rules are NA (run `python pass_rates_4opt.py`).")
    prof_cs = [pid for pid, p in (ctx.hw.get("profiles") or {}).items() if p.get("option") == "C"] or [None]
    picked, qs = pick_quality_rows(tq, treg)
    ctx.notes.append(f"task_quality.csv: {qs['keys']} model x task x subgroup x language x think keys; "
                     f"{qs['multi_metric_keys']} with several metric rows (resolved by task_registry.csv quality_metric); "
                     f"{qs['ambiguous_keys']} ambiguous (first row used)"
                     + (": " + "; ".join(qs["ambiguous_examples"]) if qs["ambiguous_examples"] else "") + ".")
    items = []
    for r, r2 in picked:
        m, task, sub, lang = r["model"], r["task"], str(r.get("subgroup") or "all"), r["language"]
        think = as_bool(str(r["think"])) is True
        kid = f"{m}/think={think}/{task}/{sub}/{lang}"
        key4 = (m, task, sub, lang)
        fd = fitd.get(m) or {c: na(f"{FF}: no k=1 length_grid_ols fit for {m}") for c in ("c0", "e_pre", "e_dec")}
        pd_ = pard.get(m) or {c: na(f"{FP}: no concurrency=1 row for {m}") for c in ("p_idle", "prefill", "decode")}
        od = ovh.get(m) or {"overhead": na(f"results/energy_calibration_cells.csv: no k=1 L2 length cells for {m}"),
                            "overhead_raw": na(f"results/energy_calibration_cells.csv: no k=1 L2 length cells for {m}"),
                            "contaminated": False}
        metric = str(r.get("metric") or "NA")
        passd, rulesd, pbasis = c_pass_values(ctx, prs, task_rules(g, treg, task), key4, think, r, kid)
        meta = prs.meta.get(key4)
        xpost = _num((meta or {}).get("l3_e2e_postfix_mean_s")) if not think else None
        tt = tmd.get((m, task, lang))
        tr = treg.get(task, {})
        p2 = _prefixes(tr.get("quality_metric_2"))
        if not p2:
            q2, metric2 = None, ""
        elif p2[0] == "macro_f1":
            metric2 = "macro_f1"
            q2 = na(code("think_pass_na")) if think else ctx.meas(F_PR, f"{'/'.join(key4)}.macro_f1", (meta or {}).get("macro_f1"))
        elif r2 is not None:
            metric2 = str(r2.get("metric"))
            q2 = ctx.meas(FQ, f"{kid}.{metric2}.mean", r2.get("mean"))
        else:
            metric2 = p2[0]
            q2 = ctx.meas(FQ, f"{kid}: no '{p2[0]}' metric row", None)
        kd = {"tin": ctx.meas(FQ, f"{kid}.mean_prompt_eval_count", r.get("mean_prompt_eval_count")),
              "tout": ctx.meas(FQ, f"{kid}.mean_eval_count", r.get("mean_eval_count")),
              "xchk": V(xpost, (), ("DERIVED",)) if xpost is not None else na(code("no_postfix_l3")),
              "quality": ctx.meas(FQ, f"{kid}.{metric}.mean (quality score)", r.get("mean")), "quality2": q2,
              "pass": passd, "rules": rulesd, "n": _num(r.get("n")),
              "template": ctx.meas(FT, f"{m}/{task}/{lang}.template_tokens", tt)}
        for pid in prof_cs:   # one item per C box profile (energy = measured fit; speed scaled by the profile)
            items.append({"option": "C", "cfg": f"{pid}|{m}|think={str(think).lower()}", "model": m, "think": think,
                          "provider": "", "hardware": pid, "measured_on": pd_.get("hardware", "NA") if isinstance(pd_.get("hardware"), str) else "NA",
                          "profile": pid, "task": task, "subgroup": sub, "language": lang, "metric": metric,
                          "metric2": metric2,
                          "modality": tr.get("modality") or "unknown",
                          "md": {**fd, **{k: v for k, v in pd_.items() if k != "hardware"}, **od},
                          "kd": kd, "pass_basis": pbasis, "pass_roles": set(passd) - {"base"}})
    return items


def _schema_tokens(note) -> V:
    s = str(note or "")
    if "schema" not in s.lower():
        return V(0.0, (), ("DERIVED",))
    m = re.search(r"~\s*(\d+(?:\.\d+)?)\s*tokens", s)
    return V(float(m.group(1)), (), ("DERIVED",)) if m else na("results/api_token_counts.csv: schema size not parseable from note")


def load_a1_tokens(ctx: Ctx, g: dict):
    FA = "results/api_token_counts.csv"
    df = ctx.res_csv("api_token_counts.csv")
    if df is None:
        return None, f"{FA} (missing; produced by the token-count study)"
    need = {"task", "language", "proxy", "source_model", "quantity", "n", "mean", "median", "p90", "note"}
    if not need <= set(df.columns):
        return None, f"{FA} (columns missing: {sorted(need - set(df.columns))})"
    df = df[~df["language"].astype(str).str.contains("/")]
    cells = ctx.res_csv("energy_calibration_cells.csv")
    proxies = [g["a1_proxy"]] + list(g["a1_proxy_alts"])
    stats_ = [g["a1_tout_stat"]] + list(g["a1_tout_alts"])
    out = {}
    for (task, lang), gg in df.groupby(["task", "language"]):
        d = {"t_in": {}, "schema": {}, "t_out": {}, "think": {}, "think_n": {}}
        for px in proxies:
            gp = gg[gg["proxy"] == px]
            k0 = f"{FA}:{task}/{lang}/{px}"
            r = gp[(gp["quantity"] == "t_in") & (gp["source_model"] == g["a1_tin_src"])]
            d["t_in"][px] = ctx.meas(FA, f"{task}/{lang}/{px}/t_in[{g['a1_tin_src']}].mean", r["mean"].iloc[0] if len(r) else None)
            d["schema"][px] = _schema_tokens(r["note"].iloc[0]) if len(r) else na(f"{k0}/t_in note (no row)")
            r = gp[(gp["quantity"] == "t_out") & (gp["source_model"] == g["a1_tout_src"])]
            for s in stats_:
                d["t_out"][(px, s)] = ctx.meas(FA, f"{task}/{lang}/{px}/t_out[{g['a1_tout_src']}].{s}",
                                               r[s].iloc[0] if len(r) and s in r else None)
            src = gv(g["a1_think_src"], task, "value") or gv(g["a1_think_src"], "default", "value") or "per_task"
            if src == "l2_think_cell":
                d["think"][px] = l2_think_multiplier(ctx, cells, g["a1_l2_cell"], lang)
                d["think_n"][px] = f"L2 cell {g['a1_l2_cell']} ({lang})"
            else:
                r = gp[(gp["quantity"] == "t_think_multiplier") & (gp["source_model"] == "pooled")]
                d["think"][px] = V(r[g["a1_think_stat"]].iloc[0], (f"{k0}/t_think_multiplier[pooled] (no row)",),
                                   ("SCENARIO",)) if len(r) else na(f"{k0}/t_think_multiplier[pooled] (no row)")
                d["think_n"][px] = f"n={int(float(r['n'].iloc[0]))}" if len(r) else "NA"
                if not len(r):
                    ctx.register(f"{k0}/t_think_multiplier[pooled] (no row)", "OPEN", FA)
        for q in ("image_count", "image_w_mean", "image_h_mean"):
            r = gg[gg["quantity"] == q]
            d[q] = V(r["mean"].iloc[0], (), ("DERIVED",)) if len(r) else None
        out[(task, lang)] = d
    return out, None


def l2_think_multiplier(ctx, cells, cell_task, lang) -> V:
    k = f"results/energy_calibration_cells.csv: no '{cell_task}' think rows for language {lang}"
    if cells is None:
        ctx.register(k, "OPEN")
        return na(k)
    c = cells[(cells["task"] == cell_task) & (cells["think"].astype(str).str.lower() == "true") & (cells["language"] == lang)]
    if c.empty:
        ctx.register(k, "OPEN")
        return na(k)
    n = pd.to_numeric(c["n"], errors="coerce")
    ev = pd.to_numeric(c["eval_count_mean"], errors="coerce")
    th = pd.to_numeric(c["thinking_tokens_mean"], errors="coerce")
    ans = (n * (ev - th)).sum()
    return V((n * ev).sum() / ans, (), ("SCENARIO",)) if ans > 0 else na(k)


def a1_pass(ctx: Ctx, provider, model, task, lang, treg) -> tuple[V, str]:
    q = ctx.apiq
    if q is not None and not q.empty:
        m = q[(q["provider"] == provider) & (q["model"] == model) & (q["task"] == task) & (q["language"] == lang)]
        m = m[m["pass_rate"].notna()]
        if len(m):
            r = m.iloc[0]
            return V(r["pass_rate"], (), (norm_status(r.get("status")),)), "api_quality"
    pb = (treg.get(task) or {}).get("published_benchmark")
    p = ctx.pub
    if pb and isinstance(pb, str) and p is not None and not p.empty:
        m = p[(p["model"] == model) & (p["language"] == lang) & p["benchmark"].fillna("").str.contains(pb, case=False)]
        m = m[m["score"].notna()]
        if len(m):
            s = float(m.iloc[0]["score"])
            note = str(m.iloc[0].get("notes") or "")
            st = "WEB-SECONDARY" if "WEB-SECONDARY" in note else ("WEB-OFFICIAL" if "WEB-OFFICIAL" in note else "VERIFIED")
            return V(s / 100 if s > 1 else s, (), (st,)), "published"
    return V(1.0, (), ("ASSUMPTION_BOUND",)), "ASSUMPTION_BOUND"


def load_a1_items(ctx: Ctx, g: dict, treg: dict, c_keys=(), best_local=None) -> list[dict]:
    """A1 rows per API model x (task, language) of api_token_counts.csv, plus every measured Model C (task, language)
    that the token counts do not cover (tokens NA, code missing_api_tokens_new_tasks)."""
    api = ctx.api
    if api is None or api.empty:
        ctx.skipped.append(("A1 rows", "inputs/api_prices.csv has no rows"))
        return []
    tokens, tok_miss = load_a1_tokens(ctx, g)
    if tokens is None:
        ctx.register(tok_miss, "OPEN", None, "A1 tokens per task")
    uncovered = sorted(set(c_keys) - set(tokens)) if tokens else []
    if uncovered:
        ctx.notes.append(f"A1: {len(uncovered)} measured task x language keys are not in results/api_token_counts.csv "
                         f"(code missing_api_tokens_new_tasks): {', '.join('/'.join(k) for k in uncovered)}.")
    FP = "inputs/api_prices.csv"
    items = []
    for r in api.to_dict("records"):
        prov, model = str(r["provider"]), str(r["model"])
        st = r.get("status")
        base = f"{prov}/{model}"
        price = {c: ctx.inp(FP, f"{base}.{c}", {"value": r.get(c), "status": st, "source": r.get("source_url")})
                 for c in ("p_in_usd_per_1m", "p_out_usd_per_1m")}
        rb = as_bool(r.get("reasoning_billed_as_output"))
        rkey = f"{FP}:{base}.reasoning_billed_as_output"
        ctx.register(rkey, st if rb is not None else "OPEN", r.get("source_url"))
        def _clean(x):
            s = "" if x is None else str(x).strip()
            return "" if s.lower() in ("", "na", "nan", "none") else s
        img = {"base": _clean(r.get("image_formula")) or "NA", "alt": _clean(r.get("image_formula_alt"))}
        keys = sorted(set(tokens) | set(uncovered)) if tokens else [(WILD, WILD)]
        for task, lang in keys:
            tok = tokens.get((task, lang)) if tokens else None
            tmiss = tok_miss if tokens is None else code("missing_api_tokens_new_tasks")
            image = bool(tok and tok.get("image_count") is not None and tok["image_count"].ok and tok["image_count"].v > 0)
            rules = task_rules(g, treg, task) if task != WILD else None
            pass_low, low_model = None, ""
            if task == WILD:
                pas, pbasis = na(tok_miss), "NA"
            elif rules == []:
                pas, pbasis = na(code("no_item_pass_rule")), "no_item_pass_rule"
            else:
                pas, pbasis = a1_pass(ctx, prov, model, task, lang, treg)
                if pbasis == "ASSUMPTION_BOUND":   # band: upper 1.0 (base), lower = best local pass rate
                    bl = (best_local or {}).get((task, lang))
                    if bl is not None:
                        pass_low, low_model = bl
                    else:
                        k = f"{F_CI}:model_a1.pass_band (no local pass rate for {task}/{lang})"
                        ctx.register(k, "OPEN")
                        pass_low = na(k)
            items.append({"option": "A1", "cfg": base, "model": model, "think": "", "provider": prov, "hardware": "",
                          "tier": str(r.get("tier") or ""),
                          "profile": None, "task": task, "subgroup": "all" if task != WILD else WILD, "language": lang,
                          "metric": "", "modality": (treg.get(task) or {}).get("modality") or ("image" if image else "unknown"),
                          "price": price, "reasoning": rb, "reasoning_key": rkey, "tok": tok, "tok_miss": tmiss,
                          "image": image, "img_formula": img, "pass": pas, "pass_low": pass_low,
                          "pass_low_model": low_model, "pass_basis": pbasis})
    return items


def _perf_rows(ctx: Ctx, option: str, hw_id: str) -> list[dict]:
    p = ctx.perf
    if p is None or p.empty:
        return []
    return p[(p["option"] == option) & (p["hardware_id"] == hw_id)].to_dict("records")


def _perf_item_fields(ctx, option, hw_id, r, cpass) -> dict:
    FS = "inputs/server_performance.csv"
    k = f"{hw_id}/{r['model']}/{r['task']}/{r.get('subgroup') or 'all'}/{r['language']}"
    src = {"status": r.get("status"), "source": r.get("source")}
    s = ctx.inp(FS, f"{option}:{k}.seconds_per_task", {"value": r.get("seconds_per_task"), **src})
    e = ctx.inp(FS, f"{option}:{k}.energy_wh_per_task", {"value": r.get("energy_wh_per_task"), **src})
    pr = ctx.inp(FS, f"{option}:{k}.pass_rate", {"value": r.get("pass_rate"), **src})
    basis, cp = "server_perf", None
    if not pr.ok:
        c = cpass.get((r["model"], r["task"], r.get("subgroup") or "all", r["language"]))
        if c is not None:
            cp, pr = c, c["base"]
            basis = "c_same_model"
    return {"model": r["model"], "task": r["task"], "subgroup": r.get("subgroup") or "all", "language": r["language"],
            "perf": {"s": s, "e_wh": e}, "pass": pr, "c_pass": cp, "pass_roles": (set(cp) - {"base"}) if cp else set(),
            "pass_basis": basis}


def load_a2_items(ctx: Ctx, g: dict, cpass: dict) -> list[dict]:
    gpu = ctx.gpu
    if gpu is None or gpu.empty:
        ctx.skipped.append(("A2 rows", "inputs/gpu_rental_prices.csv has no rows"))
        return []
    FG = "inputs/gpu_rental_prices.csv"
    items, skipped = [], 0
    for r in gpu.to_dict("records"):
        hw = f"{r['provider']}/{r['sku']}"
        rows = _perf_rows(ctx, "A2", hw)
        for basis, col in PRICE_BASES:
            if _num(r.get(col)) is None:
                skipped += 1
                continue
            price = ctx.inp(FG, f"{hw}.{col}", {"value": r.get(col), "status": r.get("status"), "source": r.get("source_url")})
            common = {"option": "A2", "cfg": f"{hw}/{basis}", "provider": r["provider"], "hardware": f"{r['sku']} ({r['gpu']})",
                      "think": "", "profile": None, "metric": "", "modality": "", "price": price, "price_basis": basis,
                      "region_basis": r.get("region_basis") or ""}
            if rows:
                for pr in rows:
                    items.append({**common, **_perf_item_fields(ctx, "A2", hw, pr, cpass)})
            else:
                k = f"inputs/server_performance.csv: no A2 row for {hw} (throughput not measured)"
                ctx.register(k, "OPEN", None, "A2 capacity needs measured throughput on that GPU")
                items.append({**common, "model": WILD, "task": WILD, "subgroup": WILD, "language": WILD,
                              "perf": {"s": na(k), "e_wh": na(k)}, "pass": na(k), "pass_basis": "NA"})
    ctx.notes.append(f"A2: {skipped} price cells blank in gpu_rental_prices.csv (basis not listed by the provider); "
                     "those price bases are skipped, not NA.")
    return items


def load_b_items(ctx: Ctx, g: dict, cpass: dict) -> list[dict]:
    items = []
    for pid, p in (ctx.hw.get("profiles") or {}).items():
        if p.get("option") != "B":
            continue
        rows = _perf_rows(ctx, "B", pid)
        common = {"option": "B", "provider": "", "hardware": pid, "think": "", "profile": pid, "metric": "", "modality": ""}
        if rows:
            for pr in rows:
                f = _perf_item_fields(ctx, "B", pid, pr, cpass)
                items.append({**common, "cfg": f"{pid}/{f['model']}", **f})
        else:
            k = f"inputs/server_performance.csv: no B row for {pid} (energy / throughput not measured)"
            ctx.register(k, "OPEN", None, "B capacity and energy need measurement on the chosen server")
            items.append({**common, "cfg": f"{pid}/{WILD}", "model": WILD, "task": WILD, "subgroup": WILD,
                          "language": WILD, "perf": {"s": na(k), "e_wh": na(k)}, "pass": na(k), "pass_basis": "NA"})
    return items


# =========================================================================== scenarios
@dataclass
class Scen:
    sid: str = "base"
    tariff_category: str | None = None
    tariff: V = field(default_factory=lambda: na("n/a"))
    pue: V | None = None          # explicit override (Monte Carlo); otherwise the profile PUE at pue_level
    pue_level: str = "base"       # base | low | high (profile pue / pue_low / pue_high)
    alpha: V = field(default_factory=lambda: na("n/a"))
    fx: V = field(default_factory=lambda: na("n/a"))
    gamma: V = field(default_factory=lambda: na("n/a"))
    gamma_label: str = "base"
    c_tin: str = "l3_measured"
    c_ovh: str = "l2_residual"
    pass_role: str = "base"
    a1_proxy: str = "o200k"
    a1_tout_stat: str = "median"
    a1_think: str = "off"
    a1_band: str = "band_high"
    a1_img: str = "base"
    a1_price: str = ""
    life: V | None = None
    salvage: V | None = None
    maint: V | None = None
    ov: dict = field(default_factory=dict)


REL = {"A1": {"fx", "gamma", "a1_proxy", "a1_tout", "a1_think", "a1_pass", "a1_img", "a1_price"},
       "A2": {"fx", "gamma", "u_cap", "pass_rule"},
       "B": {"alpha", "life", "salvage", "maint", "energy", "u_cap", "pass_rule", "pue", "rate"},
       "C": {"alpha", "c_tin", "c_ovh", "pass_rule", "life", "salvage", "maint", "energy", "u_cap", "pue", "rate"}}
COBASE_REL = {"A1": False, "A2": False, "B": True, "C": True}
NULL_CB = {"cid": "-", "cat": None, "tariff": na("n/a")}


def build_cobases(g: dict) -> list[dict]:
    """Scenario dimension without a base value (all values co-equal): the grid tariff category (organisation type).
    PUE now has a base per profile (hardware_profiles.yaml) and is a one-at-a-time variant."""
    return [{"cid": cat, "cat": cat, "tariff": tv} for cat, tv in g["tariffs"].items()]


POST_CUTOFF_TARGET = {"diesel_bdt_per_litre": ("ov", "diesel", "energy"), "generator_sfc_l_per_kwh": ("ov", "gen_sfc", "energy"),
                      "generator_om_bdt_per_kwh": ("ov", "gen_om", "energy"), "k_wall": ("ov", "k_wall", "energy"),
                      "utilization_cap": ("ov", "u_cap", "u_cap"), "fx_bdt_per_usd": ("set", "fx", "fx"),
                      "api_friction_gamma": ("set", "gamma", "gamma")}


def build_variants(ctx: Ctx, g: dict, treg: dict | None = None) -> list[dict]:
    """Base + one-at-a-time sensitivity variants. Each: sid, dims (what it changes), set (Scen fields), ov."""
    vs = [{"sid": "base", "dims": frozenset(), "set": {}, "ov": {}}]

    def add(sid, dims, set_=None, ov=None, **extra):
        vs.append({"sid": sid, "dims": frozenset(dims), "set": set_ or {}, "ov": ov or {}, **extra})

    ab = g["alpha_base"]
    for a in g["alpha_values"]:
        if not (ab.ok and abs(a.v - ab.v) < 1e-12):
            add(f"alpha={fmt(a)}", {"alpha"}, {"alpha": a})
    for f in g["fx_sens"]:
        add(f"fx={fmt(f)}", {"fx"}, {"fx": f})
    for name, gm in g["gamma_scen"].items():
        add(f"gamma={name}", {"gamma"}, {"gamma": gm, "gamma_label": name})
    for gm in g["gamma_lb"]:
        add(f"gamma={fmt(gm)}", {"gamma"}, {"gamma": gm, "gamma_label": "lower bound only (no friction)"})
    for lvl in ("low", "high"):
        add(f"pue={lvl}", {"pue"}, {"pue_level": lvl})
    if g["tou"]:
        add("tariff=tou_flat_load", {"energy"}, ov={f"tariff:{cat}": v for cat, v in g["tou"].items()})
    if g["elec_vat"].ok:
        add(f"electricity_vat={fmt(g['elec_vat'])}", {"energy"}, ov={"tariff_multiplier": 1 + g["elec_vat"]})
    if g.get("rate_low") is not None:
        add(f"rate={fmt(g['rate_low'])}", {"rate"}, ov={"lending": g["rate_low"], "discount": g["rate_low"]})
    if g.get("tax_listed") is not None:
        add(f"tax={fmt(g['tax_listed'])}", {"tax"}, ov={"tax": g["tax_listed"]})
    for alt in g["a1_think_alts"]:
        add(f"a1_think={alt}", {"a1_think"}, {"a1_think": alt})
    for alt in g["a1_band_alts"]:
        add(f"a1_pass={alt}", {"a1_pass"}, {"a1_band": alt})
    add("a1_image=alt_formula", {"a1_img"}, {"a1_img": "alt"})
    for pid, ps in g["a1_price_scen"].items():
        add(f"a1_price={pid}", {"a1_price"}, {"a1_price": pid}, only_cfg=set(ps.get("models") or []))
    for alt in g["c_tin_alts"]:
        add(f"c_token_basis={alt}", {"c_tin"}, {"c_tin": alt})
    for alt in g["c_ovh_alts"]:
        add(f"c_overhead={alt}", {"c_ovh"}, {"c_ovh": alt})
    roles = sorted({role for r in (treg or {}).values() for role, _ in rule_variants(r) if role.startswith("sens")})
    for role in roles:
        add(f"pass_rule={role}", {"pass_rule"}, {"pass_role": role})
    for alt in g["a1_proxy_alts"]:
        add(f"a1_proxy={alt}", {"a1_proxy"}, {"a1_proxy": alt})
    for alt in g["a1_tout_alts"]:
        add(f"a1_t_out={alt}", {"a1_tout"}, {"a1_tout_stat": alt})
    for lv in g["life_values"]:
        add(f"life={fmt(lv)}", {"life"}, {"life": lv}, life_value=lv.v)
    for sv in g["salvage_values"]:
        add(f"salvage={fmt(sv)}", {"salvage"}, {"salvage": sv})
    for mv in g["maint_values"]:
        add(f"maintenance={fmt(mv)}", {"maint"}, {"maint": mv})
    if g["post_cutoff_enabled"]:
        for cid, case in g["post_cutoff_cases"].items():
            ovs = case.get("overrides") or ({case.get("parameter"): {k: case.get(k) for k in ("value", "status", "source")}}
                                            if case.get("parameter") else {})
            dims, set_, ov = set(), {}, {}
            for par, ent in ovs.items():
                par = str(par or "")
                k = f"{F_CI}:post_cutoff_overrides.cases.{cid}.{par}"
                ctx.register(k, ent.get("status"), ent.get("source"))
                val = V(ent.get("value"), (k,), (norm_status(ent.get("status")),))
                if par.startswith("grid_tariff_bdt_per_kwh."):
                    ov[f"tariff:{par.split('.', 1)[1]}"] = val
                    dims.add("energy")
                elif par in POST_CUTOFF_TARGET:
                    kind, name, dim = POST_CUTOFF_TARGET[par]
                    (set_ if kind == "set" else ov)[name] = val
                    dims.add(dim)
                else:
                    ctx.notes.append(f"post_cutoff_overrides case {cid}: parameter '{par}' is not supported; skipped.")
            if dims:
                add(cid, dims, set_, ov, date=case.get("date"))
    return vs


def make_scen(g: dict, cb: dict, var: dict) -> Scen:
    s = Scen(tariff_category=cb["cat"], tariff=cb["tariff"], alpha=g["alpha_base"], fx=g["fx_base"],
             gamma=g["gamma_base"], c_tin=g["c_tin"], c_ovh=g["c_ovh"], a1_proxy=g["a1_proxy"],
             a1_tout_stat=g["a1_tout_stat"], a1_think=g["a1_think"], a1_band=g["a1_band"])
    s = replace(s, sid=var["sid"], **var["set"])
    s.ov = dict(var["ov"])
    return s


def profile_uses_fx(prof: dict | None) -> bool:
    if not prof:
        return False
    return any(_num(gv(c, "cif_usd", "value")) is not None for c in (prof.get("components") or {}).values())


# =========================================================================== cost engine
def ovr(sc: Scen, name: str, default: V) -> V:
    return sc.ov.get(name, default)


def ovm(sc: Scen, name: str) -> V:
    return sc.ov.get(name, ONE)


def t_blended(g: dict, sc: Scen) -> V:
    """Blended BDT/kWh: (1 - alpha) x grid + alpha x (diesel x SFC + O&M); alpha = 0 needs no generator inputs."""
    tg = ovr(sc, f"tariff:{sc.tariff_category}", sc.tariff) * ovm(sc, "tariff_multiplier")
    alpha = sc.alpha
    if alpha.ok and np.all(np.asarray(alpha.v) == 0):
        return V(tg.v, tg.miss, tg.st | alpha.st)
    diesel = ovr(sc, "diesel", g["diesel"]) * ovm(sc, "diesel_multiplier")
    gen = diesel * ovr(sc, "gen_sfc", g["sfc"]) + ovr(sc, "gen_om", g["om"])
    return (1 - alpha) * tg + alpha * gen


def landed_component(ctx: Ctx, g: dict, pid: str, prof: dict, cname: str, comp: dict, sc: Scen) -> dict:
    kp = f"{pid}.components.{cname}"
    f = {fld: ctx.inp(F_HW, f"{kp}.{fld}", comp.get(fld)) for fld in ("cif_usd", "cif_bdt", "tti", "logistics_bdt", "bd_retail_bdt")}
    cif_bdt, cif_usd, tti = f["cif_bdt"], f["cif_usd"], f["tti"]
    if prof.get("option") == "C" and not cif_bdt.ok and not cif_usd.ok:
        cif_bdt = g["capex_cif_econ"]
    if prof.get("option") == "C" and not tti.ok:
        tti = g["tti_econ"]
    tti = tti * ovm(sc, "tti_multiplier")
    cif = cif_bdt if cif_bdt.ok else (cif_usd * sc.fx if cif_usd.ok else V(None, cif_bdt.miss | cif_usd.miss))
    bkey = f"{F_HW}:{kp}.capex_basis"
    ctx.register(bkey, gv(comp, "capex_basis", "status") or "OPEN", gv(comp, "capex_basis", "source"))
    basis = str(gv(comp, "capex_basis", "value") or "")
    if not basis:
        r_cif, r_ret = cif.ok and tti.ok, f["bd_retail_bdt"].ok
        basis = "cif_tti" if r_cif and not r_ret else ("bd_retail" if r_ret and not r_cif else "")
    if basis == "cif_tti":
        land = cif * (1 + tti) + f["logistics_bdt"]
    elif basis == "bd_retail":
        land = f["bd_retail_bdt"] + (f["logistics_bdt"] if f["logistics_bdt"].ok else ZERO)
    else:
        land = V(None, {bkey} | cif.miss | tti.miss | f["bd_retail_bdt"].miss)
    cif_usd_eq = cif_usd if cif_usd.ok else vdiv(cif, sc.fx)
    return {"name": cname, "landed": land * ovm(sc, "capex_multiplier") * ovm(sc, "hw_price_multiplier"),
            "cif": cif, "cif_usd": cif_usd_eq, "tti": tti, "basis": basis or "NA", "tax_class": comp.get("tax_class")}


def capital(ctx: Ctx, g: dict, pid: str | None, sc: Scen) -> dict:
    prof = (ctx.hw.get("profiles") or {}).get(pid) if pid else None
    if not prof:
        k = f"{F_HW}: profile '{pid}' not found"
        ctx.register(k, "OPEN")
        m = na(k)
        return {"landed": m, "charge": m, "maint": m, "staff": m, "colo": ZERO, "method": "NA", "life": m,
                "salvage": m, "maint_share": m, "comps": [], "idle_w": m, "pue": m, "scale": m}
    comps = []
    for cname, comp in (prof.get("components") or {}).items():
        inc, ikey = ctx.inp_bool(F_HW, f"{pid}.components.{cname}.included", comp.get("included"))
        if inc is False:
            continue
        c = landed_component(ctx, g, pid, prof, cname, comp, sc)
        if inc is None:
            c["landed"] = na(ikey)
        tc = c["tax_class"]
        c["rate"] = g["wdv"].get(tc) or na(f"{F_CI}:finance.tax_depreciation_wdv.{tc} (unknown tax_class)")
        comps.append(c)
    landed = vsum([c["landed"] for c in comps]) if comps else na(f"{F_HW}:{pid}.components (none included)")
    life = sc.life if sc.life is not None else ctx.inp(F_HW, f"{pid}.life_years", prof.get("life_years"))
    salvage = sc.salvage if sc.salvage is not None else ctx.inp(F_HW, f"{pid}.salvage_share", prof.get("salvage_share"))
    ms = sc.maint if sc.maint is not None else ctx.inp(F_HW, f"{pid}.maintenance_share_per_year", prof.get("maintenance_share_per_year"))
    chk = _num(gv(prof, "total_landed_check_bdt", "value"))
    if chk is not None and landed.ok and not isinstance(landed.v, np.ndarray) and sc.sid == "base" \
            and abs(float(landed.v) - chk) > 0.5 and pid not in ctx.checked_profiles:
        ctx.notes.append(f"WARNING {pid}: sum of components {fmt(landed)} BDT differs from total_landed_check_bdt {chk:g}.")
    ctx.checked_profiles.add(pid)
    lend = ovr(sc, "lending", g["lending"])
    if lend.ok and float(np.max(lend.v)) > 0:
        charge, method = annuity_monthly(landed, life, lend, salvage), "annuity"
    else:
        charge, method = straight_line_monthly(landed, life, salvage), "straight_line"
    # absolute override (same value for every profile) then the multiplicative one (scales each profile's own staff)
    staff = ovr(sc, "staff", ctx.inp(F_HW, f"{pid}.staff_bdt_per_month", prof.get("staff_bdt_per_month")))
    if "staff_multiplier" in sc.ov:
        staff = staff * sc.ov["staff_multiplier"]
    colo = ctx.inp(F_HW, f"{pid}.colocation_bdt_per_month", prof.get("colocation_bdt_per_month")) \
        if "colocation_bdt_per_month" in prof else ZERO
    idle_w = ctx.inp(F_HW, f"{pid}.idle_power_w", prof.get("idle_power_w")) if "idle_power_w" in prof else None
    pkey = {"base": "pue", "low": "pue_low", "high": "pue_high"}.get(sc.pue_level, "pue")
    if sc.pue is not None:
        pue = sc.pue
    elif pkey in prof:
        pue = ctx.inp(F_HW, f"{pid}.{pkey}", prof.get(pkey))
    else:
        pue = na(f"{F_HW}:{pid}.{pkey} (absent)")
        ctx.register(f"{F_HW}:{pid}.{pkey} (absent)", "OPEN")
    scale = ctx.inp(F_HW, f"{pid}.throughput_scale", prof.get("throughput_scale")) if "throughput_scale" in prof else ONE
    return {"landed": landed, "charge": charge, "maint": ms * landed / 12.0, "staff": staff, "colo": colo,
            "method": method, "life": life, "salvage": salvage, "maint_share": ms, "comps": comps, "idle_w": idle_w,
            "pue": pue, "scale": scale}


def _base_core(option, it, **kw) -> dict:
    d = {"option": option, "notes": []}
    d.update(kw)
    return d


def core_C(ctx: Ctx, g: dict, it: dict, sc: Scen) -> dict:
    md, kd = it["md"], it["kd"]
    tin = kd["tin"] + kd["template"] if sc.c_tin == "l3_plus_template_upper" else kd["tin"]
    tout = kd["tout"]
    if sc.c_ovh == "zero_lower_bound":
        ovh = ZERO
    elif sc.c_ovh == "l2_residual_incl_wait":
        ovh = md["overhead_raw"]
    else:
        ovh = md["overhead"]
    capx = capital(ctx, g, it["profile"], sc)
    scale = capx["scale"]
    # measured speed (energy basis) and box speed (capacity): the profile's throughput_scale divides the token time
    s_meas = seconds_per_task(tin, tout, md["prefill"], md["decode"], ovh) * ovm(sc, "seconds_multiplier")
    s = seconds_per_task(tin, tout, md["prefill"] * scale, md["decode"] * scale, ovh) * ovm(sc, "seconds_multiplier")
    cap = vdiv(3600.0 * g["H"] * ovr(sc, "u_cap", g["u_cap"]), s)
    idle = md["p_idle"]
    e_fit = (md["c0"] + md["e_pre"] * tin + md["e_dec"] * tout) * ovm(sc, "energy_multiplier")
    e_j, floored = energy_floor(e_fit, idle * s_meas)   # energy stays the measured RTX 3080 Ti value (labelled)
    pue = capx["pue"]
    price = ovr(sc, "k_wall", g["k_wall"]) * pue * t_blended(g, sc)
    energy_cost = e_j / 3.6e6 * price
    if g["always_on"] is True:
        f_idle = idle / 1000.0 * g["H"] * price
        c_var = vmax(e_j - idle * s_meas, 0.0) / 3.6e6 * price
    elif g["always_on"] is False:
        f_idle, c_var = ZERO, energy_cost
    else:
        f_idle = c_var = na(g["always_on_key"])
    notes = []
    if floored:
        notes.append("energy_floor")
    if scale.ok and not isinstance(scale.v, np.ndarray) and abs(float(scale.v) - 1.0) > 1e-9:
        notes.append("speed_scaled_energy_measured")
    if it["modality"] == "image":
        notes.append("vl_extrap")
    if it["think"]:
        notes.append("think_tout")
    role = sc.pass_role if sc.pass_role in kd["pass"] else "base"
    return _base_core("C", it, tin=tin, tout=tout, tokens=tin + tout, tokenizer=it["model"], e_wh=e_j / 3600.0, s=s,
                      cap=cap, energy_cost=energy_cost, c_var=c_var, f_box=capx["charge"] + capx["maint"] + f_idle,
                      f_box_ex=capx["charge"] + capx["maint"],
                      f_site=capx["staff"], capx=capx, pass_=kd["pass"][role], pass_rule=kd["rules"].get(role, "NA"),
                      pass_basis=it["pass_basis"], pass_n=kd["n"], quality=kd["quality"], quality2=kd["quality2"],
                      xchk=kd["xchk"],
                      text_only=None, pue_used=pue, notes=notes)


def perf_pass(it: dict, sc: Scen):
    """A2 / B pass rate: server_performance.csv value, else the Model C item pass rate of the same model key."""
    cp = it.get("c_pass")
    if cp:
        role = sc.pass_role if sc.pass_role in cp else "base"
        return cp[role], role
    return it["pass"], "base"


def core_B(ctx: Ctx, g: dict, it: dict, sc: Scen) -> dict:
    capx = capital(ctx, g, it["profile"], sc)
    pue = capx["pue"]               # profile PUE (in-house room); null for colocation (power billing unknown)
    price = pue * t_blended(g, sc)  # wall-plug energy: no k_wall
    e_wh = it["perf"]["e_wh"]
    energy_cost = e_wh / 1000.0 * price
    s = it["perf"]["s"]
    cap = vdiv(3600.0 * g["H"] * ovr(sc, "u_cap", g["u_cap"]), s)
    idle = capx["idle_w"] if capx["idle_w"] is not None else na(f"{F_HW}:{it['profile']}.idle_power_w")
    if g["always_on"] is True:
        f_idle = idle / 1000.0 * g["H"] * price
        c_var = vmax(e_wh * 3600.0 - idle * s, 0.0) / 3.6e6 * price
    elif g["always_on"] is False:
        f_idle, c_var = ZERO, energy_cost
    else:
        f_idle = c_var = na(g["always_on_key"])
    pas, role = perf_pass(it, sc)
    return _base_core("B", it, tin=None, tout=None, tokens=None, tokenizer="", e_wh=e_wh, s=s, cap=cap,
                      energy_cost=energy_cost, c_var=c_var, f_box=capx["charge"] + capx["maint"] + f_idle + capx["colo"],
                      f_box_ex=capx["charge"] + capx["maint"] + capx["colo"],
                      f_site=capx["staff"], capx=capx, pass_=pas, pass_rule=role, pass_basis=it["pass_basis"],
                      pass_n=None, text_only=None, pue_used=pue, notes=[])


def core_A1(ctx: Ctx, g: dict, it: dict, sc: Scen) -> dict:
    tok, pr = it["tok"], it["price"]
    if tok is None:
        m = na(it["tok_miss"])
        tin = tout = m
        think_note = ""
    else:
        px = sc.a1_proxy
        tin = tok["t_in"].get(px) or na(f"results/api_token_counts.csv: proxy {px} absent")
        if g["a1_schema"] is True:
            tin = tin + tok["schema"].get(px, ZERO)
        tout = tok["t_out"].get((px, sc.a1_tout_stat)) or na(f"results/api_token_counts.csv: t_out {sc.a1_tout_stat} absent")
        think_note = tok["think_n"].get(px, "")
    notes = []
    if sc.a1_think == "on":            # scenario: thinking tokens generated and billed as output
        if it["reasoning"] is True:
            mult = ovr(sc, "t_think_multiplier", tok["think"].get(sc.a1_proxy) if tok else na(it["tok_miss"]))
            tout_b = tout * mult
            notes.append(f"think_billed({think_note})")
        elif it["reasoning"] is False:
            tout_b = tout
        else:
            tout_b = V(None, tout.miss | {it["reasoning_key"]}, tout.st)
    else:                              # base: answer tokens only (lower bound on thinking)
        tout_b = tout
        if it["reasoning"] is True:
            notes.append("thinking_excluded_lb")
    p_in, p_out = pr["p_in_usd_per_1m"], pr["p_out_usd_per_1m"]
    ps = g["a1_price_scen"].get(sc.a1_price) if sc.a1_price else None
    if ps and it["cfg"] in set(ps.get("models") or []):
        st = (norm_status(ps.get("status")),)
        k = f"{F_CI}:a1_price_scenarios.{sc.a1_price}"
        ctx.register(k, ps.get("status"), ps.get("source"))
        if ps.get("price_multiplier") is not None:
            p_in, p_out = p_in * V(ps["price_multiplier"], (k,), st), p_out * V(ps["price_multiplier"], (k,), st)
        else:
            p_in, p_out = V(ps.get("p_in_usd_per_1m"), (k,), st), V(ps.get("p_out_usd_per_1m"), (k,), st)
        notes.append(f"price_scenario:{sc.a1_price}")
    mult_api = ovm(sc, "api_price_multiplier") * ovm(sc, "api_price_fc")
    text_usd = (tin * p_in + tout_b * p_out) / 1e6 * mult_api
    if it["image"]:
        form = it["img_formula"]["alt"] if (sc.a1_img == "alt" and it["img_formula"]["alt"]) else it["img_formula"]["base"]
        t_img = a1_image_tokens(form, tok, it["cfg"])
        if not t_img.ok:
            notes.append("img_text_only")
        notes.append(f"img_formula:{form}")
    else:
        t_img = ZERO
    usd = text_usd + t_img * p_in / 1e6 * mult_api
    fxg = sc.fx * sc.gamma
    if sc.a1_band == "band_low" and it.get("pass_low") is not None:
        pas, pbasis = it["pass_low"], f"band_low (best local: {it.get('pass_low_model') or 'NA'})"
    else:
        pas, pbasis = it["pass"], it["pass_basis"] + (" (band_high)" if it.get("pass_low") is not None else "")
    # t_out column = proxy answer tokens; tokens_per_task = billed tokens (incl. thinking multiplier and images)
    return _base_core("A1", it, tin=tin, tout=tout, tokens=tin + tout_b + t_img, tokenizer=sc.a1_proxy, e_wh=None,
                      s=None, cap=V(math.inf), energy_cost=None, c_var=usd * fxg, f_box=ZERO, f_box_ex=ZERO, f_site=ZERO,
                      capx=None, pass_=pas, pass_basis=pbasis, pass_n=None, text_only=text_usd * fxg,
                      usd_per_task=usd, pue_used=None, img_tokens=t_img, notes=notes)


def a1_image_tokens(formula: str, tok: dict, cfg: str) -> V:
    """image_count x tokens(mean sent W, H) with the provider formula; NA where no formula is published."""
    if not formula or formula == "NA":
        k = f"inputs/api_prices.csv:{cfg}.image_formula (NA: no published image-token formula)"
        return na(k)
    w, h, n = tok.get("image_w_mean"), tok.get("image_h_mean"), tok.get("image_count")
    if not all(x is not None and x.ok for x in (w, h, n)):
        return na("results/api_token_counts.csv: image_w_mean / image_h_mean / image_count missing")
    t = image_tokens(formula, float(w.v), float(h.v))
    if t is None:
        return na(f"inputs/api_prices.csv:{cfg}.image_formula ('{formula}' unknown)")
    return n * V(t, (), ("WEB-OFFICIAL",))


def core_A2(ctx: Ctx, g: dict, it: dict, sc: Scen) -> dict:
    price = it["price"] * ovm(sc, "gpu_rental_multiplier") * ovm(sc, "gpu_rental_fc")
    util = V(1.0, (), ("ASSUMPTION",)) if it["price_basis"] in COMMIT_BASES else g["a2_util"]
    f_box = price * g["H"] * util * sc.fx * sc.gamma
    s = it["perf"]["s"]
    cap = vdiv(3600.0 * g["H"] * util * ovr(sc, "u_cap", g["u_cap"]), s)
    pas, role = perf_pass(it, sc)
    return _base_core("A2", it, tin=None, tout=None, tokens=None, tokenizer="", e_wh=None, s=s, cap=cap,
                      energy_cost=None, c_var=ZERO, f_box=f_box, f_box_ex=f_box, f_site=ZERO, capx=None, pass_=pas,
                      pass_rule=role,
                      pass_basis=it["pass_basis"], pass_n=None, text_only=None,
                      usd_per_server_month=price * g["H"] * util, pue_used=None, notes=[])


CORE = {"A1": core_A1, "A2": core_A2, "B": core_B, "C": core_C}


def finish(core: dict, q: V | None) -> dict:
    """Monthly totals at volume q (None = full load: one box at utilization_cap; A1 has no full-load volume)."""
    cap = core["cap"]
    if core["option"] == "A1":
        boxes, fixed, fixed_ex = na(NOT_CAP), ZERO, ZERO
        total = q * core["c_var"] if q is not None else na(f"{F_CI}:volume_grid_tasks_per_month (A1 total needs a volume)")
        cpt = core["c_var"]
    else:
        if q is None:
            qe, boxes = cap, ONE
        else:
            qe, boxes = q, vceil(vdiv(q, cap))
        fixed = boxes * core["f_box"] + core["f_site"]
        fixed_ex = boxes * core["f_box_ex"] + core["f_site"] if core.get("f_box_ex") is not None else None
        total = fixed + qe * core["c_var"]
        cpt = vdiv(total, qe)
    p = core["pass_"]
    cps = vdiv(cpt, p, code("pass0"))
    out = {"q": q if q is not None else (cap if core["option"] != "A1" else None), "boxes": boxes, "fixed": fixed,
           "fixed_ex": fixed_ex, "total": total, "cpt": cpt, "cps": cps, "per_1m_tasks": cpt * 1e6}
    out["per_1m_tokens"] = vdiv(cpt * 1e6, core["tokens"]) if core.get("tokens") is not None else None
    out["e_cps"] = vdiv(core["energy_cost"], p, code("pass0")) if core.get("energy_cost") is not None else None
    out["text_only"] = core.get("text_only")
    return out


class Engine:
    """Caches core evaluations per (item, cobase, effective variant)."""

    def __init__(self, ctx: Ctx, g: dict, cobases: list[dict], variants: list[dict]):
        self.ctx, self.g, self.cobases, self.variants = ctx, g, cobases, variants
        self.base = variants[0]
        self.cache, self.fcache, self.scache = {}, {}, {}
        self.task_family: dict = {}   # task id -> family label from task_registry.csv (appendix tasks say so)
        self.prof_fx = {pid: profile_uses_fx(p) for pid, p in (ctx.hw.get("profiles") or {}).items()}
        self.base_life = {}
        for pid, p in (ctx.hw.get("profiles") or {}).items():
            self.base_life[pid] = _num(gv(p, "life_years", "value"))

    def relevant(self, it: dict, var: dict) -> bool:
        if var["sid"] == "base":
            return True
        o = it["option"]
        rel = set(REL[o])
        if o in ("B", "C") and self.prof_fx.get(it.get("profile")):
            rel.add("fx")
        if not (var["dims"] & rel):        # a variant matters when it changes at least one input of this option
            return False
        if "life" in var["dims"] and self.base_life.get(it.get("profile")) == var.get("life_value"):
            return False
        if "pass_rule" in var["dims"] and var["set"].get("pass_role") not in it.get("pass_roles", set()):
            return False
        if var["set"].get("c_ovh") == "l2_residual_incl_wait" and not (it.get("md") or {}).get("contaminated"):
            return False
        if "a1_pass" in var["dims"] and it.get("pass_low") is None:
            return False
        if "a1_img" in var["dims"] and not (it.get("image") and (it.get("img_formula") or {}).get("alt")):
            return False
        if "a1_think" in var["dims"] and it.get("reasoning") is False:
            return False
        if var.get("only_cfg") is not None and it["cfg"] not in var["only_cfg"]:
            return False
        return True

    def scen(self, cb: dict, var: dict) -> Scen:
        k = (cb["cid"], var["sid"])
        if k not in self.scache:
            self.scache[k] = make_scen(self.g, cb, var)
        return self.scache[k]

    def resolve(self, it, cb, var):
        cbx = cb if COBASE_REL[it["option"]] else NULL_CB
        v = var if self.relevant(it, var) else self.base
        return cbx, v

    def core(self, it, cb, var):
        cbx, v = self.resolve(it, cb, var)
        k = (id(it), cbx["cid"], v["sid"])
        if k not in self.cache:
            self.cache[k] = CORE[it["option"]](self.ctx, self.g, it, self.scen(cbx, v))
        return self.cache[k]

    def full(self, it, cb, var):
        cbx, v = self.resolve(it, cb, var)
        k = (id(it), cbx["cid"], v["sid"])
        if k not in self.fcache:
            self.fcache[k] = finish(self.core(it, cb, var), None)
        return self.fcache[k]


# =========================================================================== provenance aggregation
class Tracer:
    def __init__(self):
        self.cols = defaultdict(lambda: defaultdict(set))   # key -> (file, option) -> columns
        self.rows = defaultdict(Counter)                    # key -> file -> rows

    def row(self, fname: str, option: str, vals: dict) -> tuple[frozenset, set]:
        """Register the NA columns of one output row; returns its missing-key set (written as codes) and statuses."""
        miss, st = set(), set()
        for name, v in vals.items():
            if not isinstance(v, V):
                continue
            st |= v.st
            if not v.ok:
                for k in v.miss:
                    self.cols[k][(fname, option)].add(name)
                miss |= v.miss
        for k in miss:
            self.rows[k][fname] += 1
        return frozenset(miss), st

    def codes(self) -> dict:
        """Short codes: structural reasons keep their name, input keys get M001, M002, ... (sorted by key)."""
        out, n = {}, 0
        for k in sorted(self.rows):
            if k.startswith("code:"):
                out[k] = k[5:]
        for k in sorted(k for k in self.rows if not k.startswith("code:")):
            n += 1
            out[k] = f"M{n}"
        return out


# =========================================================================== RQ1 table
APPLICABLE = {
    "A1": {"t_in", "t_out", "tokens_per_task", "image_tokens_per_task", "variable_cost_per_task_bdt", "fixed_monthly_bdt",
           "total_monthly_bdt", "cost_per_task_bdt", "cost_per_task_text_only_bdt", "pass_rate", "cost_per_success_bdt",
           "cost_per_1m_tasks_bdt", "cost_per_1m_tokens_bdt", "volume_q_per_month"},
    "A2": {"seconds_per_task", "capacity_per_month", "boxes", "variable_cost_per_task_bdt", "fixed_monthly_bdt",
           "fixed_monthly_ex_energy_bdt", "total_monthly_bdt", "cost_per_task_bdt", "pass_rate", "cost_per_success_bdt",
           "cost_per_1m_tasks_bdt", "volume_q_per_month"},
    "B": {"energy_wh_per_task", "seconds_per_task", "capacity_per_month", "boxes", "energy_cost_per_task_bdt",
          "variable_cost_per_task_bdt", "fixed_monthly_bdt", "fixed_monthly_ex_energy_bdt", "total_monthly_bdt",
          "cost_per_task_bdt", "pass_rate", "cost_per_success_bdt", "energy_cost_per_success_bdt",
          "cost_per_1m_tasks_bdt", "landed_capex_bdt", "volume_q_per_month"},
    "C": {"t_in", "t_out", "tokens_per_task", "energy_wh_per_task", "seconds_per_task", "capacity_per_month", "boxes",
          "energy_cost_per_task_bdt", "variable_cost_per_task_bdt", "fixed_monthly_bdt", "fixed_monthly_ex_energy_bdt",
          "total_monthly_bdt", "cost_per_task_bdt", "pass_rate", "cost_per_success_bdt", "energy_cost_per_success_bdt",
          "cost_per_1m_tasks_bdt", "cost_per_1m_tokens_bdt", "landed_capex_bdt", "volume_q_per_month",
          "mean_quality_score", "quality_score_2", "l3_e2e_crosscheck_s"},
}
NUM_COLS = ["volume_q_per_month", "t_in", "t_out", "image_tokens_per_task", "tokens_per_task", "energy_wh_per_task",
            "seconds_per_task", "l3_e2e_crosscheck_s", "capacity_per_month", "boxes", "energy_cost_per_task_bdt",
            "variable_cost_per_task_bdt", "fixed_monthly_bdt", "fixed_monthly_ex_energy_bdt", "total_monthly_bdt",
            "cost_per_task_bdt", "cost_per_task_text_only_bdt", "mean_quality_score", "quality_score_2", "pass_rate",
            "cost_per_success_bdt", "energy_cost_per_success_bdt", "cost_per_1m_tasks_bdt", "cost_per_1m_tokens_bdt",
            "landed_capex_bdt"]


def scen_cols(it: dict, sc: Scen, core: dict, eng: Engine) -> dict:
    o = it["option"]
    bc = o in ("B", "C")
    capx = core.get("capx")
    na_ = "n/a"
    return {
        "scenario_id": sc.sid,
        "tariff_category": sc.tariff_category if bc else na_,
        "alpha": fmt(sc.alpha) if bc else na_,
        "pue": fmt(core.get("pue_used")) if bc else na_,
        "k_wall": fmt(ovr(sc, "k_wall", eng.g["k_wall"])) if o == "C" else na_,
        "fx_bdt_per_usd": fmt(sc.fx) if o in ("A1", "A2") or (bc and eng.prof_fx.get(it.get("profile"))) else na_,
        "gamma": fmt(sc.gamma) if o in ("A1", "A2") else na_,
        "gamma_basis": sc.gamma_label if o in ("A1", "A2") else na_,
        "token_basis": (sc.c_tin if o == "C" else (f"{sc.a1_proxy}; t_out={sc.a1_tout_stat}; schema="
                                                  f"{str(eng.g['a1_schema']).lower()}; think={sc.a1_think}"
                                                  if o == "A1" else na_)),
        "seconds_basis": (f"rates+ovh:{sc.c_ovh}" if o == "C"
                          else (na_ if o == "A1" else "server_perf")),
        "pass_rule": str(core.get("pass_rule") or na_),
        "price_basis": it.get("price_basis", na_) if o == "A2" else na_,
        "life_years": fmt(capx["life"]) if capx else na_,
        "salvage_share": fmt(capx["salvage"]) if capx else na_,
        "maintenance_share": fmt(capx["maint_share"]) if capx else na_,
        "capital_charge_method": capx["method"] if capx else na_,
    }


def output_vals(core: dict, fin: dict) -> dict:
    capx = core.get("capx")
    return {"volume_q_per_month": fin["q"] if fin["q"] is not None else None,
            "t_in": core.get("tin"), "t_out": core.get("tout"), "tokens_per_task": core.get("tokens"),
            "energy_wh_per_task": core.get("e_wh"), "seconds_per_task": core.get("s"),
            "capacity_per_month": core.get("cap"), "boxes": fin["boxes"],
            "energy_cost_per_task_bdt": core.get("energy_cost"), "variable_cost_per_task_bdt": core.get("c_var"),
            "fixed_monthly_bdt": fin["fixed"], "fixed_monthly_ex_energy_bdt": fin.get("fixed_ex"),
            "image_tokens_per_task": core.get("img_tokens") if core.get("option") == "A1" and core.get("img_tokens") is not None
            and not (core["img_tokens"].ok and core["img_tokens"].v == 0) else None,
            "total_monthly_bdt": fin["total"], "cost_per_task_bdt": fin["cpt"],
            "cost_per_task_text_only_bdt": fin.get("text_only"), "pass_rate": core.get("pass_"),
            "cost_per_success_bdt": fin["cps"], "energy_cost_per_success_bdt": fin.get("e_cps"),
            "cost_per_1m_tasks_bdt": fin["per_1m_tasks"], "cost_per_1m_tokens_bdt": fin.get("per_1m_tokens"),
            "landed_capex_bdt": capx["landed"] if capx else None, "mean_quality_score": core.get("quality"),
            "quality_score_2": core.get("quality2"),
            "l3_e2e_crosscheck_s": core.get("xchk")}


def make_row(fname, tr: Tracer, it, sc, core, fin, eng, vol_label) -> dict:
    o = it["option"]
    vals = output_vals(core, fin)
    keys = set(APPLICABLE[o])
    if o == "A1" and vals["volume_q_per_month"] is None:  # per-task row: no volume
        keys.discard("volume_q_per_month")
    if vals.get("quality_score_2") is None:  # task has no second quality metric
        keys.discard("quality_score_2")
    if vals.get("image_tokens_per_task") is None:  # text task
        keys.discard("image_tokens_per_task")
    appl = {k: (v if isinstance(v, V) else na(code("not_computed"))) for k, v in vals.items() if k in keys}
    miss, st = tr.row(fname, o, appl)
    row = {"option": o, "config": it["cfg"], "provider": it.get("provider", ""), "model": it.get("model", ""),
           "think": "" if it.get("think") == "" else str(bool(it.get("think"))).lower(), "hardware": it.get("hardware", ""),
           "task": it["task"],
           "task_family": eng.task_family.get(it["task"], "" if it["task"] == WILD else it["task"]),
           "subgroup": it["subgroup"],
           "language": it["language"], "quality_metric": it.get("metric", ""),
           "quality_metric_2": it.get("metric2", ""), "modality": it.get("modality", "")}
    row.update(scen_cols(it, sc, core, eng))
    row["volume_basis"] = vol_label
    for k in NUM_COLS:
        row[k] = fmt(appl[k]) if k in appl else "n/a"
    row["pass_n"] = fmt(core.get("pass_n")) if core.get("pass_n") is not None else "n/a"
    row["pass_basis"] = core.get("pass_basis", "")
    row["tokenizer"] = core.get("tokenizer") or "n/a"
    row["evidence"] = weakest(st)
    row["status_detail"] = "+".join(s for s in STATUS_ORDER if s in st)
    flags = list(core.get("notes") or [])
    if o in ("A1", "A2") and "lower bound" in sc.gamma_label:
        flags.append("gamma_lb")
    if o == "A1" and str(core.get("pass_basis", "")).startswith("ASSUMPTION_BOUND"):
        flags.append("pass_bound")
    if o == "A2" and it.get("region_basis"):
        rb = str(it["region_basis"]).lower()
        flags.append("price_in" if "india" in rb else ("price_us" if rb.startswith("us") else "price_other"))
    row["flags"] = ";".join(flags)
    row["missing"] = miss
    return row


def four_option_rows(eng: Engine, items: list[dict], tr: Tracer) -> list[dict]:
    rows = []
    vols = eng.g["volumes"]
    for it in items:
        o = it["option"]
        cbs = eng.cobases if COBASE_REL[o] else [NULL_CB]
        prof = (eng.ctx.hw.get("profiles") or {}).get(it.get("profile")) if it.get("profile") else None
        if o == "B" and prof and _num(gv(prof, "pue", "value")) is not None:  # fixed facility PUE: one PUE column
            seen, cbs2 = set(), []
            for cb in cbs:
                if cb["cat"] not in seen:
                    seen.add(cb["cat"])
                    cbs2.append(cb)
            cbs = cbs2
        for cb in cbs:
            for var in eng.variants:
                if not eng.relevant(it, var):
                    continue
                core = eng.core(it, cb, var)
                sc = eng.scen(cb if COBASE_REL[o] else NULL_CB, var)
                fin = eng.full(it, cb, var)
                rows.append(make_row("four_option_costs.csv", tr, it, sc, core, fin, eng,
                                     "per_task" if o == "A1" else "full_load"))
                for q in vols:
                    rows.append(make_row("four_option_costs.csv", tr, it, sc, core, finish(core, q), eng, f"Q={fmt(q)}"))
    return rows


# =========================================================================== crossover, payback, NPV
def matches(it: dict, key: tuple) -> bool:
    t, s, l = key
    return (it["task"] in (t, WILD) and it["language"] in (l, WILD) and it["subgroup"] in (s, "all", WILD))


def target_keys(items: list[dict]) -> list[tuple]:
    """(task, subgroup, language) keys; an 'all' key is dropped when another option scores that task by subgroup
    (the 'all' item then matches every subgroup)."""
    keys = {(it["task"], it["subgroup"], it["language"]) for it in items if it["task"] != WILD}
    split = {(t, l) for t, s, l in keys if s != "all"}
    return sorted(k for k in keys if not (k[1] == "all" and (k[0], k[2]) in split))


def select_best(eng: Engine, cands: list[dict], cb, var):
    """Cheapest configuration of one option at full load: min cost per success, else min cost per task.
    When none is computable, the first candidate is returned (flagged) so its own NA inputs are reported."""
    if not cands:
        return None
    for basis in ("cps", "cpt"):
        okc = [(float(eng.full(it, cb, var)[basis].v), i, it) for i, it in enumerate(cands)
               if eng.full(it, cb, var)[basis].ok]
        if okc:
            okc.sort(key=lambda x: (x[0], x[1]))
            return okc[0][2], basis
    return cands[0], "none"


def payback_and_npv(eng: Engine, it_i, cb, var, it_j) -> tuple[V, V]:
    """Owned option i (B/C) vs alternative j at Q_ref = full-load capacity of one box of i."""
    ci, cj = eng.core(it_i, cb, var), eng.core(it_j, cb, var)
    fi = eng.full(it_i, cb, var)
    capx = ci["capx"]
    q_ref = ci["cap"]
    total_j = finish(cj, q_ref)["total"]
    cash_i = fi["total"] - capx["charge"]
    saving = total_j - cash_i
    if saving.ok and float(saving.v) <= 0:
        return na(code("no_saving"), saving.st), na(code("no_saving"), saving.st)
    pb = vdiv(capx["landed"], saving)
    g = eng.g
    life = capx["life"]
    if not life.ok:
        return pb, V(None, life.miss)
    comps = [(c["landed"], c["rate"]) for c in capx["comps"]] or [(capx["landed"], na("no components"))]
    sc = eng.scen(cb if COBASE_REL[it_i["option"]] else NULL_CB, var)
    npv = npv_with_tax_shield(comps, saving * 12.0, ovr(sc, "tax", g["tax"]), ovr(sc, "discount", g["discount"]),
                              int(round(float(life.v))), capx["salvage"])
    return pb, npv


def crossover_rows(eng: Engine, items: list[dict], tr: Tracer) -> list[dict]:
    """Compact pair table. Rows are generated only for (cobase, variant) combinations that change at least one
    candidate of the pair; cobases whose grid tariff is null are skipped (their NA is traced in four_option_costs)."""
    keys = target_keys(items)
    by_opt = {o: [it for it in items if it["option"] == o] for o in OPTIONS}
    live_cb = [cb for cb in eng.cobases if cb["tariff"].ok]
    for cb in eng.cobases:
        if not cb["tariff"].ok:
            eng.ctx.notes.append(f"crossover_volumes.csv: rows for tariff category '{cb['cat']}' not "
                                 f"generated because its grid tariff is null ({'; '.join(sorted(cb['tariff'].miss))}).")
    rows = []
    for key in keys:
        cands = {o: [it for it in by_opt[o] if matches(it, key)] for o in OPTIONS}
        for (oi, oj) in PAIRS:
            cbs = live_cb if (COBASE_REL[oi] or COBASE_REL[oj]) else [NULL_CB]
            pool = cands[oi] + cands[oj]
            owned = {oi, oj} & {"B", "C"}
            vlist = [v for v in eng.variants if v["sid"] == "base" or any(eng.relevant(it, v) for it in pool)
                     or (owned and v["dims"] == frozenset({"tax"}))]   # tax only moves the NPV
            for cb in cbs:
                for var in vlist:
                    rows.append(_xo_row(eng, tr, key, oi, oj, cands, cb, var))
    return rows


def _xo_side(eng, sel, cb, var, o):
    if sel is None:
        m = na(code("no_config"))
        return None, "none", {"F": m, "c": m, "cap": m, "p": m}
    it, basis = sel
    core = eng.core(it, cb, var)
    return it, basis, {"F": core["f_box"] + core["f_site"], "c": core["c_var"], "cap": core["cap"], "p": core["pass_"]}


def _xo_row(eng, tr, key, oi, oj, cands, cb, var):
    si, sj = select_best(eng, cands[oi], cb, var), select_best(eng, cands[oj], cb, var)
    it_i, seli, A = _xo_side(eng, si, cb, var, oi)
    it_j, selj, B = _xo_side(eng, sj, cb, var, oj)
    q = vdiv(A["F"] - B["F"], B["c"] - A["c"], code("parallel"))
    qs = vdiv(A["F"] - B["F"], vdiv(B["c"], B["p"], code("pass0")) - vdiv(A["c"], A["p"], code("pass0")),
              code("parallel"))
    valid, cheaper = None, "NA"
    if A["F"].ok and B["F"].ok:
        cheaper = oi if A["F"].v < B["F"].v else (oj if B["F"].v < A["F"].v else "equal")
    if q.ok:
        if q.v <= 0:
            valid = "false_dominated"
        else:
            caps = [x for x in (A["cap"], B["cap"]) if not (x.ok and math.isinf(x.v))]
            if all(c.ok for c in caps):
                valid = "true" if q.v <= min([c.v for c in caps], default=math.inf) else "false_exceeds_capacity"
    pb_i = npv_i = pb_j = npv_j = None
    if it_i is not None and it_j is not None:
        if oi in ("B", "C"):
            pb_i, npv_i = payback_and_npv(eng, it_i, cb, var, it_j)
        if oj in ("B", "C"):
            pb_j, npv_j = payback_and_npv(eng, it_j, cb, var, it_i)
    elif it_i is None or it_j is None:
        m = V(None, A["F"].miss | B["F"].miss | A["c"].miss | B["c"].miss)
        pb_i = npv_i = m if oi in ("B", "C") else None
        pb_j = npv_j = m if oj in ("B", "C") else None
    vals = {"F_i": A["F"], "c_i": A["c"], "cap_i": A["cap"], "pass_i": A["p"],
            "F_j": B["F"], "c_j": B["c"], "cap_j": B["cap"], "pass_j": B["p"],
            "q_star": q, "q_star_succ": qs, "payback_m_i": pb_i, "npv_i": npv_i, "payback_m_j": pb_j, "npv_j": npv_j}
    traced = {k: v for k, v in vals.items() if isinstance(v, V)}
    miss, st = tr.row("crossover_volumes.csv", f"{oi}-{oj}", traced)
    row = {"task": key[0], "task_family": eng.task_family.get(key[0], key[0]), "subgroup": key[1], "language": key[2],
           "tariff": cb["cat"] or "n/a", "scenario_id": var["sid"], "pair": f"{oi}-{oj}",
           "config_i": it_i["cfg"] if it_i else "NA", "sel_i": seli, "config_j": it_j["cfg"] if it_j else "NA",
           "sel_j": selj}
    for k, v in vals.items():
        row[k] = "n/a" if v is None else fmt(v)
    row.update({"q_star_valid": valid or "NA", "cheaper_below_q_star": cheaper, "evidence": weakest(st),
                "missing": miss})
    return row


# =========================================================================== RQ3 / RQ2 archetypes
def archetype_rows(eng: Engine, items: list[dict], tr: Tracer) -> list[dict]:
    ctx, g = eng.ctx, eng.g
    arch = ctx.arch.get("archetypes") or {}
    if not arch:
        ctx.skipped.append(("archetype_feasibility.csv", "inputs/org_archetypes.yaml has no archetypes"))
        return []
    keys = target_keys(items)
    subs_by_task = defaultdict(set)
    for t, s, _ in keys:
        subs_by_task[t].add(s)
    by_opt = {o: [it for it in items if it["option"] == o] for o in OPTIONS}
    fiscal = as_bool(gv(ctx.ret, "government_fiscal_block", "enabled")) is True
    fr = g["friction"]
    rows = []
    for aid, a in arch.items():
        tcat = gv(a, "tariff_category", "value")
        ctx.register(f"{F_ARCH}:{aid}.tariff_category", gv(a, "tariff_category", "status"))
        tariff = g["tariffs"].get(tcat) or na(f"{F_ARCH}:{aid}.tariff_category (unknown category '{tcat}')")
        alpha = ctx.inp(F_ARCH, f"{aid}.alpha_backup_share", a.get("alpha_backup_share"))
        resid, _ = ctx.inp_bool(F_ARCH, f"{aid}.data_must_stay_in_BD", a.get("data_must_stay_in_BD"))
        itstaff, itkey = ctx.inp_bool(F_ARCH, f"{aid}.in_house_it_staff", a.get("in_house_it_staff"))
        vatreg, vatkey = ctx.inp_bool(F_ARCH, f"{aid}.vat_registered", a.get("vat_registered"))
        outsourced = ctx.inp(F_ARCH, f"{aid}.outsourced_it_support_bdt_per_month", a.get("outsourced_it_support_bdt_per_month"))
        occ = gv(a, "occupation", "value")
        gamma_modes = [("components", gamma_components(g, vatreg, vatkey), f"components (vat_registered={vatreg})"),
                       ("base", g["gamma_base"], "base scenario")]
        for key in keys:
            task, sub, lang = key
            vol = ctx.inp(F_ARCH, f"{aid}.monthly_volume_by_task.{task}", gv(a, "monthly_volume_by_task", task))
            lsh = ctx.inp(F_ARCH, f"{aid}.language_share.{lang}", gv(a, "language_share", lang))
            ssh = ctx.inp(F_ARCH, f"{aid}.subgroup_share.{task}.{sub}", gv(a, "subgroup_share", task, sub)) \
                if len(subs_by_task[task]) > 1 else ONE
            q = vol * lsh * ssh
            thr = ctx.inp(F_ARCH, f"{aid}.accuracy_threshold_by_task.{task}", gv(a, "accuracy_threshold_by_task", task))
            value = value_per_success(ctx, g, task, occ)
            for cb in ({"cid": f"arch:{aid}", "cat": tcat, "tariff": tariff},):
                for gmode, gval, glabel in gamma_modes:
                    var = {"sid": f"archetype:{aid}|gamma={gmode}", "dims": frozenset(),
                           "set": {"alpha": alpha, "gamma": gval, "gamma_label": glabel}, "ov": {}}
                    block = []
                    for o in OPTIONS:
                        block.append(_arch_option(eng, tr, aid, a, key, o, [it for it in by_opt[o] if matches(it, key)],
                                                  cb, var, q, thr, value, resid, itstaff, itkey, outsourced, fiscal, fr,
                                                  vatreg, vatkey, gmode))
                    feas = sorted([r for r in block if r["feasible"] == "true" and r["_cps"] is not None],
                                  key=lambda r: r["_cps"])
                    for r in block:
                        r["rank_cheapest_feasible"] = str(feas.index(r) + 1) if r in feas else "NA"
                        r["recommended"] = "true" if feas and r is feas[0] else ("false" if feas else "NA")
                        r.pop("_cps")
                    rows.extend(block)
    return rows


def _arch_option(eng, tr, aid, a, key, o, cands, cb, var, q, thr, value, resid, itstaff, itkey, outsourced, fiscal,
                 fr, vatreg, vatkey, gmode):
    best = None
    evals = []
    cbx = cb if COBASE_REL[o] else NULL_CB
    sc = make_scen(eng.g, cbx, var)
    for it in cands:
        ck = ("arch", id(it), cbx["cid"], var["sid"])
        core = eng.cache.get(ck)
        if core is None:
            core = CORE[o](eng.ctx, eng.g, it, sc)
            eng.cache[ck] = core
        fin = finish(core, q)
        total = fin["total"]
        if o in ("B", "C"):
            if itstaff is False:
                total = total + outsourced
            elif itstaff is None:
                total = V(None, total.miss | {itkey}, total.st)
        cpt = vdiv(total, q) if o != "A1" else fin["cpt"]
        cps = vdiv(cpt, core["pass_"], code("pass0"))
        qual = vge(core["pass_"], thr)
        res = residency_feasible(o, resid)
        feas = tv_and(qual, res)
        evals.append((it, core, fin, total, cpt, cps, qual, res, feas))
    order = [e for e in evals if e[8] is True and e[5].ok] or [e for e in evals if e[8] is None and e[5].ok]
    if order:
        best = min(order, key=lambda e: float(e[5].v))
    elif evals:
        best = evals[0]
    if best is None:
        m = na(code("no_config"))
        it = None
        core = {"pass_": m, "c_var": m}
        fin = {"boxes": m}
        total = cpt = cps = m
        qual = res = feas = None
    else:
        it, core, fin, total, cpt, cps, qual, res, feas = best
    p = core["pass_"]
    hurdle = vdiv(total, q * p, code("succ0"))
    vals = {"volume_q_per_month": q, "accuracy_threshold": thr, "pass_rate": p, "boxes": fin["boxes"] if o != "A1" else None,
            "total_monthly_bdt": total, "cost_per_task_bdt": cpt, "cost_per_success_bdt": cps,
            "hurdle_value_per_success_bdt": hurdle, "value_per_success_bdt": value,
            "net_monthly_return_bdt": q * p * value - total}
    if fiscal:
        vals.update(_fiscal(o, core, fin, total, sc, fr, vatreg, vatkey))
    traced = {k: v for k, v in vals.items() if isinstance(v, V)}
    miss, st = tr.row("archetype_feasibility.csv", o, traced)
    covers = vge(value, hurdle)
    row = {"archetype": aid, "label": a.get("label", aid), "task": key[0],
           "task_family": eng.task_family.get(key[0], key[0]), "subgroup": key[1], "language": key[2],
           "tariff_category": cb["cat"] if o in ("B", "C") else "n/a", "alpha": fmt(var["set"]["alpha"]) if o in ("B", "C") else "n/a",
           "pue": fmt(core.get("pue_used")) if (o in ("B", "C") and best) else "n/a",
           "gamma_scenario": gmode if o in ("A1", "A2") else "n/a",
           "gamma": fmt(var["set"]["gamma"]) if o in ("A1", "A2") else "n/a", "option": o,
           "config": it["cfg"] if it else "NA", "n_configs": str(len(cands))}
    for k, v in vals.items():
        row[k] = "n/a" if v is None else fmt(v)
    row.update({"quality_feasible": fmt(qual) if qual is not None else "NA",
                "residency_feasible": fmt(res) if res is not None else "NA",
                "feasible": fmt(feas) if feas is not None else "NA",
                "returns_cover_cost": fmt(covers) if covers is not None else "NA",
                "pass_basis": core.get("pass_basis", "NA") if best else "NA",
                "evidence": weakest(st), "missing": miss,
                "_cps": float(cps.v) if cps.ok else None})
    return row


def _fiscal(o, core, fin, total, sc: Scen, fr, vatreg, vatkey) -> dict:
    """Optional government block: import duty revenue (B/C), tax on offshore payments and forex outflow (A1/A2)."""
    out = {}
    if o in ("B", "C"):
        capx = core.get("capx")
        comps = capx["comps"] if capx else []
        if comps:
            months = capx["life"] * 12.0
            out["duty_revenue_bdt_per_month"] = vdiv(fin["boxes"] * vsum([c["cif"] * c["tti"] for c in comps]), months)
            out["forex_outflow_usd_per_month"] = vdiv(fin["boxes"] * vsum([c["cif_usd"] for c in comps]), months)
        else:
            m = na(f"{F_HW}: no included components")
            out["duty_revenue_bdt_per_month"] = out["forex_outflow_usd_per_month"] = m
        out["offshore_tax_revenue_bdt_per_month"] = ZERO
    else:
        usd_spend = vdiv(total, sc.fx * sc.gamma)  # BDT paid -> USD invoiced
        reclaim, rkey = fr["vat_reclaimable_if_registered"]
        if vatreg is True and reclaim is True:
            vat_part = ZERO
        elif vatreg is True and reclaim is None:
            vat_part = na(rkey)
        elif vatreg is None:
            vat_part = na(vatkey)
        else:
            vat_part = fr["reverse_charge_vat_rate"]
        out["offshore_tax_revenue_bdt_per_month"] = usd_spend * sc.fx * (vat_part + fr["withholding_rate_nonresident"])
        out["forex_outflow_usd_per_month"] = usd_spend
        out["duty_revenue_bdt_per_month"] = ZERO
    return out


# =========================================================================== RQ1 forecast
FC_KEYS = ("fx_bdt_per_usd", "grid_tariff", "diesel", "api_price_per_token", "gpu_rental_price",
           "hardware_price_performance", "import_duty")


def forecast_rows(eng: Engine, items: list[dict], tr: Tracer) -> list[dict] | None:
    ctx, g = eng.ctx, eng.g
    fc = ctx.fc or {}
    scen = fc.get("scenarios") or {}
    filled = [s for s, rates in scen.items() if any(_num(gv(rates, k, "value")) is not None for k in FC_KEYS)]
    if not filled:
        ctx.skipped.append(("forecast_costs.csv (RQ1 2026-2031)", "every annual change rate in inputs/forecast_paths.yaml is null"))
        return None
    y0 = int(_num(gv(fc, "base_year", "value")) or 2026)
    y1 = int(_num(gv(fc, "end_year", "value")) or 2031)
    hold = str(gv(fc, "null_rate_policy", "value") or "na") == "hold_constant"
    # options whose cost moves with each driver (rows are written only for options that some filled driver moves)
    moves = {"fx_bdt_per_usd": {"A1", "A2"}, "grid_tariff": {"B", "C"}, "diesel": {"B", "C"}, "api_price_per_token": {"A1"},
             "gpu_rental_price": {"A2"}, "hardware_price_performance": {"B", "C"}, "import_duty": {"B", "C"}}
    filled_keys = {k for s in filled for k in FC_KEYS if _num(gv(scen, s, k, "value")) is not None}
    opts = set().union(*(moves[k] for k in filled_keys))
    ctx.notes.append(f"forecast_costs.csv: drivers with rates: {', '.join(sorted(filled_keys))}; null drivers "
                     f"{'held at base-year values (null_rate_policy hold_constant, ASSUMPTION)' if hold else 'NA'}; "
                     f"rows written for options {', '.join(sorted(opts))} at the base scenario, full load / per task.")
    rows = []
    for sname in filled:
        rates = {k: ctx.inp(F_FC, f"scenarios.{sname}.{k}", gv(scen, sname, k)) for k in FC_KEYS}
        held = sorted(k for k, r in rates.items() if not r.ok) if hold else []
        for y in range(y0, y1 + 1):
            m = {k: (ONE if (y == y0 or (hold and not r.ok)) else (1 + r) ** float(y - y0)) for k, r in rates.items()}
            ov = {"tariff_multiplier": m["grid_tariff"], "diesel_multiplier": m["diesel"], "api_price_fc": m["api_price_per_token"],
                  "gpu_rental_fc": m["gpu_rental_price"], "hw_price_multiplier": m["hardware_price_performance"],
                  "tti_multiplier": m["import_duty"]}
            var = {"sid": f"forecast:{sname}:{y}", "dims": frozenset(), "set": {"fx": g["fx_base"] * m["fx_bdt_per_usd"]}, "ov": ov}
            for it in items:
                o = it["option"]
                if o not in opts and not (o in ("B", "C") and "fx_bdt_per_usd" in filled_keys and eng.prof_fx.get(it.get("profile"))):
                    continue
                for cb in (eng.cobases if COBASE_REL[o] else [NULL_CB]):
                    sc = make_scen(g, cb, var)
                    core = CORE[o](ctx, g, it, sc)
                    r = make_row("forecast_costs.csv", tr, it, sc, core, finish(core, None), eng,
                                 "per_task" if o == "A1" else "full_load")
                    rows.append({"forecast_scenario": sname, "year": str(y), "fx_path_bdt_per_usd": fmt(sc.fx),
                                 "held_constant": ";".join(held), **r})
    return rows


# =========================================================================== Monte Carlo + Sobol
MC_MAP = {"fx_bdt_per_usd": ("set", "fx"), "api_friction_gamma": ("set", "gamma"), "alpha_backup_share": ("set", "alpha"),
          "pue_edge": ("set", "pue"), "life_years": ("set", "life"), "salvage_share": ("set", "salvage"),
          "maintenance_share_per_year": ("set", "maint"), "grid_tariff_multiplier": ("ov", "tariff_multiplier"),
          "k_wall": ("ov", "k_wall"), "utilization_cap": ("ov", "u_cap"), "diesel_bdt_per_litre": ("ov", "diesel"),
          "generator_sfc_l_per_kwh": ("ov", "gen_sfc"), "generator_om_bdt_per_kwh": ("ov", "gen_om"),
          "capex_multiplier": ("ov", "capex_multiplier"), "staff_bdt_per_month": ("ov", "staff"),
          "api_price_multiplier": ("ov", "api_price_multiplier"), "gpu_rental_price_multiplier": ("ov", "gpu_rental_multiplier"),
          "t_think_multiplier": ("ov", "t_think_multiplier"), "c_energy_multiplier": ("ov", "energy_multiplier"),
          "c_seconds_multiplier": ("ov", "seconds_multiplier")}


# --------------------------------------------------------------------------- RQ3 targets (Monte Carlo and feasibility maps)
RQ3_A1 = ("A1_cheapest", "A1_bls")
RQ3_C = ("C_base", "C_low")
RQ3_OPTS = RQ3_A1 + RQ3_C
RQ3_LABEL = {"A1_cheapest": "A1-cheapest", "A1_bls": "A1-big-lab-small", "C_base": "C base box",
             "C_low": "C low-cost box"}
BANDS = ("band_low", "band_high")
RQ3_KEYS = ("a1_big_lab_small_models", "c_profile_low_cost", "a1_pass_band", "mc_volumes", "mc_sobol_volume",
            "a2_reference_gpus", "a2_regional_basis_prefix", "b_reference_profiles", "c_model_rule",
            "c_quality_flag_threshold", "think_basis")
C_RULES = ("best_pass", "cheapest_per_success")
THINK_BASES = ("think_false_only", "with_thinking_runs")


def rq3_settings(ctx: Ctx) -> dict:
    """cost_inputs_4opt.yaml `rq3` block: name -> (value, status, input key). Read only by --mc and feasibility_maps.py,
    never by the base run."""
    r = ctx.ci.get("rq3") or {}

    def val(*path):
        ent = gv(r, *path)
        k = f"{F_CI}:rq3." + ".".join(path)
        isd = isinstance(ent, dict)
        ctx.register(k, ent.get("status") if isd else "OPEN", ent.get("source") if isd else None)
        st = norm_status(ent.get("status")) if isd and ent.get("status") else "OPEN"
        return (ent.get("value") if isd else None), st, k

    out = {name: val(name) for name in RQ3_KEYS}
    out["grid"] = {k: val("feasibility_grid", k) for k in (gv(r, "feasibility_grid") or {})}
    main = out["c_model_rule"][0] or C_RULES[0]
    alts = [a for a in (gv(r, "c_model_rule", "alternatives") or []) if a in C_RULES and a != main]
    out["c_rules"] = [main] + alts            # main case first, then the sensitivity rule(s)
    tmain = out["think_basis"][0] or THINK_BASES[0]
    talts = [a for a in (gv(r, "think_basis", "alternatives") or []) if a in THINK_BASES and a != tmain]
    out["think_bases"] = [tmain] + talts
    # variants (c_model_rule, think_basis): main first, then one sensitivity per alternative (one dimension at a time)
    out["variants"] = [(main, tmain)] + [(a, tmain) for a in alts] + [(main, t) for t in talts]
    return out


def rq3_rules_and_targets(eng: Engine, items: list[dict], rs: dict):
    """{(c_model_rule, think_basis): (cobase, keys, targets)} for every variant (main first) and {key: c_quality_flag}
    (main variant's best local pass rate)."""
    out = {v: headline_targets(eng, items, rs, v[0], v[1]) for v in rs["variants"]}
    first = out[rs["variants"][0]]
    thr = rs["c_quality_flag_threshold"][0]
    flags = {k: quality_flag(first[2][k].get("best_local_pass"), thr) for k in first[1]}
    return out, flags


def _a1_band_low_from(it: dict, best: dict) -> dict:
    """Copy of an A1 item whose band_low pass comes from `best` ((task, language) -> (V, model)); items without a band
    (published A1 score) are returned unchanged. Only the RQ3 path uses the copies (never the engine cache)."""
    if it.get("pass_low") is None:
        return it
    b = best.get((it["task"], it["language"]))
    if b is None:
        k = f"{F_CI}:model_a1.pass_band (no think=false local pass rate for {it['task']}/{it['language']})"
        return {**it, "pass_low": na(k), "pass_low_model": ""}
    return {**it, "pass_low": b[0], "pass_low_model": b[1]}


def _prices_modality(it: dict) -> bool:
    """A1 model has a price for the task's modality: input and output token prices, plus an image-token formula for
    image tasks."""
    pr = it["price"]
    if not (pr["p_in_usd_per_1m"].ok and pr["p_out_usd_per_1m"].ok):
        return False
    return not (it.get("modality") == "image" and (it.get("img_formula") or {}).get("base", "NA") == "NA")


def pick_best_pass(evals, tol=1e-12):
    """evals = [(item, core, fin)]: the highest pass rate; ties (within tol) go to the lower cost per success, then cost
    per task. Falls back to _cheapest when no pass rate is known. Returns ((item, core, fin) | None, basis)."""
    ok = [e for e in evals if e[1]["pass_"].ok]
    if not ok:
        sel, basis = _cheapest(evals)
        return sel, f"no_pass_rate;{basis}"
    best = max(float(e[1]["pass_"].v) for e in ok)
    sel, basis = _cheapest([e for e in ok if float(e[1]["pass_"].v) >= best - tol])
    return sel, f"best_pass;{basis}"


def headline_targets(eng: Engine, items: list[dict], rs: dict, c_rule: str | None = None,
                     think_basis: str | None = None):
    """The four RQ3 options per headline key (non-appendix task x subgroup x language of headline.c_profile, as in
    headline_rows), chosen once at the base scenario:
      A1_cheapest  cheapest A1 model (min cost per success, else per task), per pass band
      A1_bls       the same among rq3.a1_big_lab_small_models that price the task's modality
      C_base       headline.c_profile; C_low rq3.c_profile_low_cost. Model per c_rule (rq3.c_model_rule):
                   best_pass = highest pass rate on that box, ties -> lower cost per success at full load (main: C's pass
                   then equals the A1 band_low pass, the best local pass rate); cheapest_per_success = min cost per
                   success at full load (the headline crossover's C configuration; sensitivity)
    think_basis (rq3.think_basis): think_false_only (main; A1 is billed without thinking tokens) restricts both the C
    candidates and the A1 band_low pass (best local pass rate) to think=false runs; with_thinking_runs allows think=true
    runs in both (the engine's own band_low, used by the base outputs, always allows them).
    Returns (headline cobase or None, keys, {key: {"cb", "A1_cheapest": {band: item}, "A1_bls": {band: item},
    "C_base": item, "C_low": item, "best_local_pass": V, "basis": {...}}})."""
    c_rule = c_rule or rs["c_model_rule"][0] or C_RULES[0]
    think_basis = think_basis or rs["think_basis"][0] or THINK_BASES[0]
    if c_rule not in C_RULES:
        raise ValueError(f"unknown rq3.c_model_rule {c_rule!r} (allowed: {', '.join(C_RULES)})")
    if think_basis not in THINK_BASES:
        raise ValueError(f"unknown rq3.think_basis {think_basis!r} (allowed: {', '.join(THINK_BASES)})")
    g = eng.g
    hl = g["headline"]
    cb = next((c for c in eng.cobases if c["cat"] == hl["tariff_category"]), None)
    if cb is None or not hl["c_profile"]:
        return None, [], {}
    var_by_band = {"band_low": next((v for v in eng.variants if v["sid"] == "a1_pass=band_low"), None),
                   "band_high": eng.base}
    bls = set(rs["a1_big_lab_small_models"][0] or [])
    low_pid = rs["c_profile_low_cost"][0]
    a1_items = [it for it in items if it["option"] == "A1" and it["task"] != WILD]
    c_every = [it for it in items if it["option"] == "C"]
    c_all = [it for it in c_every if think_basis == "with_thinking_runs" or not it["think"]]
    if think_basis == "think_false_only":
        best_false = best_local_pass(c_all)
        a1_items = [_a1_band_low_from(it, best_false) for it in a1_items]
    # same keys under every think basis (a key with thinking runs only gets no C configuration)
    keys = sorted({(it["task"], it["subgroup"], it["language"]) for it in c_every if it["profile"] == hl["c_profile"]
                   and not str(eng.task_family.get(it["task"], "")).startswith(hl["exclude_prefix"])})

    def a1_eval(it, var):    # direct evaluation: A1 copies must not enter the id-keyed engine cache
        core = CORE["A1"](eng.ctx, g, it, eng.scen(NULL_CB, var))
        return it, core, finish(core, None)

    out = {}
    for key in keys:
        a1c = [it for it in a1_items if matches(it, key)]
        d = {"cb": cb, "A1_cheapest": {}, "A1_bls": {}, "basis": {}}
        for band, var in var_by_band.items():
            if var is None:
                continue
            for ref, cands in (("A1_cheapest", a1c), ("A1_bls", [it for it in a1c if it["cfg"] in bls
                                                                  and _prices_modality(it)])):
                sel, basis = _cheapest([a1_eval(it, var) for it in cands])
                d[ref][band] = sel[0] if sel else None
                d["basis"][(ref, band)] = basis
        for copt, pid in (("C_base", hl["c_profile"]), ("C_low", low_pid)):
            cc = [it for it in c_all if it["profile"] == pid and (it["task"], it["subgroup"], it["language"]) == key]
            ev = [(it, eng.core(it, cb, eng.base), eng.full(it, cb, eng.base)) for it in cc]
            sel, basis = pick_best_pass(ev) if c_rule == "best_pass" else _cheapest(ev)
            d[copt] = sel[0] if sel else None
            d["basis"][copt] = basis
            if copt == "C_base":   # best local pass rate of the key (pass rates do not depend on the box)
                ps = [e[1]["pass_"] for e in ev if e[1]["pass_"].ok]
                d["best_local_pass"] = max(ps, key=lambda p: float(p.v)) if ps else \
                    (ev[0][1]["pass_"] if ev else na(code("no_config")))
        out[key] = d
    return cb, keys, out


def rq3_option_cps(eng: Engine, tg: dict, set_: dict, ov: dict, volumes, band: str, vol_status=("SCENARIO",)) -> dict:
    """Cost per success (V; numpy arrays when set_ / ov hold arrays) of the four RQ3 options for one key:
    (A1 ref, band) -> A1 cost per success (A1 pass = `band`); (C option, "full") at full load; (C option, Q) at volume Q
    (boxes = ceil(Q / capacity)); (C option, "core") -> the C core (None when no configuration)."""
    ctx, g = eng.ctx, eng.g
    out = {}
    var = {"sid": "rq3", "dims": frozenset(), "set": {**set_, "a1_band": band}, "ov": ov}
    sc_a = make_scen(g, NULL_CB, var)
    for ref in RQ3_A1:
        it = tg[ref].get(band)
        if it is None:
            out[(ref, band)], out[(ref, band, "core")] = na(code("no_config")), None
            continue
        core = CORE["A1"](ctx, g, it, sc_a)
        out[(ref, band)], out[(ref, band, "core")] = finish(core, None)["cps"], core
    sc_c = make_scen(g, tg["cb"], {"sid": "rq3", "dims": frozenset(), "set": dict(set_), "ov": ov})
    for copt in RQ3_C:
        it = tg.get(copt)
        if it is None:
            m = na(code("no_config"))
            out[(copt, "core")], out[(copt, "full")] = None, m
            for q in volumes:
                out[(copt, q)] = m
            continue
        core = CORE["C"](ctx, g, it, sc_c)
        out[(copt, "core")], out[(copt, "full")] = core, finish(core, None)["cps"]
        for q in volumes:
            out[(copt, q)] = finish(core, V(q, (), vol_status))["cps"]
    return out


# =========================================================================== Monte Carlo + Sobol
MC_MAP = {"fx_bdt_per_usd": ("set", "fx"), "api_friction_gamma": ("set", "gamma"), "alpha_backup_share": ("set", "alpha"),
          "pue_edge": ("set", "pue"), "life_years": ("set", "life"), "salvage_share": ("set", "salvage"),
          "maintenance_share_per_year": ("set", "maint"), "grid_tariff_multiplier": ("ov", "tariff_multiplier"),
          "k_wall": ("ov", "k_wall"), "utilization_cap": ("ov", "u_cap"), "diesel_bdt_per_litre": ("ov", "diesel"),
          "generator_sfc_l_per_kwh": ("ov", "gen_sfc"), "generator_om_bdt_per_kwh": ("ov", "gen_om"),
          "capex_multiplier": ("ov", "capex_multiplier"), "staff_bdt_per_month": ("ov", "staff"),
          "staff_multiplier": ("ov", "staff_multiplier"),
          "api_price_multiplier": ("ov", "api_price_multiplier"), "gpu_rental_price_multiplier": ("ov", "gpu_rental_multiplier"),
          "t_think_multiplier": ("ov", "t_think_multiplier"), "c_energy_multiplier": ("ov", "energy_multiplier"),
          "c_seconds_multiplier": ("ov", "seconds_multiplier")}
SOBOL_TARGETS = (("A1_cheapest_cps", "A1-cheapest cost per success"),
                 ("C_base_cps_Q", "C base box cost per success at Q = rq3.mc_sobol_volume"),
                 ("C_base_cps_full", "C base box cost per success at full load"),
                 ("log_C_base_over_A1_bls_full", "log(C base box / A1-big-lab-small cost per success), full load"))


def mc_sample(specs: dict, names: list[str], n: int, seed: int):
    """Saltelli design (rows A, B, AB_1..AB_d; N x (d + 2)) transformed to the parameter distributions.
    Returns (x, set_, ov): x the (rows x d) inputs, set_ / ov the Scen fields and overrides as V arrays."""
    rng = np.random.default_rng(seed)
    a, b, abs_ = saltelli_matrices(n, len(names), rng)
    u = np.vstack([a, b] + abs_)
    x = np.column_stack([sample_from_u(specs[nm], u[:, i]) for i, nm in enumerate(names)])
    set_, ov = {}, {}
    for i, nm in enumerate(names):
        kind, fld = MC_MAP[nm]
        (set_ if kind == "set" else ov)[fld] = V(x[:, i], (), (norm_status(specs[nm].get("status")),))
    return x, set_, ov


def _arr(v: V, m: int) -> np.ndarray:
    return np.broadcast_to(np.asarray(v.v, float), (m,)).copy() if v.ok else np.full(m, np.nan)


def _stats(y: np.ndarray) -> dict:
    f = y[np.isfinite(y)]
    return {"n_valid": str(len(f)), "mean": fmt(np.mean(f)) if len(f) else "NA",
            "sd": fmt(np.std(f, ddof=1)) if len(f) > 1 else "NA",
            "p05": fmt(np.percentile(f, 5)) if len(f) else "NA", "p50": fmt(np.percentile(f, 50)) if len(f) else "NA",
            "p95": fmt(np.percentile(f, 95)) if len(f) else "NA"}


def _sobol_targets(o: dict, band: str, q_sobol) -> dict:
    """The four Sobol targets (V) of one key from rq3_option_cps output."""
    ratio = o[("C_base", "full")] / o[("A1_bls", band)]
    with np.errstate(all="ignore"):
        lr = V(np.log(ratio.v), ("code:non_finite",), ratio.st) if ratio.ok else ratio
    cq = o.get(("C_base", q_sobol)) if q_sobol is not None else None
    return {"A1_cheapest_cps": o[("A1_cheapest", band)],
            "C_base_cps_Q": cq if cq is not None else na(f"{F_CI}:rq3.mc_sobol_volume"),
            "C_base_cps_full": o[("C_base", "full")], "log_C_base_over_A1_bls_full": lr}


def _mc_pass(eng, tgs, keys, specs, names, n, seed, vols, q_sobol, band_main, nboot, vst, full=True, rule="",
             flags=None, think_basis=""):
    """One Saltelli sample of size n over every key: Sobol indices (always) and, when full, the per-key summaries,
    P(C <= A1) by volume and the crossover distribution. No per-draw output is kept. Rows carry the C model rule, the
    think basis and the key's c_quality_flag."""
    d = len(names)
    x, set_, ov = mc_sample(specs, names, n, seed)
    m = n * (d + 2)
    evals = sorted(set(vols) | ({q_sobol} if q_sobol is not None else set()))
    res = {"summary": [], "prob": [], "xo": [], "sobol": [], "st": {}, "tree": {}}
    for key in keys:
        tg = tgs[key]
        kid = {"task": key[0], "subgroup": key[1], "language": key[2], "c_model_rule": rule, "think_basis": think_basis,
               "c_quality_flag": (flags or {}).get(key, "NA")}
        o = rq3_option_cps(eng, tg, set_, ov, evals, BANDS[0], vst)          # A1 (first band) + C
        for band in BANDS[1:]:                                                 # A1 for the other band(s)
            o.update({k: v for k, v in rq3_option_cps(eng, tg, set_, ov, (), band, vst).items() if k[0] in RQ3_A1})
        cfg = {r: {b: (tg[r].get(b) or {}).get("cfg", "NA") for b in BANDS} for r in RQ3_A1}
        cfg.update({c: (tg.get(c) or {}).get("cfg", "NA") for c in RQ3_C})
        ab = slice(0, 2 * n)       # independent draws: rows A and B
        for tname, tv in _sobol_targets(o, band_main, q_sobol).items():
            ident = {**kid, "target": tname,
                     "pass_band": band_main if tname in ("A1_cheapest_cps", "log_C_base_over_A1_bls_full") else "n/a",
                     "volume_q_per_month": {"A1_cheapest_cps": "per_task", "C_base_cps_Q": fmt(q_sobol)}.get(tname, "full_load"),
                     "evidence": weakest(tv.st)}
            if not tv.ok:
                res["sobol"].append({**ident, "parameter": "all", "n_valid": "0", "missing": tv.miss})
                continue
            y = _arr(tv, m)
            si = sobol_indices(y[:n], y[n:2 * n], [y[(2 + i) * n:(3 + i) * n] for i in range(d)], n_boot=nboot,
                               rng=np.random.default_rng(seed + 1))
            res["st"][(key, tname)] = dict(zip(names, si["ST"]))
            for i, nm in enumerate(names):
                res["sobol"].append({**ident, "parameter": nm, "S1": fmt(si["S1"][i]), "S1_lo": fmt(si["S1_lo"][i]),
                                     "S1_hi": fmt(si["S1_hi"][i]), "ST": fmt(si["ST"][i]), "ST_lo": fmt(si["ST_lo"][i]),
                                     "ST_hi": fmt(si["ST_hi"][i]), "n_valid": str(si["n_valid"]), "missing": ""})
            if tname == "C_base_cps_full":
                vv = float(np.nanvar(y[ab])) if np.isfinite(y[ab]).any() else -1
                if vv > res["tree"].get("C", (None, -1))[1]:
                    res["tree"]["C"] = (({**kid, "target": tname}, x[ab], y[ab]), vv)
        if not full:
            continue
        # per-key summaries (2n independent draws)
        def srow(series, option, config, band, vol, output, v):
            res["summary"].append({**kid, "series": series, "option": option, "config": config, "pass_band": band,
                                   "volume_q_per_month": vol, "output": output,
                                   **(_stats(_arr(v, m)[ab]) if v.ok else {"n_valid": "0", "mean": "NA", "sd": "NA",
                                                                            "p05": "NA", "p50": "NA", "p95": "NA"}),
                                   "evidence": weakest(v.st), "missing": v.miss})
        for band in BANDS:
            for ref in RQ3_A1:
                srow(ref, "A1", cfg[ref][band], band, "per_task", "cost_per_success_bdt", o[(ref, band)])
        for copt in RQ3_C:
            srow(copt, "C", cfg[copt], "n/a", "full_load", "cost_per_success_bdt", o[(copt, "full")])
            for q in vols:
                srow(copt, "C", cfg[copt], "n/a", fmt(q), "cost_per_success_bdt", o[(copt, q)])
        for copt in RQ3_C:
            for ref in RQ3_A1:
                for band in BANDS:
                    srow(f"{copt}/{ref}", "C/A1", f"{cfg[copt]} / {cfg[ref][band]}", band, "full_load",
                         "ratio_cost_per_success", o[(copt, "full")] / o[(ref, band)])
                    a1 = o[(ref, band)]
                    for q in list(vols) + ["full"]:
                        c = o[(copt, q)]
                        p, nv = prob_le(_arr(c, m)[ab], _arr(a1, m)[ab]) if (c.ok and a1.ok) else (None, 0)
                        st = c.st | a1.st
                        res["prob"].append({**kid, "c_option": copt, "c_config": cfg[copt], "a1_ref": ref,
                                            "a1_config": cfg[ref][band], "pass_band": band,
                                            "volume_q_per_month": "full_load" if q == "full" else fmt(q),
                                            "p_c_le_a1": fmt(p), "n_valid": str(nv), "evidence": weakest(st),
                                            "missing": (c.miss | a1.miss) if p is None else ""})
                    core = o.get((copt, "core"))
                    row = {**kid, "c_option": copt, "c_config": cfg[copt], "a1_ref": ref, "a1_config": cfg[ref][band],
                           "pass_band": band}
                    parts = [core[k] for k in ("f_box", "f_site", "cap", "c_var", "pass_")] if core else []
                    if core is None or not a1.ok or not all(pp.ok for pp in parts):
                        miss = set(a1.miss) | {k for pp in parts for k in pp.miss} | (set() if core else {code("no_config")})
                        res["xo"].append({**row, "n_valid": "0", "share_no_crossover": "NA", "q_star_p05": "NA",
                                          "q_star_p50": "NA", "q_star_p95": "NA", "q_star_p50_if_crossover": "NA",
                                          "boxes_at_q_star_p50": "NA", "evidence": weakest(a1.st), "missing": miss})
                        continue
                    qq, nox, kk = crossover_with_steps(*[_arr(pp, m)[ab] for pp in parts], _arr(a1, m)[ab])
                    valid = np.isfinite(qq) | nox
                    nv = int(valid.sum())
                    qa = np.where(nox, np.inf, qq)[valid]

                    def pct(p_):
                        if not nv:
                            return "NA"
                        v_ = float(np.percentile(qa, p_, method="inverted_cdf"))
                        return "no_crossover" if math.isinf(v_) else fmt(v_)
                    hit = qq[np.isfinite(qq)]
                    st = a1.st.union(*[pp.st for pp in parts])
                    res["xo"].append({**row, "n_valid": str(nv), "share_no_crossover": fmt(float(nox[valid].mean()) if nv else None),
                                      "q_star_p05": pct(5), "q_star_p50": pct(50), "q_star_p95": pct(95),
                                      "q_star_p50_if_crossover": fmt(float(np.median(hit))) if len(hit) else "NA",
                                      "boxes_at_q_star_p50": fmt(float(np.median(kk[np.isfinite(kk)])))
                                      if np.isfinite(kk).any() else "NA", "evidence": weakest(st), "missing": ""})
    return res


def run_mc(eng: Engine, items: list[dict], n: int, seed: int, n_check: int = 0):
    """RQ3 Monte Carlo + Sobol over the headline keys (rq3 block of cost_inputs_4opt.yaml): per key, A1-cheapest and
    A1-big-lab-small cost per success (A1 pass = rq3.a1_pass_band; the other band is also summarised), C base box and
    C low-cost box cost per success at full load and at rq3.mc_volumes (boxes = ceil(Q / capacity)), C / A1 ratios,
    P(C <= A1) by volume, the crossover volume distribution and Sobol indices (S1 Saltelli 2010, ST Jansen 1999, bootstrap
    95% intervals) on four targets. n_check > 0 repeats the Sobol pass at that size for a convergence check.
    Returns None (skipped) or a dict of row lists."""
    ctx = eng.ctx
    params = (ctx.mcd.get("parameters") or {})
    specs = {k: v for k, v in params.items() if k in MC_MAP and valid_dist(v)}
    if n <= 0:
        ctx.skipped.append(("Monte Carlo / Sobol", "not requested (run with --mc N)"))
        return None
    if not specs:
        ctx.skipped.append(("Monte Carlo / Sobol", "requested, but no parameter in inputs/mc_distributions.yaml has a "
                                                   "complete distribution (all null)"))
        return None
    rs = rq3_settings(ctx)
    by_var, flags = rq3_rules_and_targets(eng, items, rs)
    variants = rs["variants"]
    cb, keys, _ = by_var[variants[0]]
    if not keys:
        ctx.skipped.append(("Monte Carlo / Sobol", "headline tariff category or C profile not found (headline block)"))
        return None
    tsel = gv(ctx.mcd, "settings", "targets", "value")
    if tsel:
        keys = [k for k in keys if any(str(t.get("task")) == k[0] and str(t.get("language")) == k[2]
                                       and str(t.get("subgroup") or k[1]) == k[1] for t in tsel)]
    vols = [float(q) for q in (rs["mc_volumes"][0] or [])]
    q_sobol = _num(rs["mc_sobol_volume"][0])
    band_main = rs["a1_pass_band"][0] or "band_low"
    vst = (rs["mc_volumes"][1],)
    names = sorted(specs)
    nboot = int(_num(gv(ctx.mcd, "settings", "bootstrap_resamples", "value")) or 200)
    out = {"summary": [], "sobol": [], "prob": [], "xo": []}
    res_main, sel = None, []
    for rule, tb in variants:   # same draws (same seed) for every variant
        tgs = by_var[(rule, tb)][2]
        res = _mc_pass(eng, tgs, keys, specs, names, n, seed, vols, q_sobol, band_main, nboot, vst, full=True,
                       rule=rule, flags=flags, think_basis=tb)
        res_main = res_main or res
        for k_ in out:
            out[k_] += res[k_]
        for key in keys:
            tg = tgs[key]
            sel.append({"task": key[0], "subgroup": key[1], "language": key[2], "c_model_rule": rule, "think_basis": tb,
                        **{f"{r}_{b}": (tg[r].get(b) or {}).get("cfg", "NA") for r in RQ3_A1 for b in BANDS},
                        **{c: (tg.get(c) or {}).get("cfg", "NA") for c in RQ3_C},
                        **{f"{c}_pass": fmt(tg[c]["kd"]["pass"].get("base")) if tg.get(c) else "NA" for c in RQ3_C},
                        "a1_band_low_pass": fmt((tg["A1_cheapest"].get("band_low") or {}).get("pass_low")
                                                or (tg["A1_cheapest"].get("band_low") or {}).get("pass")),
                        "best_local_pass": fmt(tg.get("best_local_pass")),
                        "C_base_capacity": fmt(eng.core(tg["C_base"], cb, eng.base)["cap"]) if tg.get("C_base") else "NA"})
    conv = []
    # independent stream for the check: with the same seed, rng.random((n_check, d)) would repeat the first rows of A
    check_seed = seed + 1000
    if n_check > 0:             # main variant only
        chk = _mc_pass(eng, by_var[variants[0]][2], keys, specs, names, n_check, check_seed, vols, q_sobol, band_main,
                       nboot, vst, full=False, rule=variants[0][0], flags=flags, think_basis=variants[0][1])
        for (key, tname), st_n in res_main["st"].items():
            st_c = chk["st"].get((key, tname)) or {}
            top = sorted((p for p in st_n if np.isfinite(st_n[p])), key=lambda p: -st_n[p])[:5]
            for rank, p in enumerate(top, 1):
                c = st_c.get(p, np.nan)
                conv.append({"task": key[0], "subgroup": key[1], "language": key[2], "c_model_rule": variants[0][0],
                             "think_basis": variants[0][1], "target": tname, "rank": str(rank),
                             "parameter": p, f"ST_N{n}": fmt(st_n[p]), f"ST_N{n_check}": fmt(c),
                             "abs_diff": fmt(abs(st_n[p] - c)) if np.isfinite(c) else "NA"})
    msg = decision_tree_hook(res_main["tree"], names, ctx.results / "mc_decision_tree.txt", seed)
    ctx.notes.append(f"Decision-tree metamodel: {msg}")
    ctx.notes.append(f"Monte Carlo (RQ3): N = {n} (Saltelli, {n * (len(names) + 2)} runs per output), seed {seed}, "
                     f"{len(names)} sampled parameters ({', '.join(names)}), {len(keys)} headline keys; variants "
                     f"(c_model_rule, think_basis) {', '.join('/'.join(v) for v in variants)} (main first); A1 pass "
                     f"{band_main} for the Sobol targets; summaries over the 2N independent rows (A, B); outputs "
                     "mc_summary.csv, mc_prob_c_le_a1.csv, mc_crossover.csv, sobol_indices.csv"
                     + (f", mc_convergence.csv (N = {n_check}, seed {check_seed}, main variant)" if n_check > 0 else "") + ".")
    return {**out, "conv": conv or None,
            "meta": {"n": n, "n_check": n_check, "seed": seed, "check_seed": check_seed, "names": names, "specs": specs,
                     "keys": keys, "variants": variants, "flags": flags,
                     "flag_threshold": rs["c_quality_flag_threshold"][0],
                     "vols": vols, "q_sobol": q_sobol, "band": band_main, "nboot": nboot, "selection": sel,
                     "tariff": cb["cat"]}}


def decision_tree_hook(tree_data: dict, names: list[str], out_path: Path, seed: int) -> str:
    """Optional metamodel: a shallow regression tree of the MC output on the sampled inputs (needs scikit-learn)."""
    try:
        from sklearn.tree import DecisionTreeRegressor, export_text
    except Exception as e:  # noqa: BLE001 - any import failure means "not available"
        return f"skipped (scikit-learn not importable: {e.__class__.__name__})"
    if not tree_data:
        return "skipped (no MC output with variance)"
    lines = []
    for o, ((ident, xx, yy), _) in sorted(tree_data.items()):
        ok = np.isfinite(yy)
        t = DecisionTreeRegressor(max_depth=3, random_state=seed).fit(xx[ok], yy[ok])
        lines += [f"## option {o}: {ident}", export_text(t, feature_names=names), ""]
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return f"written to {out_path.name}"


def _kl(task, sub, lang) -> str:
    return f"{task} {lang}" + ("" if sub == "all" else f" ({sub})")


def short_cfg(cfg: str) -> str:
    """'Qwen/qwen3.7-flash' -> 'qwen3.7-flash'; 'C_rtx5080_box|gemma4_e4b|think=false' -> 'gemma4_e4b'."""
    if "|" in str(cfg):
        p = str(cfg).split("|")
        return p[1] + (" (think)" if p[-1].endswith("true") else "")
    return str(cfg).split("/")[-1]


def _sobol_agg(rows: list[dict], tname: str) -> list[tuple]:
    """[(median ST, parameter, median ST_lo, median ST_hi, min ST, max ST)] over keys, sorted by median ST."""
    byp = defaultdict(list)
    for r in rows:
        if r["target"] == tname and r["parameter"] != "all":
            byp[r["parameter"]].append((_num(r["ST"]), _num(r["ST_lo"]), _num(r["ST_hi"])))
    agg = []
    for p, vv in byp.items():
        st = [v[0] for v in vv if v[0] is not None]
        if st:
            agg.append((float(np.median(st)), p, float(np.median([v[1] for v in vv if v[1] is not None] or [np.nan])),
                        float(np.median([v[2] for v in vv if v[2] is not None] or [np.nan])), min(st), max(st)))
    return sorted(agg, key=lambda x: -x[0])


def write_mc_md(mc: dict, path: Path, args, codes: dict):
    """Short markdown summary of the RQ3 Monte Carlo: main C model rule first (top-5 ST per target class, P(C <= A1) by
    volume, Q* percentiles), a one-line comparison with the sensitivity rule per section, convergence."""
    meta = mc["meta"]
    n, nc, names, band = meta["n"], meta["n_check"], meta["names"], meta["band"]
    variants, flags = meta["variants"], meta["flags"]
    main = variants[0]                                                       # (c_model_rule, think_basis)
    sens = next((v for v in variants[1:] if v[1] == main[1]), None)          # C model rule sensitivity
    tsens = next((v for v in variants[1:] if v[0] == main[0]), None)         # think basis sensitivity

    def vv(r):
        return (r.get("c_model_rule"), r.get("think_basis"))

    def by_rule(rows, v):
        return [r for r in rows if v is not None and vv(r) == tuple(v)]

    sob = [r for r in by_rule(mc["sobol"], main) if r["parameter"] != "all"]
    keys_ok = []
    for r in sob:
        k = (r["task"], r["subgroup"], r["language"])
        if k not in keys_ok:
            keys_ok.append(k)
    na_keys = sorted({(r["task"], r["subgroup"], r["language"]) for r in mc["sobol"] if r["parameter"] == "all"}
                     - set(keys_ok))
    na_codes = sorted({codes.get(k, k[5:] if k.startswith("code:") else k)
                       for r in mc["sobol"] if r["parameter"] == "all" for k in r["missing"]})
    sel = meta["selection"]

    def lab(k):
        return _kl(*k) + (" †" if flags.get(k) == "quality_limited" else "")

    def cnt(col, rule=None):
        c = Counter(short_cfg(s[col]) for s in sel if (s["task"], s["subgroup"], s["language"]) in keys_ok
                    and vv(s) == tuple(rule or main))
        return ", ".join(f"{m} ({k} keys)" for m, k in c.most_common())

    smain = [s for s in sel if vv(s) == tuple(main) and (s["task"], s["subgroup"], s["language"]) in keys_ok]
    # keys whose C model or A1 band_low pass changes when thinking runs are allowed
    tchg = []
    if tsens:
        st_ = {(s["task"], s["subgroup"], s["language"]): s for s in sel if vv(s) == tuple(tsens)}
        for s in smain:
            k = (s["task"], s["subgroup"], s["language"])
            o_ = st_.get(k)
            if o_ and (o_["C_base"] != s["C_base"] or o_["a1_band_low_pass"] != s["a1_band_low_pass"]):
                tchg.append((k, s, o_))
    pr = {(r["c_model_rule"], r["think_basis"], r["task"], r["subgroup"], r["language"], r["c_option"], r["a1_ref"],
           r["pass_band"], r["volume_q_per_month"]): r["p_c_le_a1"] for r in mc["prob"]}

    def p_at(v, k, ref="A1_bls", q=fmt(1e7)):
        x = pr.get((*v, *k, "C_base", ref, band, q))
        return "NA" if x in (None, "NA") else f"{float(x):.2f}"
    eq = [s for s in smain if _num(s["C_base_pass"]) is not None and _num(s["a1_band_low_pass"]) is not None
          and abs(_num(s["C_base_pass"]) - _num(s["a1_band_low_pass"])) < 1e-9]
    neq = [f"{_kl(s['task'], s['subgroup'], s['language'])} (C {float(s['C_base_pass']):.3g} vs A1 "
           f"{s['a1_band_low_pass']})" for s in smain if s not in eq]
    flagged = [f"{_kl(s['task'], s['subgroup'], s['language'])} {float(s['best_local_pass']):.2f}" for s in smain
               if flags.get((s["task"], s["subgroup"], s["language"])) == "quality_limited"]
    vols = meta["vols"]
    L = ["# Monte Carlo and Sobol summary (RQ3), 2 Nov 2026", "",
         f"Written by `cost_model_4opt.py --mc {n}{f' --mc-check {nc}' if nc else ''} --seed {meta['seed']}` on "
         f"{datetime.now().strftime('%Y-%m-%d %H:%M')}. Saltelli design, N = {n} ({n * (len(names) + 2)} runs per output), "
         f"{len(names)} sampled parameters from `inputs/mc_distributions.yaml` (ranges, status and sources as set there), "
         f"{meta['nboot']} bootstrap resamples for the 95% intervals. Summaries use the 2N independent rows (A, B). Every "
         "other input stays at its base value (Track 1 + 2-Nov-2026 web inputs; C on the headline tariff "
         f"`{meta['tariff']}`). All costs BDT. Full tables: `results/mc_summary.csv`, `mc_prob_c_le_a1.csv`, "
         "`mc_crossover.csv`, `sobol_indices.csv`" + (", `mc_convergence.csv`" if nc else "") + ".", "",
         f"**Targets.** {len(meta['keys'])} headline keys; {len(keys_ok)} have a cost per success. "
         + (f"{', '.join(_kl(*k) for k in na_keys)}: NA (codes {', '.join(na_codes)}; generative tasks have no item pass "
            "rule). " if na_keys else "")
         + f"Options, chosen once at base: A1-cheapest = {cnt('A1_cheapest_' + band)}; A1-big-lab-small = "
         f"{cnt('A1_bls_' + band)}. **C model, main rule `{main[0]}`** (highest pass rate on the box; ties go to the lower "
         f"cost per success): C base box = {cnt('C_base')}; C low-cost box = {cnt('C_low')}."
         + (f" Sensitivity `{sens[0]}` (cheapest per success at full load): C base box = {cnt('C_base', sens)}; C "
            f"low-cost box = {cnt('C_low', sens)}." if sens else "")
         + f" **Equal quality:** A1 pass = {band} (best local pass rate); under the main rule C's pass rate equals it in "
         f"{len(eq)} of {len(smain)} keys" + (f" (not in: {'; '.join(neq)}: A1 uses a published score there)" if neq else "")
         + ". The other band is in the CSVs; Sobol indices do not depend on the band (a constant factor per key).", "",
         f"**Think basis, main `{main[1]}`:** the C model choice and the A1 band_low pass use thinking-off runs only, "
         "because A1 is billed without thinking tokens in the base case (crediting thinking-on quality would mix bases)."
         + (f" Sensitivity `{tsens[1]}` (thinking runs allowed) changes {len(tchg)} key(s): "
            + "; ".join(f"{_kl(*k)}: C base {short_cfg(s['C_base'])} pass {float(s['C_base_pass']):.3g} -> "
                        f"{short_cfg(o_['C_base'])} pass {float(o_['C_base_pass']):.3g}, P(C base <= A1-big-lab-small) "
                        f"at 1e7 {p_at(main, k)} -> {p_at(tsens, k)}" for k, s, o_ in tchg) + "."
            if tsens else ""), "",
         f"**† c_quality_flag = quality_limited**: best local pass rate below {fmt(meta['flag_threshold'])} (ASSUMPTION, a "
         "reporting threshold only; nothing is excluded): " + (", ".join(flagged) or "none") + ".", ""]
    # 1. top-5 ST per target class
    L += [f"## 1. Top-5 total-order indices (ST) per target class (C rule {main[0]}, {main[1]})", "",
          f"Median over the {len(keys_ok)} keys; CI = median of the per-key bootstrap 95% bounds; range = min-max of ST over "
          "keys. Per-key values with S1 in `sobol_indices.csv`.", ""]
    sob_s = [r for r in by_rule(mc["sobol"], sens) if r["parameter"] != "all"] if sens else []
    cmp_ = []
    for tname, tdesc in SOBOL_TARGETS:
        agg = _sobol_agg(sob, tname)
        if not agg:
            continue
        extra = f" (Q = {fmt(meta['q_sobol'])} tasks/month)" if tname == "C_base_cps_Q" else ""
        L += [f"**{tdesc}{extra}**", "", "| Rank | Parameter | median ST | CI | range over keys |", "|---|---|---|---|---|"]
        for i, (m, p, lo, hi, mn, mx) in enumerate(agg[:5], 1):
            L.append(f"| {i} | {p} | {m:.3f} | {lo:.3f}-{hi:.3f} | {mn:.3f}-{mx:.3f} |")
        L.append("")
        ags = {p: m for m, p, *_ in _sobol_agg(sob_s, tname)}
        if ags:
            top3s = [p for p, _ in sorted(ags.items(), key=lambda x: -x[1])[:3]]
            dmax = max(((abs(m - ags.get(p, np.nan)), p) for m, p, *_ in agg[:5] if p in ags), default=(np.nan, ""))
            cmp_.append((tname, [a[1] for a in agg[:3]] == top3s, dmax))
    if cmp_:
        same = sum(1 for c in cmp_ if c[1])
        big = max(cmp_, key=lambda c: c[2][0] if np.isfinite(c[2][0]) else -1)
        L += [f"Sensitivity `{sens[0]}`: same top-3 order in {same} of {len(cmp_)} target classes; largest change in a "
              f"top-5 median ST {big[2][0]:.3f} ({big[0]}, {big[2][1]}).", ""]
    # 2. P(C <= A1)
    L += [f"## 2. P(C base box cost per success <= A1), A1 pass {band}, C rule {main[0]}, {main[1]}", "",
          "Cell = A1-cheapest / A1-big-lab-small. Q in tasks/month; C boxes = ceil(Q / capacity); full load = one box at "
          "utilization_cap. A1 cost per success does not depend on Q.", "",
          "| Key | " + " | ".join(f"Q = {fmt(q)}" for q in vols) + " | full load |", "|---|" + "---|" * (len(vols) + 1)]

    def p2(v):
        return "NA" if v in (None, "NA") else f"{float(v):.2f}"
    for k in keys_ok:
        cells = []
        for q in [fmt(q) for q in vols] + ["full_load"]:
            cells.append(" / ".join(p2(pr.get((*main, *k, "C_base", ref, band, q))) for ref in RQ3_A1))
        L.append(f"| {lab(k)} | " + " | ".join(cells) + " |")
    allp = [(float(r["p_c_le_a1"]), r) for r in by_rule(mc["prob"], main) if r["p_c_le_a1"] not in ("NA", None)]
    for bnd in BANDS:
        for copt in RQ3_C:
            sub = [x for x in allp if x[1]["pass_band"] == bnd and x[1]["c_option"] == copt]
            if sub:
                mx = max(sub, key=lambda x: x[0])
                L.append(f"- {RQ3_LABEL[copt]}, A1 pass {bnd}: max P(C <= A1) over keys, references and volumes = "
                         f"{mx[0]:.3f} ({_kl(mx[1]['task'], mx[1]['subgroup'], mx[1]['language'])}, {RQ3_LABEL[mx[1]['a1_ref']]}, "
                         f"Q = {mx[1]['volume_q_per_month']}); cells with P > 0.5: {sum(1 for x in sub if x[0] > 0.5)} of {len(sub)}.")
    if sens:
        def n_gt(rule):
            s_ = [r for r in by_rule(mc["prob"], rule) if r["c_option"] == "C_base" and r["pass_band"] == band
                  and r["p_c_le_a1"] not in ("NA", None)]
            return sum(1 for r in s_ if float(r["p_c_le_a1"]) > 0.5), len(s_)
        (a_, t_), (b_, _) = n_gt(main), n_gt(sens)
        L.append(f"- Sensitivity `{sens[0]}` (C base box, A1 pass {band}): cells with P > 0.5: {b_} of {t_} (main {a_}).")
        if tsens:
            c_, _ = n_gt(tsens)
            L.append(f"- Sensitivity `{tsens[1]}`: cells with P > 0.5: {c_} of {t_} (main {a_}).")
    # 3. crossover
    L += ["", f"## 3. Crossover volume Q* (C base box vs A1, A1 pass {band}, C rule {main[0]}, {main[1]})", "",
          "Q* = first monthly volume (C tasks) at which C cost per success <= A1, with step costs (k boxes). Percentiles over "
          "all draws; `no_crossover` = the percentile falls among draws where A1 is cheaper at every volume.", "",
          "| Key | A1 reference | share no crossover | p05 | p50 | p95 |", "|---|---|---|---|---|---|"]

    def xo_row(rule, k, ref):
        return next((x for x in mc["xo"] if vv(x) == tuple(rule) and (x["task"], x["subgroup"], x["language"]) == k
                     and x["c_option"] == "C_base" and x["a1_ref"] == ref and x["pass_band"] == band), None)
    for k in keys_ok:
        for ref in RQ3_A1:
            r = xo_row(main, k, ref)
            if r:
                sh = _num(r["share_no_crossover"])
                L.append(f"| {lab(k)} | {RQ3_LABEL[ref]} | {f'{sh:.3f}' if sh is not None else 'NA'} | "
                         f"{r['q_star_p05']} | {r['q_star_p50']} | {r['q_star_p95']} |")
    if sens:
        def xs(rule):
            rr = [xo_row(rule, k, "A1_cheapest") for k in keys_ok]
            rr = [r for r in rr if r and _num(r["share_no_crossover"]) is not None]
            return (float(np.median([_num(r["share_no_crossover"]) for r in rr])) if rr else np.nan,
                    sum(1 for r in rr if r["q_star_p50"] not in ("no_crossover", "NA")))
        (m1, c1), (m2, c2) = xs(main), xs(sens)
        L += ["", f"Sensitivity `{sens[0]}` (vs A1-cheapest): median share with no crossover {m2:.3f} (main {m1:.3f}); "
                  f"keys with a finite p50 {c2} (main {c1})."]
    if tsens and tchg:
        L.append(f"Sensitivity `{tsens[1]}` (C base vs A1-big-lab-small, p50): "
                 + "; ".join(f"{_kl(*k)} {(xo_row(tsens, k, 'A1_bls') or {}).get('q_star_p50', 'NA')} (main "
                             f"{(xo_row(main, k, 'A1_bls') or {}).get('q_star_p50', 'NA')})" for k, _, _ in tchg) + ".")
    # 4. convergence
    L += ["", f"## 4. Convergence (C rule {main[0]}, {main[1]})", ""]
    if mc["conv"]:
        cv = [(float(r["abs_diff"]), r) for r in mc["conv"] if r["abs_diff"] not in ("NA", None)]
        if cv:
            mx = max(cv, key=lambda x: x[0])
            L.append(f"ST of the top-5 parameters (ranked at N = {n}) recomputed with an independent N = {nc} sample (seed "
                     f"{meta['check_seed']}, so it does not reuse rows of the main sample; choice accepted by the lead "
                     "2-Nov-2026): largest "
                     f"absolute difference {mx[0]:.3f} ({_kl(mx[1]['task'], mx[1]['subgroup'], mx[1]['language'])}, "
                     f"{mx[1]['target']}, {mx[1]['parameter']}); median {float(np.median([c[0] for c in cv])):.3f} over "
                     f"{len(cv)} comparisons.")
            for tname, _ in SOBOL_TARGETS:
                sub = [c for c in cv if c[1]["target"] == tname]
                if sub:
                    m2 = max(sub, key=lambda x: x[0])
                    L.append(f"- {tname}: max {m2[0]:.3f} ({_kl(m2[1]['task'], m2[1]['subgroup'], m2[1]['language'])}, "
                             f"{m2[1]['parameter']})")
            if mx[1]["target"] == "C_base_cps_Q" and mx[0] > 0.1:
                s = next((s for s in sel if vv(s) == tuple(main) and (s["task"], s["subgroup"], s["language"])
                          == (mx[1]["task"], mx[1]["subgroup"], mx[1]["language"])), None)
                cap = _num(s["C_base_capacity"]) if s else None
                if cap is not None:
                    L.append(f"- The largest difference sits where one C box's base capacity ({fmt(cap)} tasks/month, "
                             f"{short_cfg(s['C_base'])}) is close to Q = {fmt(meta['q_sobol'])}: the box count jumps "
                             "between 1 and 2 across draws, so that index converges slowly.")
            groups = defaultdict(list)
            for r in mc["conv"]:
                groups[(r["task"], r["subgroup"], r["language"], r["target"])].append(
                    (r["parameter"], _num(r[f"ST_N{n}"]), _num(r[f"ST_N{nc}"])))
            same1 = sum(1 for g_ in groups.values() if max(g_, key=lambda t: t[1] if t[1] is not None else -1)[0]
                        == max(g_, key=lambda t: t[2] if t[2] is not None else -1)[0])
            L.append(f"- Top-ranked parameter identical at N = {n} and N = {nc} in {same1} of {len(groups)} key x target "
                     "groups (among the N-ranked top 5). The A1-driven targets move most through the lognormal API price "
                     "multiplier (heavy right tail).")
    else:
        L.append("Not run (use --mc-check M).")
    path.write_text("\n".join(L) + "\n", encoding="utf-8")


# =========================================================================== headline table
def _cheapest(evals):
    """evals = [(item, core, fin)]: min cost per success, else min cost per task; else the first (NA) entry."""
    for basis in ("cps", "cpt"):
        ok = [e for e in evals if e[2][basis].ok]
        if ok:
            return min(ok, key=lambda e: float(e[2][basis].v)), basis
    return (evals[0], "none") if evals else (None, "none")


def headline_rows(eng: Engine, items: list[dict], tr: Tracer, fname: str) -> list[dict] | None:
    """Headline costs per headline task x subgroup x language (base scenario unless stated):
    A1 cheapest model and each provider's flagship (gamma base; pass band high and low); Model C base box at the headline
    volumes; crossover A1-cheapest vs C base box and payback; value per success where returns inputs exist."""
    ctx, g = eng.ctx, eng.g
    hl = g["headline"]
    cb = next((c for c in eng.cobases if c["cat"] == hl["tariff_category"]), None)
    if cb is None or not hl["c_profile"]:
        ctx.skipped.append((fname, "headline tariff category or C profile not found"))
        return None
    base = eng.base
    var_low = next((v for v in eng.variants if v["sid"] == "a1_pass=band_low"), None)
    c_items = [it for it in items if it["option"] == "C" and it["profile"] == hl["c_profile"]]
    a1_items = [it for it in items if it["option"] == "A1" and it["task"] != WILD]
    keys = sorted({(it["task"], it["subgroup"], it["language"]) for it in c_items
                   if not str(eng.task_family.get(it["task"], "")).startswith(hl["exclude_prefix"])})
    sc_a = eng.scen(NULL_CB, base)
    sc_c = eng.scen(cb, base)
    a_desc = (f"gamma {fmt(sc_a.gamma)} ({sc_a.gamma_label}); FX {fmt(sc_a.fx)}; proxy {sc_a.a1_proxy}; "
              f"t_out {sc_a.a1_tout_stat}; thinking {sc_a.a1_think}")
    rows = []

    def add(key, row_type, option, cfg, band, vals, desc, flags="", extra=None):
        miss, st = tr.row(fname, option, {k: v for k, v in vals.items() if isinstance(v, V)})
        r = {"task": key[0], "task_family": eng.task_family.get(key[0], key[0]), "subgroup": key[1], "language": key[2],
             "row_type": row_type, "option": option, "config": cfg, "pass_band": band}
        for k in ("volume_q_per_month", "cost_per_task_bdt", "pass_rate", "cost_per_success_bdt", "value_per_success_bdt",
                  "q_star_tasks_per_month", "q_star_successes_per_month", "payback_months", "npv_bdt"):
            v = vals.get(k)
            r[k] = "n/a" if v is None else fmt(v)
        cov = vge(vals["value_per_success_bdt"], vals["cost_per_success_bdt"]) \
            if vals.get("value_per_success_bdt") is not None and vals.get("cost_per_success_bdt") is not None else None
        r.update({"value_covers_cost": fmt(cov) if cov is not None else "NA", "scenario": desc,
                  "evidence": weakest(st), "flags": flags, **(extra or {}), "missing": miss})
        rows.append(r)

    for key in keys:
        value = value_per_success(ctx, g, key[0])
        a1c = [it for it in a1_items if matches(it, key)]
        a_sel = {}
        for band, var in (("band_high", base), ("band_low", var_low)):
            if var is None or not a1c:
                continue
            ev = [(it, eng.core(it, NULL_CB, var), eng.full(it, NULL_CB, var)) for it in a1c]
            (sel, basis) = _cheapest(ev)
            a_sel[band] = sel
            if sel:
                it, core, fin = sel
                add(key, "A1_cheapest", "A1", it["cfg"], band,
                    {"cost_per_task_bdt": fin["cpt"], "pass_rate": core["pass_"], "cost_per_success_bdt": fin["cps"],
                     "value_per_success_bdt": value}, a_desc, ";".join(core["notes"]),
                    {"selection": f"min {'cost per success' if basis == 'cps' else 'cost per task' if basis == 'cpt' else 'n/a'}",
                     "pass_basis": core["pass_basis"]})
            for it, core, fin in ev:
                if it.get("tier") == "flagship":
                    add(key, f"A1_flagship_{it['provider']}", "A1", it["cfg"], band,
                        {"cost_per_task_bdt": fin["cpt"], "pass_rate": core["pass_"], "cost_per_success_bdt": fin["cps"],
                         "value_per_success_bdt": value}, a_desc, ";".join(core["notes"]),
                        {"selection": "provider flagship", "pass_basis": core["pass_basis"]})
        cc = [it for it in c_items if (it["task"], it["subgroup"], it["language"]) == key]
        if not cc:
            continue
        ccores = [(it, eng.core(it, cb, base)) for it in cc]
        prof = (ctx.hw.get("profiles") or {}).get(hl["c_profile"]) or {}
        c_desc = (f"{hl['c_profile']}; life {fmt(gv(prof, 'life_years', 'value'))} y; alpha {fmt(sc_c.alpha)}; "
                  f"PUE {fmt(gv(prof, 'pue', 'value'))}; {hl['tariff_category']}; capital charge annuity "
                  f"{fmt(g['lending'])}/yr; maintenance {fmt(gv(prof, 'maintenance_share_per_year', 'value'))}/yr; "
                  f"staff {fmt(gv(prof, 'staff_bdt_per_month', 'value'))} BDT/month")
        for q in hl["volumes"]:
            ev = [(it, core, finish(core, q)) for it, core in ccores]
            (sel, basis) = _cheapest(ev)
            if sel:
                it, core, fin = sel
                add(key, "C_base_box", "C", it["cfg"], "n/a",
                    {"volume_q_per_month": q, "cost_per_task_bdt": fin["cpt"], "pass_rate": core["pass_"],
                     "cost_per_success_bdt": fin["cps"], "value_per_success_bdt": value}, c_desc, ";".join(core["notes"]),
                    {"selection": f"min {'cost per success' if basis == 'cps' else 'cost per task'} at this volume",
                     "pass_basis": core["pass_basis"], "boxes": fmt(fin["boxes"])})
        # crossover A1-cheapest vs C base box (C config = cheapest at full load)
        (csel, _) = _cheapest([(it, core, eng.full(it, cb, base)) for it, core in ccores])
        if not csel:
            continue
        c_it, c_core, c_fin = csel
        for band, asel in a_sel.items():
            if not asel:
                continue
            a_it, a_core, _ = asel
            f_c = c_core["f_box"] + c_core["f_site"]
            q = vdiv(f_c, a_core["c_var"] - c_core["c_var"], code("parallel"))
            qs = vdiv(f_c, vdiv(a_core["c_var"], a_core["pass_"], code("pass0")) - vdiv(c_core["c_var"], c_core["pass_"], code("pass0")),
                      code("parallel"))
            def _valid(qq, cap):   # Q* > 0 and within one C box (capacity in the same unit as Q*)
                if not qq.ok:
                    return "NA"
                if qq.v <= 0:
                    return "false_dominated"
                return ("true" if qq.v <= cap.v else "false_exceeds_capacity") if cap.ok else "NA"
            valid = _valid(q, c_core["cap"])
            valid_s = _valid(qs, c_core["cap"] * c_core["pass_"])
            pb, npv = payback_and_npv(eng, c_it, cb, base, a_it)
            add(key, "crossover_A1cheapest_vs_C", "A1-C", f"{a_it['cfg']} vs {c_it['cfg']}", band,
                {"q_star_tasks_per_month": q, "q_star_successes_per_month": qs, "payback_months": pb, "npv_bdt": npv,
                 "value_per_success_bdt": value},
                f"A1: {a_desc} || C: {c_desc}", "",
                {"selection": "A1 cheapest (this band) vs C cheapest at full load", "pass_basis": a_core["pass_basis"],
                 "q_star_valid": valid, "q_star_succ_valid": valid_s, "c_capacity_per_month": fmt(c_core["cap"])})
    return rows


def write_headline_md(ctx: Ctx, g: dict, rows: list[dict], tr: Tracer, codes: dict, path: Path, fname: str):
    def by(rt, band=None):
        return [r for r in rows if r["row_type"] == rt and (band is None or r["pass_band"] == band)]

    keys = []
    for r in rows:
        k = (r["task"], r["subgroup"], r["language"])
        if k not in keys:
            keys.append(k)

    def kl(k):
        return f"{k[0]} {k[2]}" + ("" if k[1] == "all" else f" ({k[1]})")

    def cell(r, col="cost_per_success_bdt"):
        if r is None:
            return "NA"
        v = r[col]
        if v in ("NA", "n/a"):
            v2 = r.get("cost_per_task_bdt", "NA")
            return f"NA (per task {v2})" if col == "cost_per_success_bdt" and v2 not in ("NA", "n/a") else v
        return v

    def find(lst, k):
        return next((r for r in lst if (r["task"], r["subgroup"], r["language"]) == k), None)

    vols = [fmt(q) for q in g["headline"]["volumes"]]
    L = ["# Headline costs, 2 Nov 2026", "",
         f"Written by `cost_model_4opt.py` on {datetime.now().strftime('%Y-%m-%d %H:%M')}. Base scenario: Track 1 values "
         "(FX 123.34, diesel 115, commercial tariff 15.36 BDT/kWh, alpha 0.10) plus the 2 Nov 2026 web inputs "
         "(planning/web_inputs/loading_decisions_2026-11-02.md; labels WEB-*). All BDT. Full table: "
         f"`results/{fname}`; every NA is traced in `results/missing_inputs_4opt.md` (codes).", "",
         "**Read with care.** A1 quality is a band except T2 Bangla (published Kaggle Global-MMLU-Lite scores): high = pass 1.0 "
         "(ASSUMPTION_BOUND), low = best local model's pass rate. A1 counts answer tokens only (thinking excluded: lower "
         "bound). Model C energy is the measured RTX 3080 Ti fit; the RTX 5080 box is assumed to match that throughput. "
         "Generative tasks (t3, t12) have no pass rule, so their cost per success is NA and cost per task is shown instead.", "",
         "## 1. A1 offshore API: cost per successful task (BDT, gamma base 1.156)", "",
         "| Task | Cheapest model | pass high | pass low | Flagships, pass high (min-max) |", "|---|---|---|---|---|"]
    for k in keys:
        ch, cl = find(by("A1_cheapest", "band_high"), k), find(by("A1_cheapest", "band_low"), k)
        fl = [r for r in rows if r["row_type"].startswith("A1_flagship") and r["pass_band"] == "band_high"
              and (r["task"], r["subgroup"], r["language"]) == k and r["cost_per_success_bdt"] not in ("NA", "n/a")]
        fr = "NA"
        if fl:
            vals = sorted((float(r["cost_per_success_bdt"]), r["config"]) for r in fl)
            fr = f"{vals[0][0]:.4g} ({vals[0][1].split('/')[-1]}) - {vals[-1][0]:.4g} ({vals[-1][1].split('/')[-1]})"
        L.append(f"| {kl(k)} | {ch['config'].split('/')[-1] if ch else 'NA'} | {cell(ch)} | {cell(cl)} | {fr} |")
    L += ["", f"## 2. Model C base box ({g['headline']['c_profile']}): cost per successful task (BDT)", "",
          "| Task | Model (at 1M) | " + " | ".join(f"Q = {v}/month" for v in vols) + " |",
          "|---|---|" + "---|" * len(vols)]
    for k in keys:
        cr = [r for r in by("C_base_box") if (r["task"], r["subgroup"], r["language"]) == k]
        if not cr:
            continue
        m = cr[-1]["config"].split("|")[1] + (" (think)" if cr[-1]["config"].endswith("true") else "")
        L.append(f"| {kl(k)} | {m} | " + " | ".join(cell(r) for r in cr) + " |")
    L += ["", "## 3. Crossover A1-cheapest vs C base box, payback and value per success", "",
          "| Task | Q* successes/month (pass high) | Q* (pass low) | Payback months | Value per success (BDT) |",
          "|---|---|---|---|---|"]
    for k in keys:
        xh, xl = find(by("crossover_A1cheapest_vs_C", "band_high"), k), find(by("crossover_A1cheapest_vs_C", "band_low"), k)
        if not (xh or xl):
            continue
        val = (xh or xl)["value_per_success_bdt"]

        def q(r):
            if r is None:
                return "NA"
            v = r["q_star_successes_per_month"]
            return f"{v} ({r['q_star_succ_valid']})" if v not in ("NA", "n/a") else "NA (no pass rule)"
        xr = xh or xl
        pbm = xr["payback_months"]
        if pbm == "NA" and "code:no_saving" in (xr.get("_miss") or ()):
            pbm = "never (A1 cheaper at full load)"
        L.append(f"| {kl(k)} | {q(xh)} | {q(xl)} | {pbm} | {val} |")
    L += ["", "Q* = monthly successful tasks at which A1-cheapest and the C base box cost the same. Validity: true = within one "
          "box's monthly capacity (in successes); false_dominated = A1 is cheaper per success at every volume (Q* <= 0); "
          "false_exceeds_capacity = more than one box is needed before C breaks even (step costs). Payback = landed capex / "
          "(A1 cost - C cash cost) at one C box at full load.", "", "## Top missing inputs behind NA cells in this table", "",
          "| Code | Input | Rows |", "|---|---|---|"]
    hk = sorted(((k, c[fname]) for k, c in tr.rows.items() if fname in c), key=lambda x: -x[1])
    for k, n in hk[:12]:
        L.append(f"| {codes.get(k, k[5:] if k.startswith('code:') else k)} | "
                 f"{CODE_DESC.get(k[5:], k) if k.startswith('code:') else '`' + k + '`'} | {n} |")
    path.write_text("\n".join(L) + "\n", encoding="utf-8")


# =========================================================================== outputs
def write_csv(rows: list[dict] | None, path: Path, codes: dict | None = None):
    """Write rows; the `missing` key set becomes short ';'-separated codes defined in missing_inputs_4opt.md."""
    if rows is None:
        return
    codes = codes or {}
    out = []
    for r in rows:
        m = r.get("missing")
        if isinstance(m, (set, frozenset)):
            r = dict(r)
            r["missing"] = ";".join(sorted(codes.get(k, k[5:] if k.startswith("code:") else k) for k in m))
        out.append(r)
    pd.DataFrame(out).to_csv(path, index=False, na_rep="NA")


def count_ok(rows, col):
    vals = [r.get(col) for r in rows]
    appl = [v for v in vals if v != "n/a"]
    return sum(1 for v in appl if v not in ("NA", None)), sum(1 for v in appl if v in ("NA", None)), len(vals) - len(appl)


def write_missing(ctx: Ctx, g: dict, tr: Tracer, out: dict, path: Path, args, codes: dict, sizes: dict):
    L = ["# Missing inputs: four-option cost model", "",
         f"Written by `cost_model_4opt.py` on {datetime.now().strftime('%Y-%m-%d %H:%M')} "
         f"(args: --mc {args.mc}{f' --mc-check {args.mc_check}' if getattr(args, 'mc_check', 0) else ''} "
         f"--seed {args.seed}). Every NA in the outputs traces to an input key (code M###, first "
         "code table) or a structural reason (named code, second table); the `missing` column of each CSV lists these "
         "codes separated by ';'. No typical/default values were substituted. Fill the input and re-run "
         "`python pass_rates_4opt.py` (only if results/raw/requests.csv changed) and `python cost_model_4opt.py`. "
         "`n/a` cells (not applicable to that option) are not NA.", ""]
    if sizes:
        L += ["File sizes: " + ", ".join(f"{k} {v / 1e6:.2f} MB" for k, v in sizes.items()) + ".", ""]
    L += ["## Run summary", "", "| Output | Rows | Headline column | computed | NA | n/a |", "|---|---|---|---|---|---|"]
    for name, (rows, col) in out.items():
        if rows is None:
            L.append(f"| {name} | not written | | | | |")
            continue
        okc, nac, nap = count_ok(rows, col)
        L.append(f"| {name} | {len(rows)} | {col} | {okc} | {nac} | {nap} |")
    fo = out.get("four_option_costs.csv", (None, None))[0] or []
    if fo:
        L += ["", "| four_option_costs.csv by option | rows | cost_per_task_bdt computed | cost_per_success_bdt computed | "
              "energy_cost_per_task_bdt computed | capacity_per_month computed |", "|---|---|---|---|---|---|"]
        for o in OPTIONS:
            r = [x for x in fo if x["option"] == o]
            if r:
                L.append(f"| {o} | {len(r)} | {count_ok(r, 'cost_per_task_bdt')[0]} | {count_ok(r, 'cost_per_success_bdt')[0]} | "
                         f"{count_ok(r, 'energy_cost_per_task_bdt')[0]} | {count_ok(r, 'capacity_per_month')[0]} |")
    L += ["", "## Notes, decisions and discrepancies", ""]
    fxb = g["fx_base"]
    L.append(f"- **FX discrepancy:** base FX = {fmt(fxb)} BDT/USD (economics_scenarios.yaml, VERIFIED, 14-Sep-2026 as rounded "
             f"in Track 1). The team spreadsheet (Inputs!B5) uses {g['fx_sheet']} (15-Sep-2026), which Track 1 flags as "
             "not re-confirmed. The engine keeps the base value; reconcile before publication. Sensitivity: "
             f"{', '.join(fmt(v) for v in g['fx_sens'])} BDT/USD.")
    L.append(f"- **gamma (offshore payment friction, SCENARIO, legally uncertain):** base {fmt(g['gamma_base'])} (unregistered "
             "SME: 15% reverse-charge VAT not reclaimable x 0.55% card FX spread); variants "
             + ", ".join(f"{k} {fmt(v)}" for k, v in g["gamma_scen"].items())
             + " (low: VAT-registered firm reclaiming the VAT; high: also grossing up 20% non-resident withholding). "
             "Archetype rows compute gamma from the components with the archetype's vat_registered (null now).")
    L.append("- **Track 1 cut-off:** values frozen at 15 Sep 2026 are the base case. Dated scenarios ("
             f"post_cutoff_overrides {'enabled' if g['post_cutoff_enabled'] else 'off'}): "
             + ("; ".join(f"{k} (" + ", ".join(f"{p} = {gv(e, 'value')}" for p, e in (c.get('overrides') or {}).items())
                          + f", dated {c.get('date')})" for k, c in g["post_cutoff_cases"].items()) or "none") + ".")
    L.append("- **Model C tokens:** results/task_quality.csv mean_prompt_eval_count / mean_eval_count per model x think x task "
             "x subgroup x language (summary_L3.csv has no token columns). Base `l3_measured` = Ollama counts on the real L3 "
             "workload (prompt_eval_count can exclude prefix-cached template tokens: a warm-cache serving case). Variant "
             "`l3_plus_template_upper` adds template_overhead_tokens.csv (instructions + JSON schema): upper bound.")
    L.append("- **Model C energy / electricity:** E_task[J] = c0 + e_pre x T_in + e_dec x T_out (k=1 length-grid OLS). "
             "BDT/kWh at the meter = k_wall x PUE x T_blended, T_blended = (1 - alpha) x grid + alpha x (diesel x SFC + O&M), "
             "alpha = 0 -> grid tariff only (as analyze_and_export.py). With always_on, fixed idle electricity = "
             "P_idle_loaded x 730 h per box and the variable cost uses the energy above idle, (E_task - P_idle x s_task), so idle "
             "power during busy time is not double counted; energy_cost_per_task_bdt is the gross figure comparable with "
             "cost_scenarios.csv c_C_bdt.")
    L.append("- **Model C seconds per task / capacity:** s = T_in / prefill_tps + T_out / decode_tps + load-free overhead, with "
             "the k=1 L2 headline TPS (model_c_parameters.csv) and the L3 per-task token counts. Overhead (base `l2_residual`) "
             "= median over k=1 L2 length cells of e2e - T_in/prefill - T_out/decode (energy_calibration_cells.csv); it is NA "
             "(code l2_overhead_includes_wait) while the L2 run predates localhost_wait_fixed_date. Bounds: `zero_lower_bound` "
             "(capacity upper bound) and `l2_residual_incl_wait` (capacity lower bound). The L3 mean e2e is not used (29 Oct "
             "L3 rows include a ~2 s localhost wait); post-fix L3 e2e appears only as l3_e2e_crosscheck_s. Capacity = 3600 x "
             "730 x utilization_cap / s; boxes = ceil(Q / capacity); k>1 concurrency not used (conservative).")
    L.append("- **Pass rules (task_registry.csv, ASSUMPTION):** classification / MCQ items succeed when correct; OCR when "
             "CER <= 0.10 (sensitivity 0.05, 0.20); extraction when field F1 >= 0.80 (sensitivity 0.90, 1.00); generative "
             "tasks have no item rule (cost per task next to mean_quality_score; cost per success NA, code no_item_pass_rule; "
             f"optional threshold {'ON' if g['gen_opt_on'] else 'off'}). Item pass rates: pass_rates_4opt.py streams "
             "results/raw/requests.csv read-only (L3, measure, status ok, think=false) into results/task_pass_rates.csv; "
             "think=true keeps the task_quality.csv mean for 'correct' rules only. Sensitivity thresholds run as variants "
             "pass_rule=sens1 / sens2.")
    L.append("- **A1 tokens:** results/api_token_counts.csv, proxy o200k (base) / gemma (variant); t_in = standard prompt mean "
             "plus the JSON schema the task sends as structured output (include_schema_tokens = "
             f"{str(g['a1_schema']).lower()}, size parsed from the row note); t_out = pooled MEDIAN (base), mean (sensitivity), "
             "p90 (upper bound); Bangla rows used directly (no passage-level fertility on top). Base counts answer tokens only "
             "(thinking excluded: lower bound); variant a1_think=on bills t_think_multiplier x T_out as output for models whose "
             f"pricing page bills reasoning as output (per-task pooled ratio; T2 uses the {g['a1_l2_cell']} cell ratio). Image "
             "tokens = image_count x formula(mean sent W, H) per model (api_image_tokens.csv: Anthropic ceil(W/28) x ceil(H/28); "
             "gpt-6-astra ceil(W/32) x ceil(H/32) x 1.2; Qwen 32 px rule + 2; Gemini 1,120 per image, legacy 258/768-tile rule "
             "as variant a1_image=alt_formula; other OpenAI models and DeepSeek NA, text-only part in "
             "cost_per_task_text_only_bdt). Applying the formula to the MEAN image size is an approximation. Cached-input and "
             "batch discounts are not applied (upper bound). A1 quality: T2 bn from the Kaggle Global-MMLU-Lite Bengali board "
             "(published_reference.csv; gpt-6.1-sol 70.0 excluded); otherwise a band: high 1.0 (base, ASSUMPTION_BOUND), low = "
             "best local pass rate for that task x language (variant a1_pass=band_low).")
    if ctx.gap_filled:
        L.append("- **Track 1 gap fills** (null in economics_scenarios.yaml, filled from cost_inputs_4opt.yaml track1_gap_fills): "
                 + "; ".join(f"{k} = {v:g} ({s})" for k, v, s in ctx.gap_filled) + ".")
    L.append("- **Crossover:** per task x language x scenario, the cheapest configuration of each option at full load (sel = "
             "cps: min cost per success; cpt: min cost per task; none: nothing computable, first configuration shown); "
             "Q* = (F_i - F_j) / (c_j - c_i) with F = one box + site fixed cost (BDT/month), c = BDT per task, cap = tasks per "
             "month per box; q_star_succ uses c / pass. q_star_valid: true, false_dominated (Q* <= 0), false_exceeds_capacity. "
             "Payback (months) = landed capex / (cost of j - cash cost of i) at Q = one box of i at full load; NPV (BDT) adds "
             "the Income Tax Act 2023 WDV tax shield once corporate tax and discount rates exist. Only scenario variants that "
             "change a candidate of the pair are listed; alpha / FX / gamma values follow from scenario_id (base: alpha "
             f"{fmt(g['alpha_base'])}, FX {fmt(g['fx_base'])}, gamma {fmt(g['gamma_base'])}).")
    L.append("- **Staff cost in the Monte Carlo:** `staff_multiplier` (mc_distributions.yaml) scales each profile's own "
             "staff_bdt_per_month (C 3,100, B 12,500 BDT/month in hardware_profiles.yaml); the absolute override "
             "`staff_bdt_per_month` is null because it would give B and C the same staff cost.")
    L.append("- **RQ3 Monte Carlo and feasibility maps** (settings: cost_inputs_4opt.yaml `rq3`; status SCENARIO): targets are "
             "the headline keys, each with four options chosen once at base (A1-cheapest; A1-big-lab-small = cheapest of "
             "rq3.a1_big_lab_small_models that price the task's modality; C base box = headline.c_profile; C low-cost box "
             "= rq3.c_profile_low_cost). C model per rq3.c_model_rule (column c_model_rule): main best_pass = best pass "
             "rate on the box (ties -> lower cost per success), sensitivity cheapest_per_success. Think basis "
             "(rq3.think_basis, column think_basis): main think_false_only (C candidates and the A1 band_low pass from "
             "thinking-off runs, as A1 is billed without thinking tokens), sensitivity with_thinking_runs; the base outputs "
             "keep the engine's own band_low (all runs). Equal quality: A1 pass = "
             "rq3.a1_pass_band (band_low = best local pass rate). c_quality_flag = quality_limited where the best local pass "
             "rate is below rq3.c_quality_flag_threshold (ASSUMPTION, reporting only). A2 required throughput: rented 24/7 "
             "(divided by u_cap, main) and on-demand matched to load (lower bound). "
             "`python cost_model_4opt.py --mc N --mc-check M` writes mc_summary.csv, "
             "mc_prob_c_le_a1.csv, mc_crossover.csv, sobol_indices.csv, mc_convergence.csv and mc_summary_<date>.md; "
             "`python feasibility_maps.py` writes feasibility_map_grid.csv, feasibility_breakeven.csv, "
             "feasibility_cost_curves.csv and feasibility_summary_<date>.md (its `missing` column lists input keys verbatim, "
             "not M codes); `python make_rq3_figures.py` renders results/figures/fig_rq3_*.png from those CSVs. Generative tasks "
             "(t3, t12) have no item pass rule, so every cost-per-success output of theirs is NA (code no_item_pass_rule).")
    for n_ in ctx.notes:
        L.append(f"- {n_}")
    L += ["", "## Skipped modules", ""]
    L += [f"- **{m}:** {r}" for m, r in ctx.skipped] or ["- none"]
    L += ["", "## Missing inputs (every NA traces here)", "",
          "| Code | Missing input | Status | Rows affected | Affected outputs (file [option]: columns) |",
          "|---|---|---|---|---|"]
    inputs = {k: v for k, v in tr.rows.items() if not k.startswith("code:")}
    struct = {k: v for k, v in tr.rows.items() if k.startswith("code:")}

    def cols_txt(k):
        byf = defaultdict(lambda: (set(), set()))
        for (f, o), cs in tr.cols[k].items():
            byf[f][0].add(o)
            byf[f][1].update(cs)
        return "<br>".join(f"{f.replace('.csv', '')} [{', '.join(sorted(os_))}]: {', '.join(sorted(cs))}"
                           for f, (os_, cs) in sorted(byf.items()))

    for k in sorted(inputs, key=lambda k: (-sum(inputs[k].values()), k)):
        st = ctx.reg.get(k, {}).get("status", "OPEN")
        L.append(f"| {codes.get(k, '?')} | `{k}` | {st} | {sum(inputs[k].values())} | {cols_txt(k)} |")
    L += ["", "## Structural NA codes (not an input gap)", "", "| Code | Meaning | Rows affected | Affected outputs |",
          "|---|---|---|---|"]
    for k in sorted(struct, key=lambda k: (-sum(struct[k].values()), k)):
        c = k[5:]
        L.append(f"| {c} | {CODE_DESC.get(c, '')} | {sum(struct[k].values())} | {cols_txt(k)} |")
    L += ["", "## Label codes", "", "| Column | Code | Meaning |", "|---|---|---|"]
    L += [f"| flags | {k} | {v} |" for k, v in FLAG_DESC.items()]
    L += [f"| pass_basis | {k} | {v} |" for k, v in PASS_BASIS_DESC.items()]
    L += ["| seconds_basis | rates+ovh:<basis> | T_in / prefill_tps + T_out / decode_tps + overhead (<basis>) |",
          "| volume_basis | full_load / per_task / Q=<n> | one box at utilization_cap / A1 per task / volume-grid row |",
          "| evidence | weakest status among the inputs of the row | VERIFIED > VERIFIED-SECONDARY > DERIVED > ASSUMPTION > "
          "ASSUMPTION_BOUND > SCENARIO > EXAMPLE > OPEN |"]
    L += ["", "## Input files read", "", "| File | Modified |", "|---|---|"]
    seen = set()
    for f, mt in ctx.files:
        if f not in seen:
            seen.add(f)
            L.append(f"| {f} | {mt} |")
    path.write_text("\n".join(L) + "\n", encoding="utf-8")


# =========================================================================== main
def build_engine(root: Path = ROOT):
    """Load every input and build the cost engine (shared by main() and feasibility_maps.py).
    Returns (ctx, g, treg, items, eng)."""
    ctx = Ctx(root)
    g = load_globals(ctx)
    treg = load_task_registry(ctx)
    prs = PassRates(ctx)
    c_items = load_c_items(ctx, g, treg, prs)
    cpass = c_pass_lookup(c_items)
    c_keys = {(it["task"], it["language"]) for it in c_items}
    items = (load_a1_items(ctx, g, treg, c_keys, best_local_pass(c_items)) + load_a2_items(ctx, g, cpass)
             + load_b_items(ctx, g, cpass) + c_items)
    cobases, variants = build_cobases(g), build_variants(ctx, g, treg)
    eng = Engine(ctx, g, cobases, variants)
    eng.task_family = {t: str(r.get("family") or t) for t, r in treg.items()}
    return ctx, g, treg, items, eng


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--mc", type=int, default=0, help="Monte Carlo base sample size N (Saltelli: N x (d + 2) runs)")
    ap.add_argument("--mc-check", type=int, default=0,
                    help="convergence check: repeat the Sobol pass with an independent sample of this size")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args(argv)
    (ROOT / "results").mkdir(exist_ok=True)
    ctx, g, treg, items, eng = build_engine(ROOT)
    res = ctx.results
    tr = Tracer()
    fo = four_option_rows(eng, items, tr)
    xo = crossover_rows(eng, items, tr)
    ar = archetype_rows(eng, items, tr)
    fc = forecast_rows(eng, items, tr)
    mc = run_mc(eng, items, args.mc, args.seed, args.mc_check)
    mcs, sob = (mc["summary"], mc["sobol"]) if mc else (None, None)
    hname = f"headline_costs_{datetime.now().strftime('%Y-%m-%d')}.csv"
    hl = headline_rows(eng, items, tr, hname)
    codes = tr.codes()
    files = {"four_option_costs.csv": fo, "crossover_volumes.csv": xo, "archetype_feasibility.csv": ar,
             "forecast_costs.csv": fc, "mc_summary.csv": mcs, "sobol_indices.csv": sob, hname: hl}
    if mc:
        files.update({"mc_prob_c_le_a1.csv": mc["prob"], "mc_crossover.csv": mc["xo"], "mc_convergence.csv": mc["conv"]})
    if hl is not None:
        write_headline_md(ctx, g, [dict(r, missing="", _miss=r["missing"]) for r in hl], tr, codes,
                          res / hname.replace(".csv", ".md"), hname)
    sizes = {}
    for name, rows in files.items():
        if rows is not None:
            write_csv(rows, res / name, codes)
            sizes[name] = (res / name).stat().st_size
    if mc:
        write_mc_md(mc, res / f"mc_summary_{datetime.now().strftime('%Y-%m-%d')}.md", args, codes)
    outs = {"four_option_costs.csv": (fo, "cost_per_task_bdt"), "crossover_volumes.csv": (xo, "q_star"),
            "archetype_feasibility.csv": (ar, "cost_per_success_bdt"), "forecast_costs.csv": (fc, "cost_per_task_bdt"),
            "mc_summary.csv": (mcs, "mean"), "sobol_indices.csv": (sob, "ST"), hname: (hl, "cost_per_success_bdt")}
    if mc:
        outs.update({"mc_prob_c_le_a1.csv": (mc["prob"], "p_c_le_a1"), "mc_crossover.csv": (mc["xo"], "q_star_p50"),
                     "mc_convergence.csv": (mc["conv"], "abs_diff")})
    write_missing(ctx, g, tr, outs, res / "missing_inputs_4opt.md", args, codes, sizes)
    okc, nac, nap = count_ok(fo, "cost_per_task_bdt")
    eok = count_ok(fo, "energy_cost_per_task_bdt")[0]
    print(f"[4opt] four_option_costs={len(fo)} (cost_per_task computed {okc}, NA {nac}, n/a {nap}; "
          f"energy_cost computed {eok}) crossover={len(xo)} archetypes={len(ar)} "
          f"forecast={'skipped' if fc is None else len(fc)} mc={'skipped' if mcs is None else len(mcs)} "
          f"missing_keys={len(tr.rows)} -> {res}")


if __name__ == "__main__":
    main()

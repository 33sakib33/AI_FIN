"""RQ3 feasibility maps: which option is cheapest per successful task, by volume and one driver at a time.

  python feasibility_maps.py

Deterministic grids per headline key (non-appendix task x subgroup x language, as in headline_costs_<date>.csv), built
on the cost engine of cost_model_4opt.py (build_engine, rq3_rules_and_targets, rq3_option_cps). Never reads results/raw/
and calls no model. Settings and grid axes: inputs/cost_inputs_4opt.yaml `rq3` (status SCENARIO).

Options per key, chosen once at base: A1-cheapest, A1-big-lab-small, C base box, C low-cost box. The C model on each box
follows rq3.c_model_rule: main best_pass (best pass rate on the box, ties -> lower cost per success; C's pass then equals
the A1 band_low pass, so the comparison is at equal quality) and the sensitivity cheapest_per_success (column
c_model_rule). rq3.think_basis: main think_false_only (C candidates and the A1 band_low pass from thinking-off runs only,
as A1 is billed without thinking tokens), sensitivity with_thinking_runs (column think_basis). A1 pass =
rq3.a1_pass_band (band_low = best local pass rate). c_quality_flag marks keys whose best local
pass rate is below rq3.c_quality_flag_threshold (ASSUMPTION, reporting only).

Grid: volume Q (rq3.feasibility_grid.volume_log10) x each driver in turn (FX, gamma, energy = tariff multiplier x alpha x
diesel, capex multiplier, A1 price multiplier), every other input at base. Cell = cheapest option; residency variant =
cheapest C option (A1 / A2 excluded when data must stay in Bangladesh). An option whose cost is unknown makes the cell NA
(it cannot be ranked); an option with no configuration for the key is left out. Keys without a cost per success (no
item pass rule) get one NA row per rule.

Writes
  results/feasibility_map_grid.csv      long format: rule x key x driver x driver value x Q, cost per success per option,
                                        cheapest option (unconstrained and residency-constrained), evidence, missing keys
  results/feasibility_breakeven.csv     per key at base: break-even A1 multiplier, base crossover Q*, B / A2 required
                                        throughput, C throughput at k=1 (long format: one measure per row)
  results/feasibility_cost_curves.csv   base cost per success vs volume (log grid plus every box step), for the figures
  results/feasibility_summary_<date>.md
The `missing` columns list input keys verbatim (structural reasons by bare code name, defined in missing_inputs_4opt.md).
Figures: make_rq3_figures.py (reads these CSVs).
"""
from __future__ import annotations

import argparse
import math
import sys
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import cost_model_4opt as cm  # noqa: E402

FG = "inputs/gpu_rental_prices.csv"
OPTS = list(cm.RQ3_OPTS)
C_OPTS = list(cm.RQ3_C)
DRIVER_UNIT = {"all": "n/a", "base": "n/a", "fx": "BDT/USD", "gamma": "multiplier", "energy": "BDT/kWh blended",
               "capex": "x landed capex", "a1_price": "x A1 list price"}
GRID_DRIVERS = ("fx", "gamma", "energy", "capex", "a1_price")
NA_ROW = "NA"


def miss_txt(keys) -> str:
    return ";".join(sorted(k[5:] if str(k).startswith("code:") else str(k) for k in keys))


def pick_winner(vals: dict, allowed) -> tuple:
    """vals: option -> (cost per success or None, missing keys). Returns (winner | 'NA', cost | None, missing keys).
    An option whose only missing reason is code:no_config does not exist for the key and is left out; any other unknown
    option makes the cell NA (the cheapest cannot be known). Ties go to the earlier option in `allowed`."""
    allowed = list(allowed)
    cand, miss = {}, set()
    for o in allowed:
        v, m = vals[o]
        if v is None:
            if set(m) == {"code:no_config"}:
                continue
            miss |= set(m)
        else:
            cand[o] = v
    if miss:
        return NA_ROW, None, miss
    if not cand:
        return NA_ROW, None, {"code:no_config"}
    w = min(cand, key=lambda o: (cand[o], allowed.index(o)))
    return w, cand[w], set()


def _vals_at(per: dict, arrs: dict, i: int) -> dict:
    out = {}
    for o, v in per.items():
        if not v.ok:
            out[o] = (None, v.miss)
        else:
            x = float(arrs[o][i])
            out[o] = (x, frozenset()) if math.isfinite(x) else (None, frozenset({"code:non_finite"}))
    return out


def build_drivers(g: dict, rs: dict, cb: dict) -> list[tuple]:
    """[(name, set_, ov, driver values, extra columns)]; set_ / ov hold V arrays (one entry per driver value)."""
    gr = rs["grid"]

    def vals(name):
        v, st, _ = gr.get(name, (None, "OPEN", ""))
        return np.array([float(x) for x in (v or [])], float), st

    out = [("base", {}, {}, np.array([np.nan]), {})]
    fx, st = vals("fx_bdt_per_usd")
    if len(fx):
        out.append(("fx", {"fx": cm.V(fx, (), (st,))}, {}, fx, {}))
    ga, st = vals("api_friction_gamma")
    if len(ga):
        out.append(("gamma", {"gamma": cm.V(ga, (), (st,)), "gamma_label": "rq3 grid"}, {}, ga, {}))
    (tm, s1), (al, s2), (di, s3) = vals("grid_tariff_multiplier"), vals("alpha_backup_share"), vals("diesel_bdt_per_litre")
    if len(tm) and len(al) and len(di):
        combos = np.array([(t, a, d) for t in tm for a in al for d in di], float)
        set_ = {"alpha": cm.V(combos[:, 1], (), (s2,))}
        ov = {"tariff_multiplier": cm.V(combos[:, 0], (), (s1,)), "diesel": cm.V(combos[:, 2], (), (s3,))}
        tb = cm.t_blended(g, cm.make_scen(g, cb, {"sid": "grid", "dims": frozenset(), "set": set_, "ov": ov}))
        tbv = np.broadcast_to(np.asarray(tb.v, float), (len(combos),)) if tb.ok else np.full(len(combos), np.nan)
        out.append(("energy", set_, ov, tbv, {"tariff_multiplier": combos[:, 0], "alpha": combos[:, 1],
                                              "diesel_bdt_per_litre": combos[:, 2]}))
    cx, st = vals("capex_multiplier")
    if len(cx):
        out.append(("capex", {}, {"capex_multiplier": cm.V(cx, (), (st,))}, cx, {}))
    ap, st = vals("api_price_multiplier")
    if len(ap):
        out.append(("a1_price", {}, {"api_price_multiplier": cm.V(ap, (), (st,))}, ap, {}))
    return out


def grid_rows(eng, keys, tgs, drivers, vols, band, vst, rule, flags, store):
    """Long-format grid rows for one variant rule = (c_model_rule, think_basis); fills
    store[(rule, key, driver)] = {"dvals", "win", "win_res", "cps"}."""
    rows = []
    for key in keys:
        tg = tgs[key]
        head = {"c_model_rule": rule[0], "think_basis": rule[1], "task": key[0], "subgroup": key[1], "language": key[2],
                "c_quality_flag": flags.get(key, "NA")}
        key_rows, all_na, key_miss = [], True, set()
        for dname, set_, ov, dvals, extra in drivers:
            npt = len(dvals)
            o = cm.rq3_option_cps(eng, tg, set_, ov, vols, band, (vst,))
            win = np.full((npt, len(vols)), len(OPTS), int)
            win_res = np.full((npt, len(vols)), len(OPTS), int)
            cps = np.full((npt, len(vols), len(OPTS)), np.nan)
            for j, q in enumerate(vols):
                per = {"A1_cheapest": o[("A1_cheapest", band)], "A1_bls": o[("A1_bls", band)],
                       "C_base": o[("C_base", q)], "C_low": o[("C_low", q)]}
                arrs = {k: cm._arr(v, npt) for k, v in per.items()}
                ev = cm.weakest(frozenset().union(*[v.st for v in per.values()]) | {vst})
                for i in range(npt):
                    vals = _vals_at(per, arrs, i)
                    w, wv, wm = pick_winner(vals, OPTS)
                    r_, rv, rm = pick_winner(vals, C_OPTS)
                    if w != NA_ROW:
                        win[i, j] = OPTS.index(w)
                        all_na = False
                    if r_ != NA_ROW:
                        win_res[i, j] = OPTS.index(r_)
                        all_na = False
                    key_miss |= wm | rm
                    for k_, o_ in enumerate(OPTS):
                        if vals[o_][0] is not None:
                            cps[i, j, k_] = vals[o_][0]
                    row = {**head, "driver": dname, "driver_value": cm.fmt(dvals[i]) if dname != "base" else "n/a",
                           "driver_unit": DRIVER_UNIT[dname]}
                    for col in ("tariff_multiplier", "alpha", "diesel_bdt_per_litre"):
                        row[col] = cm.fmt(extra[col][i]) if col in extra else "n/a"
                    row["volume_q_per_month"] = cm.fmt(q)
                    for o_ in OPTS:
                        row[f"cps_{o_}"] = cm.fmt(vals[o_][0])
                    row.update({"cheapest_option": w, "cheapest_cps": cm.fmt(wv), "cheapest_option_residency": r_,
                                "cheapest_cps_residency": cm.fmt(rv),
                                "residency_flips": ("true" if (w in cm.RQ3_A1 and r_ != NA_ROW) else "false")
                                if w != NA_ROW else "NA",
                                "evidence": ev, "missing": miss_txt(wm | rm)})
                    key_rows.append(row)
            store[(rule, key, dname)] = {"dvals": dvals, "win": win, "win_res": win_res, "cps": cps}
        if all_na:   # e.g. no item pass rule: one NA row instead of a grid of NA cells
            r0 = dict(key_rows[0])
            r0.update({"driver": "all", "driver_value": "n/a", "driver_unit": "n/a", "volume_q_per_month": "n/a",
                       "missing": miss_txt(key_miss)})
            rows.append(r0)
        else:
            rows.extend(key_rows)
    return rows


def a2_reference_prices(ctx, rs: dict) -> dict:
    """Per GPU family: the cheapest regional on-demand row (price per GPU-hour) and that row's lowest commitment price."""
    gpu = ctx.gpu
    fams = rs["a2_reference_gpus"][0] or {}
    prefix = str(rs["a2_regional_basis_prefix"][0] or "region-specific").lower()
    out = {}
    for fam, labels in fams.items():
        best = None
        recs = [] if gpu is None or gpu.empty else gpu[gpu["gpu"].isin(list(labels))].to_dict("records")
        for r in recs:
            if not str(r.get("region_basis") or "").lower().startswith(prefix):
                continue
            od, n = cm._num(r.get("on_demand_usd_per_hour")), cm._num(r.get("gpus_per_server"))
            if od is None or not n:
                continue
            if best is None or od / n < best[0]:
                best = (od / n, r)
        if best is None:
            k = f"{FG}: no regional on-demand row for {fam} (rq3.a2_reference_gpus)"
            ctx.register(k, "OPEN")
            out[fam] = {"od": cm.na(k), "commit": None, "detail": "NA"}
            continue
        r = best[1]
        hw = f"{r['provider']}/{r['sku']}"
        src = {"status": r.get("status"), "source": r.get("source_url")}
        n = ctx.inp(FG, f"{hw}.gpus_per_server", {"value": r.get("gpus_per_server"), **src})
        od = ctx.inp(FG, f"{hw}.on_demand_usd_per_hour", {"value": r.get("on_demand_usd_per_hour"), **src}) / n
        commits = [(c, cm._num(r.get(f"{c}_usd_per_hour"))) for c in ("commit_1yr", "commit_3yr")]
        commits = [c for c in commits if c[1] is not None]
        commit = None
        if commits:
            cname, cv = min(commits, key=lambda x: x[1])
            commit = (cname, ctx.inp(FG, f"{hw}.{cname}_usd_per_hour", {"value": cv, **src}) / n)
        out[fam] = {"od": od, "commit": commit,
                    "detail": f"{hw}, {r['region']}, {r['gpu']}, {int(float(r['gpus_per_server']))} GPU/server, "
                              f"{r['region_basis']}"}
    return out


def breakeven_rows(eng, items, rs, cb, keys, by_rule, flags, band_main):
    ctx, g = eng.ctx, eng.g
    sc_a = eng.scen(cm.NULL_CB, eng.base)
    rules = rs["variants"]          # (c_model_rule, think_basis), main first
    NAV = ("n/a", "n/a")
    b_items = {it["profile"]: it for it in items if it["option"] == "B"}
    bF = {}
    for pid in rs["b_reference_profiles"][0] or []:
        it = b_items.get(pid)
        if it is None:
            k = f"{cm.F_HW}: profile '{pid}' not found (rq3.b_reference_profiles)"
            ctx.register(k, "OPEN")
            bF[pid] = cm.na(k)
        else:
            core = eng.core(it, cb, eng.base)
            bF[pid] = core["f_box_ex"] + core["f_site"]
    a2 = a2_reference_prices(ctx, rs)
    rows = []
    u, gam, fx = g["u_cap"], sc_a.gamma, sc_a.fx

    def add(key, rule, ref, cfg, band, measure, comp, detail, v, unit, why=None):
        v = cm.lift(v) if v is not None else cm.na(cm.code("no_config"))
        miss = "" if v.ok else miss_txt(v.miss)
        if why:
            miss = why
        rows.append({"c_model_rule": rule[0], "think_basis": rule[1], "task": key[0], "subgroup": key[1], "language": key[2],
                     "c_quality_flag": flags.get(key, "NA"), "a1_ref": ref, "a1_config": cfg, "pass_band": band,
                     "measure": measure, "comparator": comp, "comparator_detail": detail,
                     "value": cm.fmt(v) if v.ok and not why else "NA", "unit": unit, "evidence": cm.weakest(v.st),
                     "missing": miss})

    for key in keys:
        tg0 = by_rule[rules[0]][2][key]
        o0 = {b: cm.rq3_option_cps(eng, tg0, {}, {}, (), b) for b in cm.BANDS}
        # --- independent of the C rule and the think basis: A1 cost per task, B, A2
        for ref in cm.RQ3_A1:
            cfg = (tg0[ref].get(band_main) or {}).get("cfg", "NA")
            core = o0[band_main][(ref, band_main, "core")]
            cpt = core["c_var"] if core else cm.na(cm.code("no_config"))
            add(key, NAV, ref, cfg, "n/a", "a1_cost_per_task_bdt", ref, f"FX {cm.fmt(fx)}, gamma {cm.fmt(gam)}",
                cpt, "BDT/task")
            for pid, F in bF.items():
                add(key, NAV, ref, cfg, "n/a", "b_fixed_monthly_ex_energy_bdt", pid,
                    "capital charge + maintenance + colocation + staff; energy excluded", F, "BDT/month")
                add(key, NAV, ref, cfg, "n/a", "b_required_tasks_per_s_lower_bound", pid,
                    f"F_B / (A1 cost per task x 3600 x {cm.fmt(g['H'])} h x u_cap {cm.fmt(u)}); energy excluded",
                    cm.b_required_tasks_per_s(F, cpt, g["H"], u), "tasks/s")
            for fam, ap in a2.items():
                add(key, NAV, ref, cfg, "n/a", "a2_price_usd_per_gpu_hour_on_demand", f"A2 {fam}", ap["detail"],
                    ap["od"], "USD/GPU-hour")
                add(key, NAV, ref, cfg, "n/a", "a2_required_tasks_per_s_rented_24_7", f"A2 {fam}",
                    f"on-demand price x gamma {cm.fmt(gam)} x FX {cm.fmt(fx)} / (A1 cost per task x 3600 x u_cap "
                    f"{cm.fmt(u)}); paid 730 h, useful work u_cap of them (as B); per GPU",
                    cm.a2_required_tasks_per_s(ap["od"], gam, fx, cpt, u), "tasks/s")
                add(key, NAV, ref, cfg, "n/a", "a2_required_tasks_per_s_on_demand_matched_lb", f"A2 {fam}",
                    "on-demand hours matched to load (no u_cap): lower bound; per GPU",
                    cm.a2_required_tasks_per_s(ap["od"], gam, fx, cpt), "tasks/s")
                if ap["commit"] is not None:
                    cname, cprice = ap["commit"]
                    add(key, NAV, ref, cfg, "n/a", "a2_required_tasks_per_s_commitment_24_7", f"A2 {fam}",
                        f"{cname} price on the same row, billed for every hour (divided by u_cap); per GPU",
                        cm.a2_required_tasks_per_s(cprice, gam, fx, cpt, u), "tasks/s")
        # --- per variant (c_model_rule, think_basis): A1 cost per success (band_low depends on the think basis) and C
        for rule in rules:
            tg = by_rule[rule][2][key]
            o = {b: cm.rq3_option_cps(eng, tg, {}, {}, (), b) for b in cm.BANDS}
            ccfg = {c: (tg.get(c) or {}).get("cfg", "NA") for c in C_OPTS}
            for ref in cm.RQ3_A1:
                for band in cm.BANDS:
                    cfg = (tg[ref].get(band) or {}).get("cfg", "NA")
                    a1_cps = o[band][(ref, band)]
                    add(key, rule, ref, cfg, band, "a1_cost_per_success_bdt", ref, "A1 pass " + band, a1_cps, "BDT/success")
                    for copt in C_OPTS:
                        c_cps = o[band][(copt, "full")]
                        add(key, rule, ref, cfg, band, "c_full_load_cost_per_success_bdt", copt, ccfg[copt], c_cps,
                            "BDT/success")
                        add(key, rule, ref, cfg, band, "breakeven_a1_multiplier", copt,
                            "C full-load cost per success / A1 cost per success (factor A1 must rise by for C to match)",
                            cm.breakeven_multiplier(c_cps, a1_cps), "x A1 price")
                        core = o[band][(copt, "core")]
                        parts = [core[k] for k in ("f_box", "f_site", "cap", "c_var", "pass_")] if core else []
                        if core is None or not a1_cps.ok or not all(p.ok for p in parts):
                            m = cm.V(None, set(a1_cps.miss).union(*[p.miss for p in parts]) if parts else {"code:no_config"},
                                     a1_cps.st)
                            add(key, rule, ref, cfg, band, "q_star_base_tasks_per_month", copt,
                                "first volume with C cost per success <= A1, step costs", m, "tasks/month")
                            continue
                        q, nox, kb = cm.crossover_with_steps(*[float(p.v) for p in parts], float(a1_cps.v))
                        st = a1_cps.st.union(*[p.st for p in parts])
                        qv = cm.V(float(q), (), st) if np.isfinite(q) else cm.V(None, ("code:no_crossover",), st)
                        add(key, rule, ref, cfg, band, "q_star_base_tasks_per_month", copt,
                            f"first volume with C cost per success <= A1, step costs"
                            + (f" ({int(kb)} boxes)" if np.isfinite(kb) else ""), qv, "tasks/month",
                            why="no_crossover" if bool(nox) else None)
            for copt, desc in (("C_base", "measured RTX 3080 Ti k=1 speed (profile throughput_scale applied)"),
                               ("C_low", "RTX 3080 Ti k=1 speed x throughput_scale (bandwidth-scaled, SCENARIO)")):
                core = o[band_main][(copt, "core")]
                add(key, rule, "n/a", "n/a", "n/a", "c_tasks_per_s_k1", copt, f"{ccfg[copt]}: {desc}",
                    (1.0 / core["s"]) if core else cm.na(cm.code("no_config")), "tasks/s")
                add(key, rule, "n/a", "n/a", "n/a", "c_pass_rate", copt, ccfg[copt],
                    core["pass_"] if core else cm.na(cm.code("no_config")), "share")
    return rows, a2, bF


def cost_curves(eng, keys, tgs, band, rule, flags, qmin=1e3, qmax=1e8, per_decade=24, kmax=5000):
    """Base cost per success vs volume: a log grid plus both sides of every box step of each C option (Q = k x cap and
    just above), so a polyline through the points draws the exact step costs. One row per volume (wide)."""
    rows = []
    grid = np.logspace(math.log10(qmin), math.log10(qmax), int(round(math.log10(qmax / qmin) * per_decade)) + 1)
    for key in keys:
        tg = tgs[key]
        o = cm.rq3_option_cps(eng, tg, {}, {}, (), band)
        a1 = {ref: o[(ref, band)] for ref in cm.RQ3_A1}
        cores = {c: o[(c, "core")] for c in C_OPTS}
        if not any(core and core["pass_"].ok for core in cores.values()):
            continue
        qs = set(float(q) for q in grid)
        for core in cores.values():
            if core and core["cap"].ok and float(core["cap"].v) > 0:
                cap = float(core["cap"].v)
                for k in range(1, kmax + 1):
                    if k * cap > qmax:
                        break
                    if k * cap >= qmin:
                        qs.update((k * cap, k * cap * (1 + 1e-6)))
        for q in sorted(q for q in qs if qmin <= q <= qmax):
            row = {"c_model_rule": rule[0], "think_basis": rule[1], "task": key[0], "subgroup": key[1], "language": key[2],
                   "c_quality_flag": flags.get(key, "NA"), "volume_q_per_month": f"{q:.10g}"}
            for ref in cm.RQ3_A1:
                row[f"cps_{ref}"] = cm.fmt(a1[ref])
            for c, core in cores.items():
                fin = cm.finish(core, cm.V(q)) if core else None
                row[f"cps_{c}"] = cm.fmt(fin["cps"]) if fin else "NA"
                row[f"boxes_{c}"] = cm.fmt(fin["boxes"]) if fin else "NA"
            rows.append(row)
    return rows


# --------------------------------------------------------------------------- summary
def _segments(win_row, vols, labels) -> str:
    out, start = [], 0
    for j in range(1, len(win_row) + 1):
        if j == len(win_row) or win_row[j] != win_row[start]:
            lab = labels[win_row[start]] if win_row[start] < len(OPTS) else "NA"
            out.append(f"{lab} ({vols[start]:.2g}-{vols[j - 1]:.2g})")
            start = j
    return "; ".join(out)


def _shares(store, rule, k):
    c = Counter()
    for dn in GRID_DRIVERS:
        s = store.get((rule, k, dn))
        if s is not None:
            c.update(s["win"].ravel().tolist())
    return c, (sum(c.values()) or 1)


def _premium(store, rule, k, j):
    sb = store[(rule, k, "base")]
    w, r = sb["win"][0, j], sb["win_res"][0, j]
    if w >= len(OPTS) or r >= len(OPTS):
        return None
    return float(sb["cps"][0, j, r] / sb["cps"][0, j, w])


def write_summary(path, keys, store, vols, be_rows, a2, bF, band, runtime, n_rows, cb, rules, flags, thr, u_cap):
    labels = [cm.RQ3_LABEL[o] for o in OPTS]
    lab = {o: cm.RQ3_LABEL[o] for o in OPTS}
    main = rules[0]                                                       # variants (c_model_rule, think_basis)
    sens = next((v for v in rules[1:] if v[1] == main[1]), None)          # C model rule sensitivity
    tsens = next((v for v in rules[1:] if v[0] == main[0]), None)         # think basis sensitivity
    NAV = ("n/a", "n/a")
    be, bdet = {}, {}
    for r in be_rows:
        kk = ((r["c_model_rule"], r["think_basis"]), r["task"], r["subgroup"], r["language"], r["a1_ref"], r["pass_band"],
              r["measure"], r["comparator"])
        be[kk], bdet[kk] = r["value"], r["comparator_detail"]
    ok_keys = [k for k in keys if (main, k, "base") in store and (store[(main, k, "base")]["win"] < len(OPTS)).any()]
    na_keys = [k for k in keys if k not in ok_keys]

    def kl(k):
        return cm._kl(*k) + (" †" if flags.get(k) == "quality_limited" else "")

    def bv(rule, k, ref, b, m, comp, digits=3):
        v = be.get((tuple(rule), *k, ref, b, m, comp), "NA")
        return v if v in ("NA", "n/a") else f"{float(v):.{digits}g}"

    cpass = {k: be.get((main, *k, "n/a", "n/a", "c_pass_rate", "C_base"), "NA") for k in keys}
    flagged = [f"{cm._kl(*k)} {float(cpass[k]):.2f}" for k in ok_keys if flags.get(k) == "quality_limited"
               and cpass[k] not in ("NA", "n/a")]
    # keys whose C model or A1 band_low pass changes when thinking runs are allowed
    tchg = []
    if tsens:
        for k in ok_keys:
            cm_ = bdet.get((main, *k, "n/a", "n/a", "c_pass_rate", "C_base"))
            ct_ = bdet.get((tsens, *k, "n/a", "n/a", "c_pass_rate", "C_base"))
            a_m = be.get((main, *k, "A1_cheapest", band, "a1_cost_per_success_bdt", "A1_cheapest"))
            a_t = be.get((tsens, *k, "A1_cheapest", band, "a1_cost_per_success_bdt", "A1_cheapest"))
            if cm_ != ct_ or a_m != a_t:
                tchg.append(k)

    def cpas(rule, k):
        v = be.get((rule, *k, "n/a", "n/a", "c_pass_rate", "C_base"), "NA")
        return f"{cm.short_cfg(bdet.get((rule, *k, 'n/a', 'n/a', 'c_pass_rate', 'C_base'), 'NA'))} " \
               f"({'NA' if v in ('NA', 'n/a') else f'{float(v):.3g}'})"
    L = ["# Feasibility maps (RQ3), 2 Nov 2026", "",
         f"Written by `feasibility_maps.py` on {datetime.now().strftime('%Y-%m-%d %H:%M')} ({runtime:.0f} s; {n_rows} grid "
         "rows). Deterministic grids on the cost engine: volume Q (26 log-spaced points, 1e3-1e8 tasks/month) x one driver "
         "at a time (FX, gamma, energy = tariff multiplier x alpha x diesel, capex multiplier, A1 price multiplier); every "
         f"other input at base (Track 1 + 2-Nov-2026 web inputs; C on tariff `{cb['cat']}`). Cell = cheapest cost per "
         f"successful task at equal quality: A1 pass = {band} (best local pass rate) and, under the main C rule "
         f"`{main[0]}`, each C box runs the model with the best pass rate for the key (ties -> lower cost per success), so "
         f"both sides have the same pass rate. Sensitivity `{sens[0] if sens else 'NA'}` (cheapest C model per success) is "
         "in the CSVs (column c_model_rule) and in one line per section. All costs BDT. Tables: "
         "`results/feasibility_map_grid.csv`, `results/feasibility_breakeven.csv`, `results/feasibility_cost_curves.csv`; "
         "figures: `make_rq3_figures.py`.", "",
         f"**Think basis, main `{main[1]}`:** the C model choice and the A1 band_low pass use thinking-off runs only, "
         "because A1 is billed without thinking tokens in the base case (crediting thinking-on quality would mix bases)."
         + (f" Sensitivity `{tsens[1]}` (thinking runs allowed; column think_basis) changes {len(tchg)} key(s): "
            + "; ".join(f"{cm._kl(*k)}: C base {cpas(main, k)} -> {cpas(tsens, k)}" for k in tchg) + "."
            if tsens else ""), "",
         f"**† c_quality_flag = quality_limited**: best local pass rate below {cm.fmt(thr)} (ASSUMPTION, reporting threshold "
         "only; nothing is excluded): " + (", ".join(flagged) or "none") + ".", ""]
    if na_keys:
        L += [f"{', '.join(cm._kl(*k) for k in na_keys)}: NA (no item pass rule, so no cost per success; one NA row each).",
              ""]
    # 1. winners
    L += [f"## 1. Which option wins where (C rule {main[0]}, {main[1]})", "",
          "Base column: winner by volume range at base. Share columns: cells won over all driver grids (FX, gamma, energy, "
          "capex, A1 price).", "",
          "| Key | Winner at base (tasks/month) | " + " | ".join(labels) + " |", "|---|---|" + "---|" * len(OPTS)]
    for k in ok_keys:
        c, tot = _shares(store, main, k)
        L.append(f"| {kl(k)} | {_segments(store[(main, k, 'base')]['win'][0], vols, labels)} | "
                 + " | ".join(f"{100.0 * c.get(i, 0) / tot:.0f}%" for i in range(len(OPTS))) + " |")
    bls_wins = sum(_shares(store, r_, k)[0].get(OPTS.index("A1_bls"), 0) for r_ in rules for k in ok_keys)
    L.append(f"\nA1-big-lab-small wins {bls_wins} cells under any variant (it is never cheaper than A1-cheapest at equal "
             "pass rate).")
    for sv, lbl in ((sens, sens[0] if sens else ""), (tsens, tsens[1] if tsens else "")):
        if sv:
            cm_ = sum(_shares(store, main, k)[0].get(OPTS.index(o), 0) for k in ok_keys for o in C_OPTS)
            cs_ = sum(_shares(store, sv, k)[0].get(OPTS.index(o), 0) for k in ok_keys for o in C_OPTS)
            tot_ = sum(_shares(store, main, k)[1] for k in ok_keys)
            L.append(f"Sensitivity `{lbl}`: a C box wins {100.0 * cs_ / tot_:.1f}% of all grid cells (main "
                     f"{100.0 * cm_ / tot_:.1f}%).")
    # 2. break-even
    L += ["", f"## 2. Break-even A1 multiplier (C full-load cost per success / A1 cost per success, A1 pass {band}, C rule "
          f"{main[0]}, {main[1]})", "",
          "The factor by which A1 would have to rise for the C box at full load to match it (below 1: C at full load is "
          "already cheaper). Q* = first volume at which C base box <= A1 at base (step costs). band_high values are in the "
          "CSV.", "",
          "| Key | C base vs A1-cheapest | C low-cost vs A1-cheapest | C base vs A1-big-lab-small | C low-cost vs "
          "A1-big-lab-small | Q* C base vs A1-cheapest | Q* C base vs A1-big-lab-small |", "|---|---|---|---|---|---|---|"]

    def qs(rule, k, ref):
        v = be.get((rule, *k, ref, band, "q_star_base_tasks_per_month", "C_base"), "NA")
        if v in ("NA", "n/a"):
            r = next((x for x in be_rows if (x["c_model_rule"], x["think_basis"]) == tuple(rule)
                      and (x["task"], x["subgroup"], x["language"]) == k
                      and x["a1_ref"] == ref and x["pass_band"] == band and x["measure"] == "q_star_base_tasks_per_month"
                      and x["comparator"] == "C_base"), None)
            return "none" if r and r["missing"] == "no_crossover" else "NA"
        return f"{float(v):.3g}"
    for k in ok_keys:
        L.append(f"| {kl(k)} | " + " | ".join(bv(main, k, ref, band, "breakeven_a1_multiplier", c)
                                               for ref in cm.RQ3_A1 for c in C_OPTS)
                 + f" | {qs(main, k, 'A1_cheapest')} | {qs(main, k, 'A1_bls')} |")
    if sens:
        def med(rule):
            v = [float(bv(rule, k, "A1_cheapest", band, "breakeven_a1_multiplier", "C_base", 12)) for k in ok_keys
                 if bv(rule, k, "A1_cheapest", band, "breakeven_a1_multiplier", "C_base") not in ("NA", "n/a")]
            return float(np.median(v)) if v else float("nan")
        L.append(f"\nSensitivity `{sens[0]}`: median break-even multiplier, C base vs A1-cheapest, {med(sens):.3g} (main "
                 f"{med(main):.3g}).")
    if tsens and tchg:
        L.append(f"Sensitivity `{tsens[1]}` (C base vs A1-cheapest / vs A1-big-lab-small): "
                 + "; ".join(f"{cm._kl(*k)} {bv(tsens, k, 'A1_cheapest', band, 'breakeven_a1_multiplier', 'C_base')} / "
                             f"{bv(tsens, k, 'A1_bls', band, 'breakeven_a1_multiplier', 'C_base')} (main "
                             f"{bv(main, k, 'A1_cheapest', band, 'breakeven_a1_multiplier', 'C_base')} / "
                             f"{bv(main, k, 'A1_bls', band, 'breakeven_a1_multiplier', 'C_base')})" for k in tchg) + ".")
    # 3. throughput
    fams = list(a2)
    bp = list(bF)
    L += ["", "## 3. Required throughput to match A1 (tasks/s) vs C throughput", "",
          "B: F_B / (A1 cost per task x 3600 x 730 x u_cap), F_B = fixed cost without energy (lower bound; "
          + ", ".join(f"{p} {cm.fmt(bF[p])} BDT/month" for p in bp) + "). **A2 rented 24/7** (shown): price per GPU-hour x "
          f"gamma x FX / (A1 cost per task x 3600 x u_cap {cm.fmt(u_cap)}): you pay for 730 h and do useful work in u_cap "
          "of them, as for B. **A2 on-demand matched to load** (lower bound, in the CSV) = the 24/7 value x u_cap. A2 "
          "prices (choices accepted by the lead 2-Nov-2026): the cheapest region-specific on-demand row per GPU family, "
          "price per GPU-hour = row price / GPUs per server (A100 and H100 rows are 8-GPU servers), the RTX PRO 6000 "
          "quarter-GPU slice excluded: " + "; ".join(f"{f} = {a2[f]['detail']} ({cm.fmt(a2[f]['od'])} USD/GPU-h)"
                                                      for f in fams)
          + f". C: k=1 tasks/s of the C base box model under the main rule (measured RTX 3080 Ti speed). A1 cost per task "
          "does not depend on the pass band.", ""]
    for ref in cm.RQ3_A1:
        L += [f"**vs {lab[ref]}**", "", "| Key | A1 BDT/task | " + " | ".join(f"B {p.replace('B_rtxpro6000_', '')}" for p in bp)
              + " | " + " | ".join(f"A2 {f} 24/7" for f in fams) + " | C base k=1 |",
              "|---|---|" + "---|" * (len(bp) + len(fams) + 1)]
        for k in ok_keys:
            cells = [bv(NAV, k, ref, "n/a", "a1_cost_per_task_bdt", ref)]
            cells += [bv(NAV, k, ref, "n/a", "b_required_tasks_per_s_lower_bound", p) for p in bp]
            cells += [bv(NAV, k, ref, "n/a", "a2_required_tasks_per_s_rented_24_7", f"A2 {f}") for f in fams]
            cells += [bv(main, k, "n/a", "n/a", "c_tasks_per_s_k1", "C_base")]
            L.append(f"| {kl(k)} | " + " | ".join(cells) + " |")
        L.append("")
    if sens:
        def med_tps(rule):
            v = [float(bv(rule, k, "n/a", "n/a", "c_tasks_per_s_k1", "C_base", 12)) for k in ok_keys
                 if bv(rule, k, "n/a", "n/a", "c_tasks_per_s_k1", "C_base") not in ("NA", "n/a")]
            return float(np.median(v)) if v else float("nan")
        L += [f"Sensitivity `{sens[0]}`: median C base k=1 throughput {med_tps(sens):.3g} tasks/s (main "
              f"{med_tps(main):.3g}); B and A2 requirements do not depend on the C rule or the think basis.", ""]
    # 4. residency
    vv = np.asarray(vols)
    j5, j7 = int(np.argmin(np.abs(np.log10(vv) - 5))), int(np.argmin(np.abs(np.log10(vv) - 7)))
    L += [f"## 4. Where data residency flips the answer (C rule {main[0]}, {main[1]})", "",
          "Residency-constrained cell = cheapest C option (A1 / A2 excluded). Flipped = unconstrained winner is an A1 "
          "API. Premium = residency winner / unconstrained winner cost per success at base, equal quality.", "",
          "| Key | Flipped cells (all grids) | Residency winner at base (tasks/month) | Premium at 1e5 | Premium at 1e7 |",
          "|---|---|---|---|---|"]
    for k in ok_keys:
        fl = tot = 0
        for dn in GRID_DRIVERS:
            s = store.get((main, k, dn))
            if s is None:
                continue
            fl += int((np.isin(s["win"], [OPTS.index(r) for r in cm.RQ3_A1]) & (s["win_res"] < len(OPTS))).sum())
            tot += s["win"].size
        p5, p7 = _premium(store, main, k, j5), _premium(store, main, k, j7)
        L.append(f"| {kl(k)} | {100.0 * fl / max(tot, 1):.0f}% | "
                 f"{_segments(store[(main, k, 'base')]['win_res'][0], vols, labels)} | "
                 f"{f'{p5:.3g}x' if p5 else 'NA'} | {f'{p7:.3g}x' if p7 else 'NA'} |")
    if sens:
        def medp(rule, j):
            v = [p for p in (_premium(store, rule, k, j) for k in ok_keys) if p]
            return float(np.median(v)) if v else float("nan")
        L.append(f"\nSensitivity `{sens[0]}`: median premium {medp(sens, j5):.3g}x at 1e5 and {medp(sens, j7):.3g}x at 1e7 "
                 f"(main {medp(main, j5):.3g}x and {medp(main, j7):.3g}x).")
    if tsens and tchg:
        def pfmt(p):
            return f"{p:.3g}x" if p else "NA"
        L.append(f"Sensitivity `{tsens[1]}` (premium at 1e5 / 1e7): "
                 + "; ".join(f"{cm._kl(*k)} {pfmt(_premium(store, tsens, k, j5))} / {pfmt(_premium(store, tsens, k, j7))} "
                             f"(main {pfmt(_premium(store, main, k, j5))} / {pfmt(_premium(store, main, k, j7))})"
                             for k in tchg) + ".")
    path.write_text("\n".join(L) + "\n", encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.parse_args(argv)
    t0 = time.time()
    ctx, g, treg, items, eng = cm.build_engine(ROOT)
    rs = cm.rq3_settings(ctx)
    by_rule, flags = cm.rq3_rules_and_targets(eng, items, rs)
    rules = rs["variants"]          # (c_model_rule, think_basis), main first
    cb, keys, _ = by_rule[rules[0]]
    if not keys:
        raise SystemExit("headline tariff category or C profile not found (cost_inputs_4opt.yaml headline block)")
    band = rs["a1_pass_band"][0] or "band_low"
    vg, vst, _ = rs["grid"].get("volume_log10", (None, "OPEN", ""))
    if not vg:
        raise SystemExit("rq3.feasibility_grid.volume_log10 is null")
    vols = [float(q) for q in np.logspace(float(vg["min"]), float(vg["max"]), int(vg["points"]))]
    drivers = build_drivers(g, rs, cb)
    rows, store, curves = [], {}, []
    for rule in rules:
        rows += grid_rows(eng, keys, by_rule[rule][2], drivers, vols, band, vst, rule, flags, store)
        curves += cost_curves(eng, keys, by_rule[rule][2], band, rule, flags)
    be, a2, bF = breakeven_rows(eng, items, rs, cb, keys, by_rule, flags, band)
    res = ctx.results
    pd.DataFrame(rows).to_csv(res / "feasibility_map_grid.csv", index=False, na_rep="NA")
    pd.DataFrame(be).to_csv(res / "feasibility_breakeven.csv", index=False, na_rep="NA")
    pd.DataFrame(curves).to_csv(res / "feasibility_cost_curves.csv", index=False, na_rep="NA")
    runtime = time.time() - t0
    write_summary(res / f"feasibility_summary_{datetime.now().strftime('%Y-%m-%d')}.md", keys, store, vols, be, a2, bF,
                  band, runtime, len(rows), cb, rules, flags, rs["c_quality_flag_threshold"][0], g["u_cap"])
    print(f"[feasibility] keys={len(keys)} variants={','.join('/'.join(v) for v in rules)} grid_rows={len(rows)} "
          f"breakeven_rows={len(be)} "
          f"curve_rows={len(curves)} ({runtime:.1f} s) -> {res}")


if __name__ == "__main__":
    main()

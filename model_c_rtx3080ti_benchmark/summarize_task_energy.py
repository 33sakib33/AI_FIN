"""Summarise results/energy_batch/: joules per task and the monthly electricity of this PC.

  python summarize_task_energy.py

Reads only results/energy_batch/ (measure_task_energy.py), economics_scenarios.yaml and results/four_option_costs.csv
(pass rates and the fitted energy, for comparison). Calls no model. Writes
  results/energy_batch/task_energy_summary.csv   model x task x language: joules per task, seconds, spec bound
  results/energy_batch/electricity_summary.csv   monthly kWh and bill per scenario and volume
  results/energy_batch/energy_token_cost_by_task.md   the report: GPU and whole-PC electricity, per-task tokens, joules and
                                                      money for normal tasks and estimated agentic loops

GPU and CPU package energy are measured. REST_W and PSU_EFF are ASSUMPTIONS until a wall meter replaces them. Back-to-back
and single-task energy are measured; energy at spacings between those two ends is INTERPOLATED (see net_at_volume).
Agentic rows are ESTIMATES (AGENT_X x the measured normal task): no agent loop has been run on this machine.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results" / "energy_batch"
SPEC_W = 350.0                # RTX 3080 Ti board power (config.yaml hardware.tdp_w; run_manifest power limit)
SECONDS_PER_MONTH = 730 * 3600
USE_CAP = 0.70                # economics_scenarios.yaml utilization_cap
REST_W = (20.0, 60.0)         # ASSUMPTION: RAM, motherboard, SSD, fans = project host estimate 60-100 W less the measured CPU
PSU_EFF = (0.90, 0.85)        # ASSUMPTION: 90% from mc_distributions.yaml; lower at light load
VOLUMES = (0, 10_000, 100_000, 1_000_000)
# ESTIMATE: tokens relative to a chat, Anthropic "How we built our multi-agent research system" (their data, not measured here)
AGENT_X = {"Normal": 1, "Single agent (x4)": 4, "Multi-agent (x15)": 15}
TASK_NAMES = {"t1": "T1 reading", "t2": "T2 knowledge MCQ", "t3": "T3 summaries", "t4b": "T4b printed OCR", "t5": "T5 receipts",
              "t6b": "T6b fabric faults", "t7": "T7 handwriting", "t8": "T8 forms", "t9": "T9 bank intents", "t10": "T10 sentiment",
              "t11": "T11 legal exam", "t12": "T12 translation", "t13": "T13 BD knowledge"}
MODEL_NAMES = {"gemma4_e4b": "Gemma 4 E4B", "gemma4_12b": "Gemma 4 12B", "lfm3_1p7b": "LFM3 1.7B", "lfm3_vl_2b": "LFM3-VL 2B",
               "qwen3p5_4b": "Qwen3.5 4B", "qwen3p5_9b": "Qwen3.5 9B", "glm_ocr": "GLM-OCR"}


def cell_table() -> pd.DataFrame:
    b = pd.read_csv(OUT / "batches.csv")
    b["gpu_j_task"] = b.gpu_j / b.n_requests
    b["cpu_j_task"] = b.cpu_j / b.n_requests
    b["s_task"] = b.seconds / b.n_requests
    b["gpu_w"] = b.gpu_j / b.seconds
    b["t_out_task"] = b.t_out_sum / (b.n_requests - b.n_errors)
    b["t_in_task"] = b.t_in_sum / (b.n_requests - b.n_errors)
    keys = ["model", "task", "language"]
    t = b.groupby(keys).agg(n_batches=("round", "size"), n_requests=("n_requests", "sum"), n_errors=("n_errors", "sum"),
                            gpu_j_task=("gpu_j_task", "median"), gpu_j_min=("gpu_j_task", "min"), gpu_j_max=("gpu_j_task", "max"),
                            cpu_j_task=("cpu_j_task", "median"), s_task=("s_task", "median"), gpu_w=("gpu_w", "median"),
                            t_out_task=("t_out_task", "median"), t_in_task=("t_in_task", "median")).reset_index()
    i = pd.read_csv(OUT / "idle.csv")
    i["gpu_w"] = i.gpu_j / i.seconds
    i["cpu_w"] = i.cpu_j / i.seconds
    loaded = i[i.kind == "model_loaded"].groupby("model")[["gpu_w", "cpu_w"]].median()
    t["gpu_idle_w"] = t.model.map(loaded.gpu_w)
    t["cpu_idle_w"] = t.model.map(loaded.cpu_w)
    t["gpu_net_j"] = t.gpu_j_task - t.gpu_idle_w * t.s_task
    t["cpu_net_j"] = t.cpu_j_task - t.cpu_idle_w * t.s_task
    t["spec_bound_j"] = SPEC_W * t.s_task
    t["spec_over_measured"] = t.spec_bound_j / t.gpu_j_task
    return t


def tail_level() -> tuple[float, float]:
    """GPU watts held just after a reply and just before the request, from the --tail trace."""
    tr = pd.read_csv(OUT / "tail_trace.csv")
    hold, base = [], []
    for _, g in tr.groupby("rep"):
        t1 = g[g.phase == "after"].t.min()
        hold.append(g[(g.t > t1 + 0.5) & (g.t < t1 + 4)].power_w.median())
        base.append(g[g.phase == "before"].power_w.mean())
    return float(np.mean(hold)), float(np.mean(base))


def isolated_table() -> pd.DataFrame:
    i = pd.read_csv(OUT / "isolated.csv")
    keys = ["model", "task", "language"]
    t = i.pivot_table(index=keys, columns="kind", values=["gpu_j", "cpu_j"], aggfunc="mean")
    return pd.DataFrame({"gpu_iso_j": t["gpu_j"]["task"] - t["gpu_j"]["empty"], "cpu_iso_j": t["cpu_j"]["task"] - t["cpu_j"]["empty"]}).reset_index()


def net_at_volume(q: float, r, hold_extra_w: float, k: int = 1) -> tuple[float, float, str]:
    """Net GPU and CPU joules per task at q tasks a month, evenly spaced. Measured at the two ends: back-to-back and alone
    (15 s windows). Between them the GPU holds its raised power through each gap until the single-task excess is used up.
    k > 1 is an estimated agentic loop: k times the task's work, steps run back-to-back, one raised-power tail per loop."""
    gap = SECONDS_PER_MONTH / q
    free = max(gap - k * r.s_task, 0.0)
    span = max(r.gpu_iso_j - r.gpu_net_j, 0.0)
    extra = min(span, hold_extra_w * free)
    f = extra / span if span else 0.0
    return k * r.gpu_net_j + extra, k * r.cpu_net_j + f * (r.cpu_iso_j - r.cpu_net_j), "measured_alone" if f >= 1 else "interpolated"


def bill_table(t: pd.DataFrame, hold_extra_w: float, tariff: float) -> pd.DataFrame:
    rows = []
    for _, r in t.merge(isolated_table(), on=["model", "task", "language"]).iterrows():
        q_cap = SECONDS_PER_MONTH * USE_CAP / r.s_task
        for q in list(VOLUMES) + [q_cap]:
            g, c, basis = net_at_volume(q, r, hold_extra_w) if q else (0.0, 0.0, "idle_only")
            idle = r.gpu_idle_w + r.cpu_idle_w
            task_kwh = q * (g + c) / 3.6e6
            row = {"model": r.model, "task": r.task, "language": r.language, "tasks_per_month": round(q), "at_use_cap": q == q_cap,
                   "basis": basis, "gpu_net_j": g, "cpu_net_j": c, "measured_idle_kwh": idle * 730 / 1000, "measured_task_kwh": task_kwh,
                   "measured_kwh": idle * 730 / 1000 + task_kwh}
            for name, rest, eff in (("low", REST_W[0], PSU_EFF[0]), ("high", REST_W[1], PSU_EFF[1])):
                kwh = ((idle + rest) * 730 / 1000 + task_kwh) / eff
                row[f"pc_kwh_{name}"] = kwh
                row[f"bill_bdt_{name}"] = kwh * tariff
                row[f"bdt_per_task_{name}"] = kwh * tariff / q if q else np.nan
            rows.append(row)
    return pd.DataFrame(rows)


def md_table(headers: list[str], rows: list[list]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    return "\n".join(lines + ["| " + " | ".join(str(x) for x in r) + " |" for r in rows])


def n0(x) -> str:
    return f"{x:,.0f}"


def n1(x) -> str:
    return f"{x:,.1f}"


def tk(x) -> str:
    return f"{x:.6f}"


def wall_j(r) -> tuple[float, float]:
    """Whole-PC joules for a task's run time: (GPU + CPU + rest of PC for those seconds) / PSU efficiency. Partly ASSUMED."""
    return ((r.gpu_j_task + r.cpu_j_task + REST_W[0] * r.s_task) / PSU_EFF[0],
            (r.gpu_j_task + r.cpu_j_task + REST_W[1] * r.s_task) / PSU_EFF[1])


def sorted_cells(t: pd.DataFrame) -> pd.DataFrame:
    order = {k: i for i, k in enumerate(TASK_NAMES)}
    models = {k: i for i, k in enumerate(MODEL_NAMES)}
    return t.assign(_t=t.task.map(order), _m=t.model.map(models)).sort_values(["_t", "_m", "language"])


def monthly_rows(t: pd.DataFrame, hold_extra_w: float, tariff: float) -> list[list]:
    rows = []
    for _, r in sorted_cells(t.merge(isolated_table(), on=["model", "task", "language"])).iterrows():
        name = f"{MODEL_NAMES[r.model]}, {TASK_NAMES[r.task]} ({r.language})"
        for mode, k in AGENT_X.items():
            q_cap = SECONDS_PER_MONTH * USE_CAP / (k * r.s_task)
            for q in list(VOLUMES) + [q_cap]:
                if q == 0 and k > 1:
                    continue  # an idle PC costs the same whatever it would run
                label = f"{n0(q)} (70% busy)" if q == q_cap else n0(q)
                if q > q_cap:
                    rows.append([name, mode, label, "more than one PC at 70% busy", "", "", "", ""])
                    continue
                g, c, _ = net_at_volume(q, r, hold_extra_w, k) if q else (0.0, 0.0, "")
                gpu_kwh = r.gpu_idle_w * 730 / 1000 + q * g / 3.6e6
                task_kwh = q * (g + c) / 3.6e6
                lo = ((r.gpu_idle_w + r.cpu_idle_w + REST_W[0]) * 730 / 1000 + task_kwh) / PSU_EFF[0]
                hi = ((r.gpu_idle_w + r.cpu_idle_w + REST_W[1]) * 730 / 1000 + task_kwh) / PSU_EFF[1]
                per = f"{lo * tariff / q:.5f}–{hi * tariff / q:.5f}" if q else "–"
                rows.append([name, mode, label, n1(gpu_kwh), n1((r.gpu_idle_w + r.cpu_idle_w) * 730 / 1000 + task_kwh),
                             f"{n0(lo)}–{n0(hi)}", f"{n0(lo * tariff)}–{n0(hi * tariff)}", per])
    return rows


def isolated_rows(t: pd.DataFrame, tariff: float) -> list[list]:
    rows = []
    for _, r in sorted_cells(t.merge(isolated_table(), on=["model", "task", "language"])).iterrows():
        for mode, k in AGENT_X.items():
            gpu = k * r.gpu_net_j + max(r.gpu_iso_j - r.gpu_net_j, 0.0)
            cpu = k * r.cpu_net_j + (r.cpu_iso_j - r.cpu_net_j)
            lo, hi = (gpu + cpu) / PSU_EFF[0], (gpu + cpu) / PSU_EFF[1]
            rows.append([f"{MODEL_NAMES[r.model]}, {TASK_NAMES[r.task]} ({r.language})", mode, n0(k * (r.t_in_task + r.t_out_task)), n0(gpu), n0(cpu),
                         f"{n0(lo)}–{n0(hi)}", tk(gpu / 3.6e6 * tariff), f"{tk(lo / 3.6e6 * tariff)}–{tk(hi / 3.6e6 * tariff)}"])
    return rows


def write_report(t: pd.DataFrame, hold: float, base: float, tariff: float) -> None:
    b = pd.read_csv(OUT / "batches.csv")
    b["gw"], b["cw"] = b.gpu_j / b.seconds, b.cpu_j / b.seconds
    i = pd.read_csv(OUT / "idle.csv")
    i["gw"], i["cw"] = i.gpu_j / i.seconds, i.cpu_j / i.seconds
    start = i[i.kind == "pc_on_start"].iloc[0]
    loaded = i[i.kind == "model_loaded"]
    g_idle, c_idle = loaded.gw.median(), loaded.cw.median()
    g_load, c_load = b.gw.median(), b.cw.median()
    idle_lo, idle_hi = (g_idle + c_idle + REST_W[0]) / PSU_EFF[0], (g_idle + c_idle + REST_W[1]) / PSU_EFF[1]
    load_lo, load_hi = (g_load + c_load + REST_W[0]) / PSU_EFF[0], (g_load + c_load + REST_W[1]) / PSU_EFF[1]
    month = lambda w: n1(w * 730 / 1000)  # noqa: E731
    two = b.assign(j=b.gpu_j / b.n_requests).pivot_table(index=["model", "task", "language"], columns="round", values="j")
    agree = ""
    if 1 in two:
        two = two.dropna()
        ratio = two[1] / two[0]
        agree = f" Where two batches exist ({len(two)} combinations), they differ by {abs(ratio - 1).max() * 100:.0f}% at most."
    done = len(b)
    planned = 327
    bad = t[t.n_errors > 0]
    fails = ", ".join(f"{MODEL_NAMES[r.model]} {TASK_NAMES[r.task]} ({r.language}): {int(r.n_errors)}" for _, r in bad.iterrows())
    per_model = b.groupby("model").agg(gw=("gw", "median"), cw=("cw", "median"), peak=("gpu_w_peak", "max"), temp=("gpu_temp_max", "max"))
    idle_model = loaded.groupby("model")[["gw", "cw"]].median()
    cells = sorted_cells(t)

    normal = []
    for _, r in cells.iterrows():
        lo, hi = wall_j(r)
        normal.append([TASK_NAMES[r.task], MODEL_NAMES[r.model], r.language, n0(r.t_in_task), n0(r.t_out_task), n0(r.t_in_task + r.t_out_task), f"{r.s_task:.3f}",
                       n0(r.gpu_w), n1(r.gpu_j_task), n1(r.cpu_j_task), f"{n0(lo)}–{n0(hi)}", tk(r.gpu_j_task / 3.6e6 * tariff),
                       f"{tk(lo / 3.6e6 * tariff)}–{tk(hi / 3.6e6 * tariff)}", int(r.n_batches)])
    agent = []
    for _, r in cells.iterrows():
        lo, hi = wall_j(r)
        row = [TASK_NAMES[r.task], MODEL_NAMES[r.model], r.language]
        for k in (4, 15):
            row += [n0(k * (r.t_in_task + r.t_out_task)), n0(k * r.gpu_j_task), f"{n0(k * lo)}–{n0(k * hi)}", f"{tk(k * lo / 3.6e6 * tariff)}–{tk(k * hi / 3.6e6 * tariff)}"]
        agent.append(row)

    text = f"""# Energy, Tokens and Electricity Cost per Task

Generated by `summarize_task_energy.py` from `results/energy_batch/`. Measured 6 Nov 2026.

**Machine:** RTX 3080 Ti (350 W power limit), Ryzen 9 5950X, 64 GB RAM, Ollama 0.40.13, thinking off.

## Read this first

- **Status: the run is incomplete.** {done} of {planned} planned batches finished. Every model, task and language combination was measured at least once.{agree} Values are the median of the batches available.
- **Agentic loops were not measured.** No agent loop has been run on this PC. Those rows are the measured normal task × 4 (single agent) or × 15 (multi-agent), using [Anthropic's reported token multipliers](https://www.anthropic.com/engineering/multi-agent-research-system). Treat them as planning estimates.
- **Money means electricity only,** at Tk {tariff}/kWh (commercial LT-E), before VAT. It excludes air conditioning, backup power, hardware, maintenance and staff.

| Item | Status |
|---|---|
| GPU joules and watts | Measured (NVML counter read at batch ends). Not checked against an external meter |
| CPU joules and watts | Measured (Windows Energy Meter, RAPL package). Not checked against an external meter |
| Tokens and seconds per task | Measured |
| RAM, motherboard, SSD, fans | **Assumed {n0(REST_W[0])}–{n0(REST_W[1])} W** |
| Power-supply efficiency | **Assumed {PSU_EFF[1] * 100:.0f}–{PSU_EFF[0] * 100:.0f}%** |
| Whole PC figures | Measured GPU and CPU plus the two assumptions above. A wall meter would replace them |
| Agentic loops | **Estimated** from published multipliers |
| 1 million tasks a month | **Interpolated** between back-to-back and single-task measurements |

## 1. GPU electricity

| GPU state | Watts | kWh if held for a 730 h month |
|---|---|---|
| PC on, no model loaded | {n1(start.gw)} | {month(start.gw)} |
| PC on, model loaded, no work (median) | {n1(g_idle)} | {month(g_idle)} |
| For about 5 s after each reply (median) | {n1(hold)} | not applicable |
| Running tasks back-to-back (median across batches) | {n0(g_load)} | {month(g_load)} |
| Lowest and highest batch average | {n0(b.gw.min())}–{n0(b.gw.max())} | not applicable |
| Highest sampled reading | {n1(b.gpu_w_peak.max())} | not applicable |
| Power limit (spec) | {n0(SPEC_W)} | {month(SPEC_W)} |

Across all combinations, spec watts × measured task time overstates GPU joules by a median of {(t.spec_over_measured.median() - 1) * 100:.0f}%. Task time differs between GPUs, so these joules can't be scaled to another GPU by its wattage alone.

{md_table(["Model", "Idle, model loaded (W)", "GPU under load (W)", "CPU under load (W)", "Peak GPU (W)", "Max GPU temp (°C)"], [[MODEL_NAMES[m], n1(idle_model.gw[m]), n0(r.gw), n0(r.cw), n0(r.peak), n0(r.temp)] for m, r in per_model.iterrows()])}

## 2. Whole machine electricity

| Machine state | GPU (W, measured) | CPU (W, measured) | Whole PC at the wall (W, partly assumed) | kWh for a 730 h month |
|---|---|---|---|---|
| On, model loaded, no work | {n1(g_idle)} | {n1(c_idle)} | {n0(idle_lo)}–{n0(idle_hi)} | {n0(idle_lo * 0.73)}–{n0(idle_hi * 0.73)} |
| Running tasks back-to-back | {n0(g_load)} | {n0(c_load)} | {n0(load_lo)}–{n0(load_hi)} | {n0(load_lo * 0.73)}–{n0(load_hi * 0.73)} |

Whole PC watts = (GPU + CPU + rest of PC) ÷ power-supply efficiency. The CPU idle reading includes other programs that were open at the time, so a dedicated machine may draw less. The monitor is not included.

## 3. Monthly electricity and bill

These figures assume the PC is on for all 730 hours. "GPU + CPU" is measured or scaled from measurements, with nothing assumed for the rest of the PC. Agentic rows are estimates and assume tools answer instantly: each second a loop waits on a tool below about 5 s adds roughly {n0(hold - base)} J of GPU energy, and that is not included. Idle here uses each model's own reading, so it differs slightly from the overall median in Section 2.

{md_table(["Example", "Type", "Tasks a month", "GPU kWh", "GPU + CPU kWh", "Whole PC kWh", "Bill (Tk)", "Tk per task"], monthly_rows(t, hold - base, tariff))}

## 4. Normal tasks, per task (measured, run back-to-back)

Each joule figure covers the task's own run time, including baseline draw during those seconds. It excludes idle time between tasks and the raised power after a reply, so use Section 6 for tasks spaced apart. Whole PC columns are partly assumed.

{md_table(["Task", "Model", "Language", "Tokens in", "Tokens out", "Tokens total", "Seconds", "GPU W", "GPU J", "CPU J", "Whole PC J", "Tk, GPU only", "Tk, whole PC", "Batches"], normal)}

Language codes: `en` English, `bn` Bangla, `bn_latn` and `bl` Bangla in Latin script, `en2bn` and `bn2en` translation direction.

## 5. Agentic loops, per task (estimated, not measured)

Tokens and joules are Section 4 × 4 and × 15. This assumes energy scales with tokens and steps run back-to-back. It could overstate energy, because Ollama can reuse context it already holds instead of reprocessing it. It could understate energy, because tool waits are left out. Multipliers come from another workload, and many of these tasks, such as T9 and T10, wouldn't normally need an agent. For very short tasks the token figures are probably too low: T10 × 15 gives about 1,200 tokens, while one tool server's definitions alone can take about [1,860 tokens per call](https://policylayer.com/glossary/mcp-token-cost) (median, registry data, not peer-reviewed).

{md_table(["Task", "Model", "Language", "Agent tokens", "Agent GPU J", "Agent whole PC J", "Agent Tk, whole PC", "Multi-agent tokens", "Multi-agent GPU J", "Multi-agent whole PC J", "Multi-agent Tk, whole PC"], agent)}

## 6. One task at a time (energy above idle)

Normal rows are measured: 15-second windows with one request, compared with paired empty windows. Agentic rows are estimates: the back-to-back part × 4 or × 15, plus one raised-power period per loop. Whole PC columns assume the efficiency range above, with no change in the rest of the PC.

{md_table(["Example", "Type", "Tokens", "GPU J", "CPU J", "Whole PC J", "Tk, GPU only", "Tk, whole PC"], isolated_rows(t, tariff))}

## 7. Method and limits

- **Batches:** each batch runs whole passes over a task's items for at least 30 s. The GPU counter is read only at the two ends, because it updates every 100 ms and frequent reading loses energy. Reading it around each request undercounted short tasks by up to about 23%.
- **Prompts:** these match the task run in images, `num_ctx` and `num_predict`. Token counts match the original run (median ratio 1.000).
- **Failures:** {int(t.n_errors.sum())} of {n0(t.n_requests.sum())} requests failed. {fails}. Their energy is included, and the cause has not been examined.
- **Left out:** thinking mode and appendix tasks T4 and T6.
- **Other GPUs:** results apply to this RTX 3080 Ti. The RTX 5080 box in the cost model has not been measured.
- **Earlier figures:** these replace the fitted per-task energy, which ran a median of {(1 - (t.fit_j / t.gpu_j_task).median()) * 100:.0f}% low and was much further off on some short tasks.

Full data, including pass rates and joules per success: `task_energy_summary.csv` and `electricity_summary.csv` in this folder.
"""
    (OUT / "energy_token_cost_by_task.md").write_text(text, encoding="utf-8")


def main() -> None:
    pd.set_option("display.width", 230, "display.max_columns", 40, "display.max_rows", 300)
    econ = yaml.safe_load((ROOT / "economics_scenarios.yaml").read_text(encoding="utf-8"))
    tariff = econ["grid_tariff_bdt_per_kwh"]["office_commercial"]["value"]
    t = cell_table()
    fc = pd.read_csv(ROOT / "results" / "four_option_costs.csv", low_memory=False,
                     usecols=["option", "model", "think", "hardware", "task", "subgroup", "language", "scenario_id", "tariff_category", "pass_rate", "energy_wh_per_task"])
    fc = fc[(fc.option == "C") & (fc.scenario_id == "base") & (fc.tariff_category == "office_commercial") & (fc.hardware == "C_rtx5080_box")
            & (fc.think.astype(str).str.lower() == "false")].copy()
    fc["all_first"] = (fc.subgroup.fillna("all") != "all").astype(int)
    fc = fc.sort_values("all_first").drop_duplicates(["model", "task", "language"])
    t = t.merge(fc.assign(fit_j=fc.energy_wh_per_task * 3600)[["model", "task", "language", "pass_rate", "fit_j"]], on=["model", "task", "language"], how="left")
    t["gpu_j_per_success"] = t.gpu_j_task / t.pass_rate.where(t.pass_rate > 0)
    t.to_csv(OUT / "task_energy_summary.csv", index=False)
    hold, base = tail_level()
    bills = bill_table(t, hold - base, tariff)
    bills.to_csv(OUT / "electricity_summary.csv", index=False)
    write_report(t, hold, base, tariff)

    b = pd.read_csv(OUT / "batches.csv")
    print(f"batches {len(b)}; requests {b.n_requests.sum()}; errors {b.n_errors.sum()}; rounds per cell {t.n_batches.min()}-{t.n_batches.max()}")
    print("\nerrors by cell\n", t[t.n_errors > 0][["model", "task", "language", "n_requests", "n_errors", "gpu_j_task", "s_task"]].round(2).to_string())
    b["j"] = b.gpu_j / b.n_requests
    two = b.pivot_table(index=["model", "task", "language"], columns="round", values="j")
    if 1 in two:
        two = two.dropna()
        ratio = two[1] / two[0]
        print(f"\nrepeat agreement, round 1 / round 0, n={len(two)}: median {ratio.median():.3f}, min {ratio.min():.3f}, max {ratio.max():.3f}; "
              f"within 5%: {(abs(ratio - 1) <= .05).sum()}, within 10%: {(abs(ratio - 1) <= .10).sum()}")
        print(pd.DataFrame({"r0": two[0], "r1": two[1], "ratio": ratio}).sort_values("ratio").iloc[[0, 1, 2, -3, -2, -1]].round(3).to_string())
    print("\nGPU J per task, back-to-back, median over languages")
    print(t.pivot_table(index="task", columns="model", values="gpu_j_task", aggfunc="median").round(1).to_string())
    print("\nseconds per task")
    print(t.pivot_table(index="task", columns="model", values="s_task", aggfunc="median").round(3).to_string())
    print("\nCPU J per task")
    print(t.pivot_table(index="task", columns="model", values="cpu_j_task", aggfunc="median").round(1).to_string())
    print(f"\nGPU W during batches: min {t.gpu_w.min():.0f}, median {t.gpu_w.median():.0f}, max {t.gpu_w.max():.0f}; "
          f"spec bound / measured: min {t.spec_over_measured.min():.2f}, median {t.spec_over_measured.median():.2f}, max {t.spec_over_measured.max():.2f}")
    print(f"tail: {hold:.1f} W held after a reply, {base:.1f} W before")
    print("\nfitted vs batch, E4B")
    print(t[t.model == "gemma4_e4b"][["task", "language", "gpu_j_task", "fit_j", "s_task", "pass_rate", "gpu_j_per_success"]].round(2).to_string())
    f = t.dropna(subset=["fit_j"])
    print(f"\nfit / batch across {len(f)} cells: median {(f.fit_j / f.gpu_j_task).median():.2f}, min {(f.fit_j / f.gpu_j_task).min():.2f}, max {(f.fit_j / f.gpu_j_task).max():.2f}")
    print(f.assign(r=f.fit_j / f.gpu_j_task).groupby("task").r.median().round(2).to_string())
    print(f"\nisolated cells and volumes, tariff Tk {tariff}/kWh")
    print(bills[["model", "task", "language", "tasks_per_month", "basis", "gpu_net_j", "cpu_net_j", "measured_kwh", "pc_kwh_low", "pc_kwh_high", "bill_bdt_low", "bill_bdt_high",
                 "bdt_per_task_low", "bdt_per_task_high"]].round({"gpu_net_j": 0, "cpu_net_j": 0, "measured_kwh": 1, "pc_kwh_low": 1, "pc_kwh_high": 1, "bill_bdt_low": 0, "bill_bdt_high": 0,
                                                                  "bdt_per_task_low": 5, "bdt_per_task_high": 5}).to_string())


if __name__ == "__main__":
    main()

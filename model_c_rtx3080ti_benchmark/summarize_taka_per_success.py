"""Taka per successful task under a 90% accuracy standard.

  python summarize_taka_per_success.py

A model is successful on a task when its accuracy is at least 90%. Tasks with a continuous item score also use a 90% item
bar (receipt field F1 and form token F1 >= 0.90; OCR character error rate <= 0.10). Reads results/energy_batch/,
results/task_pass_rates.csv, results/t3_rescored.csv, results/raw/requests.csv (T12 scores) and results/four_option_costs.csv
(fixed monthly cost of the base box). Calls no model. Writes
  results/energy_batch/taka_per_success_summary.csv   model x task x language: accuracy, status, taka per success
  results/energy_batch/taka_per_success_by_task.md    the report

Agentic accuracy has NOT been measured: agentic rows assume unchanged accuracy, or show the price if an agent reached 90%.
"""
from __future__ import annotations

import pandas as pd
import yaml

from summarize_accuracy_cost import pct, tk_at, wilson
from summarize_task_energy import (MODEL_NAMES, OUT, PSU_EFF, REST_W, ROOT, SECONDS_PER_MONTH, TASK_NAMES, USE_CAP, cell_table,
                                   isolated_table, md_table, n0, sorted_cells, tail_level, tk, wall_j)

STANDARD = 0.90
HOSPITAL_Q = 300_000          # about 10,000 tasks a day: planning estimate for a large hospital branch, not hospital data
VOLUMES = (10_000, 100_000, HOSPITAL_Q, 1_000_000)
BASE_BOX = "C_rtx5080_box"
ITEM_RULES = {"t1": "Correct answer", "t2": "Correct answer", "t4b": "Character error rate ≤ 0.10", "t5": "Field F1 ≥ 0.90",
              "t6b": "Correct fault type", "t7": "Character error rate ≤ 0.10", "t8": "Token F1 ≥ 0.90", "t9": "Correct intent",
              "t10": "Correct sentiment", "t11": "Correct answer", "t13": "Correct answer"}


def item_rates() -> pd.DataFrame:
    p = pd.read_csv(ROOT / "results" / "task_pass_rates.csv")
    p = p[(p.think.astype(str).str.lower() == "false") & (p.subgroup == "all") & p.task.isin(ITEM_RULES)]
    strict = p.task.isin(["t5", "t8"])
    p = p[(strict & p.success_rule.astype(str).str.contains(">=0.90")) | (~strict & (p.rule_role == "base"))]
    return p[["model", "task", "language", "n_scored", "n_success", "pass_rate"]].rename(columns={"n_scored": "items", "n_success": "successes", "pass_rate": "accuracy"})


def status(r) -> str:
    if r.accuracy >= STANDARD:
        return "Meets 90%"
    return "Can't rule out" if r.ci_hi >= STANDARD else "Below 90%"


def build(tariff: float) -> pd.DataFrame:
    t = cell_table().merge(item_rates(), on=["model", "task", "language"])
    rows = []
    for _, r in t.iterrows():
        lo, hi = wall_j(r)
        c = wilson(r.accuracy, r["items"])
        rows.append({"tk_gpu": r.gpu_j_task / 3.6e6 * tariff, "tk_lo": lo / 3.6e6 * tariff, "tk_hi": hi / 3.6e6 * tariff, "ci_lo": c[0], "ci_hi": c[1]})
    t = pd.concat([t, pd.DataFrame(rows)], axis=1)
    t["status"] = t.apply(status, axis=1)
    pos = t.accuracy.where(t.accuracy > 0)
    t["succ_gpu"], t["succ_lo"], t["succ_hi"] = t.tk_gpu / pos, t.tk_lo / pos, t.tk_hi / pos
    return t


def span_cases(t: pd.DataFrame) -> tuple[dict, tuple, tuple]:
    """Energy above back-to-back for one task alone: measured for the --isolated cells, otherwise the measured range."""
    m = t.merge(isolated_table(), on=["model", "task", "language"])
    spans = {(r.model, r.task, r.language): (r.gpu_iso_j - r.gpu_net_j, r.cpu_iso_j - r.cpu_net_j) for _, r in m.iterrows()}
    g, c = [s[0] for s in spans.values()], [s[1] for s in spans.values()]
    return spans, (min(g), min(c)), (max(g), max(c))


def month_cost(q: float, r, k: int, hold_extra: float, tariff: float, spans, low, high) -> tuple[float, float]:
    """Electricity per task at q tasks a month: (low case, high case). Unmeasured cells use the measured span range."""
    own = spans.get((r.model, r.task, r.language))
    a, b = (own, own) if own else (low, high)
    ra, rb = r.copy(), r.copy()
    ra["gpu_iso_j"], ra["cpu_iso_j"] = r.gpu_net_j + a[0], r.cpu_net_j + a[1]
    rb["gpu_iso_j"], rb["cpu_iso_j"] = r.gpu_net_j + b[0], r.cpu_net_j + b[1]
    return tk_at(q, ra, hold_extra, k, tariff)[0], tk_at(q, rb, hold_extra, k, tariff)[1]


def rng(a: float, b: float, d: int = 5) -> str:
    return f"{a:.{d}f}–{b:.{d}f}"


def fixed_base() -> float:
    fc = pd.read_csv(ROOT / "results" / "four_option_costs.csv", low_memory=False, usecols=["option", "hardware", "scenario_id", "tariff_category", "fixed_monthly_ex_energy_bdt"])
    return float(fc[(fc.option == "C") & (fc.hardware == BASE_BOX) & (fc.scenario_id == "base") & (fc.tariff_category == "office_commercial")].fixed_monthly_ex_energy_bdt.iloc[0])


def generative_rows() -> list[list]:
    r3 = pd.read_csv(ROOT / "results" / "t3_rescored.csv")
    r3 = r3[r3.think.astype(str).str.lower() == "false"]
    r = pd.read_csv(ROOT / "results" / "raw" / "requests.csv", low_memory=False)
    r = r[(r.task == "t12") & (r.phase == "measure") & (r.status == "ok") & (r.concurrency == 1) & (r.think.astype(str).str.lower() == "false")]
    s12 = pd.to_numeric(r.score, errors="coerce").dropna()
    return [[TASK_NAMES["t3"], "ROUGE-L ≥ 0.90", n0(r3.rougeL_ws.notna().sum()), n0((r3.rougeL_ws >= 0.90).sum()), f"{r3.rougeL_ws.max():.2f}"],
            [TASK_NAMES["t12"], "chrF ≥ 90", n0(len(s12)), n0((s12 >= 90).sum()), f"{s12.max():.1f}"]]


def write_report(t: pd.DataFrame, tariff: float, hold_extra: float) -> None:
    spans, low, high = span_cases(t)
    fixed = fixed_base()
    done = len(pd.read_csv(OUT / "batches.csv"))
    ok = sorted_cells(t[t.status == "Meets 90%"])
    maybe = sorted_cells(t[t.status == "Can't rule out"])
    proven = int((ok.ci_lo >= STANDARD).sum())

    top = []
    for _, r in ok.iterrows():
        at = month_cost(HOSPITAL_Q, r, 1, hold_extra, tariff, spans, low, high)
        top.append([TASK_NAMES[r.task], MODEL_NAMES[r.model], r.language, f"{int(r.successes)}/{int(r['items'])}", pct(r.accuracy), f"{pct(r.ci_lo)}–{pct(r.ci_hi)}", tk(r.succ_gpu), rng(r.succ_lo, r.succ_hi, 6),
                    rng(at[0] / r.accuracy, at[1] / r.accuracy, 5), rng((fixed + at[0] * HOSPITAL_Q) / (HOSPITAL_Q * r.accuracy), (fixed + at[1] * HOSPITAL_Q) / (HOSPITAL_Q * r.accuracy), 3)])

    glance = []
    for _, g in sorted_cells(t).groupby(["_t", "language"], sort=True):
        b = g.loc[g.accuracy.idxmax()]
        m = g[g.status == "Meets 90%"]
        cheapest = "–"
        if len(m):
            c = m.loc[m.succ_lo.idxmin()]
            cheapest = f"{MODEL_NAMES[c.model]}: {rng(c.succ_lo, c.succ_hi, 6)}"
        n_maybe = int((g.status == "Can't rule out").sum())
        result = f"Yes ({len(m)} model{'s' if len(m) != 1 else ''})" if len(m) else ("Not shown yet" if n_maybe else "No")
        glance.append([TASK_NAMES[b.task], b.language, ITEM_RULES[b.task], f"{MODEL_NAMES[b.model]} ({pct(b.accuracy)})", result, cheapest])

    vol = []
    for _, r in ok.iterrows():
        cap = SECONDS_PER_MONTH * USE_CAP / r.s_task
        for q in list(VOLUMES) + [cap]:
            label = f"{n0(q)} (70% busy)" if q == cap else n0(q)
            c = month_cost(q, r, 1, hold_extra, tariff, spans, low, high)
            vol.append([f"{MODEL_NAMES[r.model]}, {TASK_NAMES[r.task]} ({r.language})", pct(r.accuracy), label, n0(q * r.accuracy), rng(c[0] / r.accuracy, c[1] / r.accuracy, 5),
                        rng((fixed + c[0] * q) / (q * r.accuracy), (fixed + c[1] * q) / (q * r.accuracy), 4), "Measured" if (r.model, r.task, r.language) in spans else "Estimated"])

    allrows = []
    for _, r in sorted_cells(t).iterrows():
        per = rng(r.succ_lo, r.succ_hi, 6) if r.accuracy > 0 else "No successes"
        allrows.append([TASK_NAMES[r.task], MODEL_NAMES[r.model], r.language, f"{int(r.successes)}/{int(r['items'])}", pct(r.accuracy), f"{pct(r.ci_lo)}–{pct(r.ci_hi)}", r.status, rng(r.tk_lo, r.tk_hi, 6), per])

    agent = []
    for _, r in ok.iterrows():
        for mode, k in (("Normal", 1), ("Single agent (x4)", 4), ("Multi-agent (x15)", 15)):
            row = [f"{MODEL_NAMES[r.model]}, {TASK_NAMES[r.task]} ({r.language})", mode, rng(k * r.succ_lo, k * r.succ_hi, 6)]
            for q in (100_000, HOSPITAL_Q):
                if q > SECONDS_PER_MONTH * USE_CAP / (k * r.s_task):
                    row.append("More than one PC")
                else:
                    c = month_cost(q, r, k, hold_extra, tariff, spans, low, high)
                    row.append(rng(c[0] / r.accuracy, c[1] / r.accuracy, 5))
            agent.append(row)

    reach = []
    for _, g in sorted_cells(t[t.status != "Meets 90%"]).groupby(["_t", "language"], sort=True):
        if (t[(t.task == g.task.iloc[0]) & (t.language == g.language.iloc[0])].status == "Meets 90%").any():
            continue
        b = g.loc[g.accuracy.idxmax()]
        row = [TASK_NAMES[b.task], b.language, f"{MODEL_NAMES[b.model]} ({pct(b.accuracy)})"]
        for k in (4, 15):
            row.append(rng(k * b.tk_lo / STANDARD, k * b.tk_hi / STANDARD, 6))
            if HOSPITAL_Q > SECONDS_PER_MONTH * USE_CAP / (k * b.s_task):
                row.append("More than one PC")
            else:
                c = month_cost(HOSPITAL_Q, b, k, hold_extra, tariff, spans, low, high)
                row.append(rng(c[0] / STANDARD, c[1] / STANDARD, 5))
        reach.append(row)

    text = f"""# Taka per Successful Task (90% Accuracy Standard)

Generated by `summarize_taka_per_success.py`. Accuracy comes from the task run (thinking off). Energy and electricity come from `energy_token_cost_by_task.md`, measured 6 Nov 2026 on an RTX 3080 Ti (350 W) with a Ryzen 9 5950X and 64 GB RAM.

## Read this first

- **What counts as successful:** a model succeeds on a task only if its accuracy is at least 90%. Tasks scored on a continuous measure also use a 90% bar on each item (Section 2).
- **Result:** {len(ok)} of {len(t)} scored combinations meet the standard, all on T1 reading and T9 bank intents.
- **Taka per success = taka per task ÷ accuracy.** Failed attempts are still paid for. This assumes wrong answers get caught, and it doesn't include the cost of a person checking them.
- **Money means electricity** at Tk {tariff}/kWh before VAT, excluding air conditioning and backup power, unless a column says it includes fixed cost. Whole PC figures rest partly on assumed values ({n0(REST_W[0])}–{n0(REST_W[1])} W for the rest of the PC, {PSU_EFF[1] * 100:.0f}–{PSU_EFF[0] * 100:.0f}% power-supply efficiency).
- **With fixed cost** adds Tk {n0(fixed)} a month for the cost model's base RTX 5080 box (depreciation, maintenance, staff). Its speed and energy are assumed to match the RTX 3080 Ti measured here.
- **The samples can't prove 90%.** {proven} of the {len(ok)} passing results have a 95% interval entirely above 90%. Even 30 correct out of 30 only shows about 89%, so treat a pass as "observed", not "proven".
- **Agentic accuracy was not measured.** Agentic rows are estimates (the normal task × 4 or × 15, using [Anthropic's reported token multipliers](https://www.anthropic.com/engineering/multi-agent-research-system)).
- **The cost run is incomplete:** {done} of 327 batches finished, though every combination was measured at least once.

## 1. Models that meet the 90% standard

The last two columns are at {n0(HOSPITAL_Q)} tasks a month, about 10,000 a day. That is my planning estimate for a large hospital branch, not hospital data.

{md_table(["Task", "Model", "Language", "Correct", "Accuracy", "95% interval", "Tk per success, GPU only, back-to-back", "Tk per success, whole PC, back-to-back", f"Tk per success, whole PC, {n0(HOSPITAL_Q)} a month", "Same, with fixed cost"], top)}

## 2. Every task at a glance

"Not shown yet" means no model reached 90%, but at least one could still be at 90% given the small sample. "No" means the 95% interval of every model falls below 90%.

{md_table(["Task", "Language", "An item succeeds when", "Most accurate model", "Meets 90%?", "Cheapest passing model, Tk per success (whole PC, back-to-back)"], glance)}

**Close enough to retest:** {", ".join(f"{MODEL_NAMES[r.model]} on {TASK_NAMES[r.task]} ({r.language}) at {pct(r.accuracy)}" for _, r in maybe.iterrows()) or "none"}. These fell short, but the sample can't rule out 90%.

## 3. Passing models by monthly volume

The PC's idle electricity is spread over the tasks, so taka per success falls sharply as volume rises. "Raised power" is the energy after each reply. It was measured for one row here and estimated from the measured range for the others. Figures at 1 million tasks and at 70% busy are interpolated.

{md_table(["Example", "Accuracy", "Tasks a month", "Successes a month", "Tk per success, electricity", "Tk per success, with fixed cost", "Raised power"], vol)}

## 4. All scored combinations

The last column is whole-PC electricity per successful item, back-to-back. It's shown for every model so you can compare them, but only rows marked "Meets 90%" pass the standard. "Can't rule out" means below 90% observed, with 90% still inside the 95% interval.

{md_table(["Task", "Model", "Language", "Correct", "Accuracy", "95% interval", "Status", "Tk per task", "Tk per successful item"], allrows)}

Language codes: `en` English, `bn` Bangla, `bn_latn` and `bl` Bangla in Latin script.

## 5. Agentic loops (estimated)

**Passing models, if accuracy stayed the same.** This is only a scenario: a loop could raise accuracy, or lower it. Normal back-to-back figures are measured; the volume columns also use the raised-power values from Section 3. Agentic rows assume tools answer instantly. Each second spent waiting on a tool adds energy that isn't included.

{md_table(["Example", "Type", "Tk per success, back-to-back", "Tk per success, 100,000 a month", f"Tk per success, {n0(HOSPITAL_Q)} a month"], agent)}

**Tasks where no model passes: the price if an agent reached exactly 90%.** This is a price tag, not a prediction. Nothing here shows that an agent can reach 90% on these tasks, and it looks unlikely for some, such as T7 at 4% today. T8's sampled forms also have many blank value regions. The most accurate model is used as the base.

{md_table(["Task", "Language", "Base model (accuracy today)", "Agent x4, back-to-back", f"Agent x4, {n0(HOSPITAL_Q)} a month", "Multi-agent x15, back-to-back", f"Multi-agent x15, {n0(HOSPITAL_Q)} a month"], reach)}

## 6. Summaries and translation

T3 and T12 have no accuracy rule, so they have no taka per success here. Their quality scores measure text overlap with a reference, so a correct translation can score well below 90. Applying 90 as the bar anyway gives:

{md_table(["Task", "Bar applied", "Items", "Items reaching it", "Highest score"], generative_rows())}

## 7. Method and limits

- **Sample size:** most results rest on 16–30 items. Showing 90% at 95% confidence needs at least 35 items with none wrong, and more if any are wrong. Retest the passing and close rows on a few hundred items before relying on them.
- **Threshold effect:** one item can change a result. On 25 items, 23 correct is 92% and passes, while 22 correct is 88% and fails.
- **Datasets:** T9's data is synthetic template text, so real customer messages may score lower. A pass here doesn't show the model is safe for a hospital or a bank.
- **Appendix tasks:** T4 and T6 are excluded because they weren't in the energy run. T6 (MVTec) scored up to 100% for E4B on only 16 items.
- **Thinking mode:** excluded because its energy wasn't measured in batches.
- **API comparison:** not included, because API accuracy on these tasks is mostly unknown.
- **Other GPUs:** electricity applies to this RTX 3080 Ti. The fixed cost is for the RTX 5080 box, which hasn't been measured.

Full data: `taka_per_success_summary.csv` in this folder.
"""
    (OUT / "taka_per_success_by_task.md").write_text(text, encoding="utf-8")


def main() -> None:
    econ = yaml.safe_load((ROOT / "economics_scenarios.yaml").read_text(encoding="utf-8"))
    tariff = econ["grid_tariff_bdt_per_kwh"]["office_commercial"]["value"]
    t = build(tariff)
    t.to_csv(OUT / "taka_per_success_summary.csv", index=False)
    hold, base = tail_level()
    write_report(t, tariff, hold - base)
    print(f"rows {len(t)}; " + "; ".join(f"{k}: {v}" for k, v in t.status.value_counts().items()))


if __name__ == "__main__":
    main()

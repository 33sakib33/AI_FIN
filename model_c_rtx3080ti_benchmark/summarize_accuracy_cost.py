"""Accuracy per cost by task: task-run scores divided by the tokens, joules and electricity of results/energy_batch/.

  python summarize_accuracy_cost.py

Run summarize_task_energy.py's inputs first (measure_task_energy.py). Reads results/energy_batch/, economics_scenarios.yaml
and results/four_option_costs.csv (pass rates and quality scores, thinking off). Calls no model. Writes
  results/energy_batch/accuracy_cost_summary.csv       model x task x language: accuracy, interval and ratios
  results/energy_batch/accuracy_per_cost_by_task.md    the report

Accuracy / cost = expected successes per unit spent. Agentic accuracy has NOT been measured: agentic rows show the ratio if
accuracy stayed the same, and the accuracy an agent would need to tie with a normal call.
"""
from __future__ import annotations

import math

import pandas as pd
import yaml

from summarize_task_energy import (AGENT_X, MODEL_NAMES, OUT, PSU_EFF, REST_W, ROOT, SECONDS_PER_MONTH, TASK_NAMES, USE_CAP,
                                   cell_table, isolated_table, md_table, n0, net_at_volume, sorted_cells, tail_level, tk, wall_j)

RULES = {"t1": "Correct answer", "t2": "Correct answer", "t4b": "Character error rate ≤ 0.10", "t5": "Field F1 ≥ 0.80",
         "t6b": "Correct fault type", "t7": "Character error rate ≤ 0.10", "t8": "Token F1 ≥ 0.80", "t9": "Correct intent",
         "t10": "Correct sentiment", "t11": "Correct answer", "t13": "Correct answer"}
CHANCE = {"t1": 1 / 4, "t2": 1 / 4, "t6b": 1 / 7, "t9": 1 / 17, "t10": 1 / 3, "t11": 1 / 4, "t13": 1 / 4}  # uniform guess over the options
VOLUMES = (10_000, 100_000, 1_000_000)


def wilson(p: float, n: float, z: float = 1.96) -> tuple[float, float]:
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0.0, (c - h) / d), min(1.0, (c + h) / d)


def scores() -> pd.DataFrame:
    """One row per model x task x language: pass rate and items, or the quality score for generative tasks."""
    fc = pd.read_csv(ROOT / "results" / "four_option_costs.csv", low_memory=False,
                     usecols=["option", "model", "think", "hardware", "task", "subgroup", "language", "scenario_id", "tariff_category", "pass_rule", "pass_rate", "pass_n", "mean_quality_score"])
    fc = fc[(fc.option == "C") & (fc.scenario_id == "base") & (fc.tariff_category == "office_commercial") & (fc.hardware == "C_rtx5080_box")
            & (fc.think.astype(str).str.lower() == "false")]
    rows = []
    for (m, t, lang), g in fc.groupby(["model", "task", "language"]):
        a = g[g.subgroup == "all"]
        if len(a):
            r = a.iloc[0]
            rows.append({"model": m, "task": t, "language": lang, "accuracy": r.pass_rate, "items": r.pass_n, "quality": r.mean_quality_score})
        else:  # T3 reports single and multi-passage items separately: weight by items
            n = g.pass_n.sum()
            rows.append({"model": m, "task": t, "language": lang, "accuracy": float("nan"), "items": n, "quality": (g.mean_quality_score * g.pass_n).sum() / n})
    return pd.DataFrame(rows)


def build(tariff: float) -> pd.DataFrame:
    t = cell_table().merge(scores(), on=["model", "task", "language"], how="left")
    rows = []
    for _, r in t.iterrows():
        lo, hi = wall_j(r)
        tk_lo, tk_hi = lo / 3.6e6 * tariff, hi / 3.6e6 * tariff
        out = {"tokens": r.t_in_task + r.t_out_task, "pc_j_lo": lo, "pc_j_hi": hi, "tk_lo": tk_lo, "tk_hi": tk_hi, "tk_mid": (tk_lo + tk_hi) / 2}
        idle = r.gpu_idle_w + r.cpu_idle_w
        q = 100_000
        at = [((idle + REST_W[i]) * 730 / 1000 + q * (r.gpu_net_j + r.cpu_net_j) / 3.6e6) / PSU_EFF[i] * tariff / q for i in (0, 1)]
        out["tk_100k"] = sum(at) / 2
        rows.append(out)
    t = pd.concat([t, pd.DataFrame(rows)], axis=1)
    t["score"] = t.accuracy.where(t.accuracy.notna(), t.quality / t.task.map(lambda x: 100.0 if x == "t12" else 1.0))
    ci = [wilson(p, n) if pd.notna(p) and n else (float("nan"), float("nan")) for p, n in zip(t.accuracy, t["items"])]
    t["ci_lo"], t["ci_hi"] = [c[0] for c in ci], [c[1] for c in ci]
    t["chance"] = t.task.map(CHANCE)
    t["above_chance"] = t.ci_lo > t.chance
    t["per_1k_tokens"] = t.score / (t.tokens / 1000)
    t["per_kj_gpu"] = t.score / (t.gpu_j_task / 1000)
    t["per_tk_lo"], t["per_tk_hi"], t["per_tk_mid"] = t.score / t.tk_hi, t.score / t.tk_lo, t.score / t.tk_mid
    t["per_tk_100k"] = t.score / t.tk_100k
    return t


def pct(x) -> str:
    return "–" if pd.isna(x) else f"{x * 100:.0f}%"


def ratio_tk(lo, hi) -> str:
    return f"{n0(lo)}–{n0(hi)}"


def eligible(g: pd.DataFrame) -> pd.DataFrame:
    """Models whose accuracy is clearly above chance; where a task has no chance level, any success counts."""
    return g[g.accuracy > 0] if pd.isna(g.chance.iloc[0]) else g[g.above_chance]


def best_rows(a: pd.DataFrame) -> tuple[list[list], pd.Series, pd.Series, int]:
    rows, wins_ratio, wins_vol, none = [], [], [], 0
    for _, g in sorted_cells(a).groupby(["_t", "language"], sort=True):
        top = g.loc[g.accuracy.idxmax()]
        e = eligible(g)
        chance = "none" if pd.isna(g.chance.iloc[0]) else pct(g.chance.iloc[0])
        if e.empty:
            none += 1
            rows.append([TASK_NAMES[top.task], top.language, chance, f"{MODEL_NAMES[top.model]} ({pct(top.accuracy)})", "None clearly above chance" if chance != "none" else "No successes", "–", "–", "–"])
            continue
        b = e.loc[e.per_tk_mid.idxmax()]
        v = e.loc[e.per_tk_100k.idxmax()]
        wins_ratio.append(b.model)
        wins_vol.append(v.model)
        over = [MODEL_NAMES[x.model] for _, x in g.iterrows() if x.model != b.model and x.accuracy > 0 and x.ci_hi / x.tk_mid >= b.ci_lo / b.tk_mid]
        rows.append([TASK_NAMES[top.task], top.language, chance, f"{MODEL_NAMES[top.model]} ({pct(top.accuracy)})", f"{MODEL_NAMES[b.model]} ({pct(b.accuracy)})",
                     n0(b.per_tk_mid), ", ".join(over) if over else "None", f"{MODEL_NAMES[v.model]} ({pct(v.accuracy)})"])
    return rows, pd.Series(wins_ratio).value_counts(), pd.Series(wins_vol).value_counts(), none


def tk_at(q: float, r, hold_extra: float, k: int, tariff: float) -> tuple[float, float]:
    g, c, _ = net_at_volume(q, r, hold_extra, k)
    idle = r.gpu_idle_w + r.cpu_idle_w
    return tuple(((idle + REST_W[i]) * 730 / 1000 + q * (g + c) / 3.6e6) / PSU_EFF[i] * tariff / q for i in (0, 1))


def volume_rows(t: pd.DataFrame, hold_extra: float, tariff: float) -> list[list]:
    rows = []
    for _, r in sorted_cells(t.merge(isolated_table(), on=["model", "task", "language"])).iterrows():
        name = f"{MODEL_NAMES[r.model]}, {TASK_NAMES[r.task]} ({r.language})"
        for q in VOLUMES:
            base = tk_at(q, r, hold_extra, 1, tariff)
            base_mid = sum(base) / 2
            rows.append([name, n0(q), "Normal", f"{tk(base[0])}–{tk(base[1])}", pct(r.score), ratio_tk(r.score / base[1], r.score / base[0]), "–"])
            for mode, k in AGENT_X.items():
                if k == 1:
                    continue
                if q > SECONDS_PER_MONTH * USE_CAP / (k * r.s_task):
                    rows.append([name, n0(q), mode, "more than one PC at 70% busy", "", "", ""])
                    continue
                c = tk_at(q, r, hold_extra, k, tariff)
                need = r.score * (sum(c) / 2) / base_mid
                rows.append([name, n0(q), mode, f"{tk(c[0])}–{tk(c[1])}", f"{pct(r.score)} if unchanged", ratio_tk(r.score / c[1], r.score / c[0]), pct(need) if need <= 1 else "Not reachable"])
    return rows


def write_report(t: pd.DataFrame, tariff: float, hold_extra: float) -> None:
    a = t[t.accuracy.notna()].copy()
    g = t[t.accuracy.isna()].copy()
    done = len(pd.read_csv(OUT / "batches.csv"))
    best, wins_r, wins_v, none = best_rows(a)
    wins = lambda s: ", ".join(f"{MODEL_NAMES[m]} {n}" for m, n in s.items())  # noqa: E731
    ties4 = int((a.accuracy * 4 <= 1).sum())
    ties15 = int((a.accuracy * 15 <= 1).sum())
    normal = []
    for _, r in sorted_cells(a).iterrows():
        ab = "n/a" if pd.isna(r.chance) else ("Yes" if r.above_chance else "No")
        normal.append([TASK_NAMES[r.task], MODEL_NAMES[r.model], r.language, n0(r["items"]), pct(r.accuracy), f"{pct(r.ci_lo)}–{pct(r.ci_hi)}", ab, n0(r.tokens), f"{r.gpu_j_task:.1f}", f"{tk(r.tk_lo)}–{tk(r.tk_hi)}",
                       f"{r.per_1k_tokens:.2f}", f"{r.per_kj_gpu:.2f}", ratio_tk(r.per_tk_lo, r.per_tk_hi)])
    gen = []
    for _, r in sorted_cells(g).iterrows():
        metric = "chrF ÷ 100" if r.task == "t12" else "ROUGE-L"
        gen.append([TASK_NAMES[r.task], MODEL_NAMES[r.model], r.language, n0(r["items"]), metric, f"{r.score:.3f}", n0(r.tokens), f"{r.gpu_j_task:.1f}", f"{tk(r.tk_lo)}–{tk(r.tk_hi)}",
                    f"{r.per_1k_tokens:.3f}", f"{r.per_kj_gpu:.3f}", ratio_tk(r.per_tk_lo, r.per_tk_hi)])
    agent = []
    for _, r in sorted_cells(a).iterrows():
        row = [TASK_NAMES[r.task], MODEL_NAMES[r.model], r.language, pct(r.accuracy), ratio_tk(r.per_tk_lo, r.per_tk_hi)]
        for k in (4, 15):
            need = r.accuracy * k
            tie = "Any success" if r.accuracy == 0 else (pct(need) if need <= 1 else "Not reachable")
            row += [ratio_tk(r.per_tk_lo / k, r.per_tk_hi / k), tie]
        agent.append(row)
    rule_rows = []
    for key, name in TASK_NAMES.items():
        sub = t[t.task == key]
        lo, hi = sub["items"].min(), sub["items"].max()
        items = n0(lo) if lo == hi else f"{n0(lo)}–{n0(hi)}"
        if key in RULES:
            rule_rows.append([name, RULES[key], "None" if key not in CHANCE else pct(CHANCE[key]), items])
        else:
            rule_rows.append([name, "No pass rule. Quality score only (Section 4)", "None", items])

    text = f"""# Accuracy per Cost by Task

Generated by `summarize_accuracy_cost.py`. Accuracy comes from the task run (thinking off). Cost comes from `energy_token_cost_by_task.md`, measured 6 Nov 2026 on an RTX 3080 Ti (350 W) with a Ryzen 9 5950X and 64 GB RAM.

## Read this first

- **What the ratio means:** accuracy ÷ cost is the expected number of successful tasks per unit spent. Higher is better. An accuracy of 96% at Tk 0.0002 per task is 4,800 successes per taka.
- **The ratio can reward a weak model.** A cheap model that guesses can score well, so check accuracy first and use the ratio to choose among models that are accurate enough.
- **Accuracy samples are small:** most scores rest on {n0(a['items'].min())}–{n0(a['items'].max())} items, so intervals are wide. Don't treat small differences as real.
- **Agentic accuracy was not measured.** Agentic costs are the normal task × 4 or × 15, using [Anthropic's reported token multipliers](https://www.anthropic.com/engineering/multi-agent-research-system). The ratios assume accuracy stays the same, which is only a scenario. The "accuracy needed" columns show what an agent would have to reach to tie.
- **Money means electricity only,** at Tk {tariff}/kWh, before VAT. It excludes air conditioning, backup power, hardware, maintenance and staff. Whole PC figures rest partly on assumed values ({n0(REST_W[0])}–{n0(REST_W[1])} W for the rest of the PC, {PSU_EFF[1] * 100:.0f}–{PSU_EFF[0] * 100:.0f}% power-supply efficiency).
- **The cost run is incomplete:** {done} of 327 batches finished, though every combination was measured at least once.
- **This compares local models only.** API quality for these tasks is mostly unknown, so APIs aren't included.

## 1. How accuracy is defined

{md_table(["Task", "A task succeeds when", "Chance level", "Items scored"], rule_rows)}

Chance level assumes a uniform guess across the options. "Above chance" below means the lower end of the 95% interval is above that level. T8 is an appendix task, and about half of its sampled value regions are blank in the page image.

## 2. Best model per task

"Best ratio" is the highest accuracy per taka (back-to-back) among models clearly above chance. "Not clearly different" lists models whose 95% interval overlaps the best model's, which is a rough check and not a formal test. "Best at 100,000 tasks a month" spreads the PC's idle electricity across tasks, but leaves out the raised power after each reply because that was only measured for four tasks.

{md_table(["Task", "Language", "Chance", "Most accurate", "Best ratio", "Accuracy per Tk", "Not clearly different", "Best at 100,000 tasks a month"], best)}

- **Wins on the back-to-back ratio:** {wins(wins_r)}.
- **Wins at 100,000 tasks a month:** {wins(wins_v)}.
- **Rows with no eligible model:** {none}.

At 100,000 tasks a month, idle electricity dominates each task's cost, so differences between models shrink and the choice is driven mainly by accuracy. A "best" model can still be too inaccurate to use, so read its accuracy too.

## 3. Normal tasks: accuracy per cost

Accuracy per 1k tokens, per GPU kJ and per Tk are all accuracy ÷ that cost. The Tk column uses the whole PC.

{md_table(["Task", "Model", "Language", "Items", "Accuracy", "95% interval", "Above chance", "Tokens", "GPU J", "Tk, whole PC", "Accuracy per 1k tokens", "Accuracy per GPU kJ", "Accuracy per Tk"], normal)}

Language codes: `en` English, `bn` Bangla, `bn_latn` and `bl` Bangla in Latin script, `en2bn` and `bn2en` translation direction.

## 4. Summaries and translation: quality per cost

T3 and T12 have no pass or fail rule, so these are quality scores and not accuracy. Don't compare them with Section 3 or with each other. T3 scores are low partly because ROUGE-L only rewards overlapping words.

{md_table(["Task", "Model", "Language", "Items", "Metric", "Score", "Tokens", "GPU J", "Tk, whole PC", "Score per 1k tokens", "Score per GPU kJ", "Score per Tk"], gen)}

## 5. Agentic loops: back-to-back (estimated, accuracy not measured)

When tasks run back-to-back, cost rises in proportion to tokens, so an agent must multiply accuracy by the same factor to tie. Accuracy can't exceed 100%, so at × 4 only models at or below 25% accuracy can tie, and at × 15 only those at or below about 7%. That applies to {ties4} of {len(a)} rows at × 4 and {ties15} of {len(a)} at × 15. Most of those are models that barely work on the task. On this measure alone, an agent rarely wins on a task a single call already handles.

{md_table(["Task", "Model", "Language", "Normal accuracy", "Normal accuracy per Tk", "Agent per Tk if accuracy unchanged", "Agent accuracy needed to tie", "Multi-agent per Tk if accuracy unchanged", "Multi-agent accuracy needed to tie"], agent)}

## 6. Agentic loops by monthly volume (estimated)

This table is more realistic. The whole PC's idle electricity is spread across tasks, and each task's raised power after a reply is included. At lower volumes the agent's extra work adds little to the cost per task, so a small accuracy gain is enough to tie. Agentic rows assume tools answer instantly. Normal rows at 1 million tasks are interpolated. The T12 row uses chrF ÷ 100 as its score.

{md_table(["Example", "Tasks a month", "Type", "Tk per task", "Score", "Score per Tk", "Score needed to tie"], volume_rows(t, hold_extra, tariff))}

## 7. Method and limits

- **Accuracy interval:** 95% Wilson interval on the pass rate. It covers accuracy sampling only, not cost.
- **Cost uncertainty:** most combinations have one energy batch. Where two exist, they differ by 8% at most.
- **Value of a correct answer:** accuracy per cost treats every success as equal and ignores the harm of a wrong answer. In a hospital or bank, a required minimum accuracy should come first.
- **Agent accuracy:** Anthropic [reports](https://www.anthropic.com/engineering/multi-agent-research-system) large gains from multi-agent research systems, but that is a different workload and doesn't transfer to these tasks. Only running real loops can settle this.
- **Total cost:** adding hardware and staff would raise every cost, further reducing the differences between models at low volume.
- **Other GPUs:** results apply to this RTX 3080 Ti.

Full data: `accuracy_cost_summary.csv` in this folder.
"""
    (OUT / "accuracy_per_cost_by_task.md").write_text(text, encoding="utf-8")


def main() -> None:
    econ = yaml.safe_load((ROOT / "economics_scenarios.yaml").read_text(encoding="utf-8"))
    tariff = econ["grid_tariff_bdt_per_kwh"]["office_commercial"]["value"]
    t = build(tariff)
    t.to_csv(OUT / "accuracy_cost_summary.csv", index=False)
    hold, base = tail_level()
    write_report(t, tariff, hold - base)
    a = t[t.accuracy.notna()]
    print(f"rows {len(t)}, with pass rule {len(a)}, above chance {int(a.above_chance.sum())} of {int(a.chance.notna().sum())} with a chance level")


if __name__ == "__main__":
    main()

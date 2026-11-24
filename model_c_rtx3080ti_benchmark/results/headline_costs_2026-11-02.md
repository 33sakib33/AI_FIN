# Headline costs, 2 Nov 2026

Written by `cost_model_4opt.py` on 2026-11-02 05:00. Base scenario: Track 1 values (FX 123.34, diesel 115, commercial tariff 15.36 BDT/kWh, alpha 0.10) plus the 2 Nov 2026 web inputs (planning/web_inputs/loading_decisions_2026-11-02.md; labels WEB-*). All BDT. Full table: `results/headline_costs_2026-11-02.csv`; every NA is traced in `results/missing_inputs_4opt.md` (codes).

**Read with care.** A1 quality is a band except T2 Bangla (published Kaggle Global-MMLU-Lite scores): high = pass 1.0 (ASSUMPTION_BOUND), low = best local model's pass rate. A1 counts answer tokens only (thinking excluded: lower bound). Model C energy is the measured RTX 3080 Ti fit; the RTX 5080 box is assumed to match that throughput. Generative tasks (t3, t12) have no pass rule, so their cost per success is NA and cost per task is shown instead.

## 1. A1 offshore API: cost per successful task (BDT, gamma base 1.156)

| Task | Cheapest model | pass high | pass low | Flagships, pass high (min-max) |
|---|---|---|---|---|
| t1 bn | qwen3.7-flash | 0.00251613 | 0.00301936 | 0.09741 (deepseek-v4-pro) - 0.8891 (gpt-6-astra) |
| t1 bn_latn | qwen3.7-flash | 0.00246567 | 0.00263005 | 0.09682 (deepseek-v4-pro) - 0.8661 (gpt-6-astra) |
| t1 en | qwen3.7-flash | 0.00185384 | 0.00185384 | 0.07203 (deepseek-v4-pro) - 0.6541 (gpt-6-astra) |
| t10 bl | qwen3.7-flash | 0.000616662 | 0.00154165 | 0.02538 (deepseek-v4-pro) - 0.2122 (gpt-6-astra) |
| t10 bn | qwen3.7-flash | 0.000650453 | 0.00114786 | 0.02686 (deepseek-v4-pro) - 0.2235 (gpt-6-astra) |
| t11 bn | qwen3.7-flash | 0.000856055 | 0.00197551 | 0.03616 (deepseek-v4-pro) - 0.2911 (gpt-6-astra) |
| t12 bn2en | qwen3.7-flash | NA (per task 0.000843367) | NA (per task 0.000843367) | NA |
| t12 en2bn | qwen3.7-flash | NA (per task 0.00113637) | NA (per task 0.00113637) | NA |
| t13 bn | qwen3.7-flash | 0.000729443 | 0.00121574 | 0.03059 (deepseek-v4-pro) - 0.2489 (gpt-6-astra) |
| t2 bn | qwen3.7-flash | 0.00080658 | 0.00120987 | 0.03524 (deepseek-v4-pro) - 0.3023 (gpt-6-astra) |
| t2 en | qwen3.7-flash | 0.000563621 | 0.000676346 | 0.02455 (deepseek-v4-pro) - 0.1888 (gpt-6-astra) |
| t3 bn (multi_passage_~1200tok) | qwen3.7-flash | NA (per task 0.00678097) | NA (per task 0.00678097) | NA |
| t3 en (multi_passage_~1200tok) | qwen3.7-flash | NA (per task 0.00464351) | NA (per task 0.00464351) | NA |
| t3 bn (single) | qwen3.7-flash | NA (per task 0.00678097) | NA (per task 0.00678097) | NA |
| t3 en (single) | qwen3.7-flash | NA (per task 0.00464351) | NA (per task 0.00464351) | NA |
| t4b bn | qwen3.7-flash | 0.00215012 | 0.00430024 | 0.1186 (qwen3.8-max) - 0.8612 (claude-fable-5-1) |
| t5 en | qwen3.7-flash | 0.00678971 | 0.00848714 | 0.4112 (qwen3.8-max) - 2.775 (claude-fable-5-1) |
| t6b bn | qwen3.7-flash | 0.00910665 | 0.0182133 | 0.4092 (gemini-4-argon) - 3.9 (claude-fable-5-1) |
| t6b en | qwen3.7-flash | 0.00877444 | 0.0159535 | 0.3867 (gemini-4-argon) - 3.787 (claude-fable-5-1) |
| t7 bn | qwen3.7-flash | 0.00133456 | 0.0373676 | 0.08213 (qwen3.8-max) - 0.5775 (claude-fable-5-1) |
| t9 bl | qwen3.7-flash | 0.00110141 | 0.0012516 | 0.04671 (deepseek-v4-pro) - 0.3738 (gpt-6-astra) |
| t9 bn | qwen3.7-flash | 0.00113204 | 0.00123047 | 0.04805 (deepseek-v4-pro) - 0.384 (gpt-6-astra) |
| t9 en | qwen3.7-flash | 0.0010198 | 0.00106229 | 0.04311 (deepseek-v4-pro) - 0.3466 (gpt-6-astra) |

## 2. Model C base box (C_rtx5080_box): cost per successful task (BDT)

| Task | Model (at 1M) | Q = 10000/month | Q = 100000/month | Q = 1e+06/month |
|---|---|---|---|---|
| t1 bn | gemma4_12b | 2.47944 | 0.249285 | 0.0262689 |
| t1 bn_latn | gemma4_e4b | 2.19107 | 0.219764 | 0.0226333 |
| t1 en | qwen3p5_9b | 2.0526 | 0.206068 | 0.0214143 |
| t10 bl | gemma4_e4b | 5.13362 | 0.513362 | 0.0513362 |
| t10 bn | gemma4_e4b | 3.62373 | 0.362373 | 0.0362373 |
| t11 bn | gemma4_12b | 4.76602 | 0.477251 | 0.0483743 |
| t12 bn2en | gemma4_e4b | NA (per task 2.05374) | NA (per task 0.205633) | NA (per task 0.0208227) |
| t12 en2bn | gemma4_e4b | NA (per task 2.05381) | NA (per task 0.205706) | NA (per task 0.0208958) |
| t13 bn | gemma4_e4b | 3.42241 | 0.342241 | 0.0342241 |
| t2 bn | gemma4_e4b | 3.13105 | 0.35202 | 0.035202 |
| t2 en | qwen3p5_9b | 2.50789 | 0.256656 | 0.0258391 |
| t3 bn (multi_passage_~1200tok) | gemma4_e4b | NA (per task 2.05445) | NA (per task 0.206342) | NA (per task 0.0215316) |
| t3 en (multi_passage_~1200tok) | lfm3_1p7b | NA (per task 2.05406) | NA (per task 0.206163) | NA (per task 0.0212614) |
| t3 bn (single) | gemma4_e4b | NA (per task 2.05444) | NA (per task 0.206336) | NA (per task 0.021526) |
| t3 en (single) | lfm3_vl_2b | NA (per task 2.05344) | NA (per task 0.206088) | NA (per task 0.0210801) |
| t4b bn | qwen3p5_4b | 4.1148 | 0.414085 | 0.044013 |
| t5 en | qwen3p5_9b | 2.56893 | 0.260763 | 0.0299459 |
| t6b bn | gemma4_12b | 4.13218 | 0.415254 | 0.0435608 |
| t6b en | gemma4_e4b | 3.73429 | 0.374104 | 0.0380855 |
| t7 bn | gemma4_e4b | 57.5135 | 5.76665 | 0.591961 |
| t9 bl | gemma4_12b | 2.34698 | 0.235089 | 0.0238998 |
| t9 bn | gemma4_e4b | 2.23205 | 0.223244 | 0.0223634 |
| t9 en | gemma4_e4b | 2.13905 | 0.213939 | 0.0214283 |

## 3. Crossover A1-cheapest vs C base box, payback and value per success

| Task | Q* successes/month (pass high) | Q* (pass low) | Payback months | Value per success (BDT) |
|---|---|---|---|---|
| t1 bn | 1.16687e+07 (false_exceeds_capacity) | 9.0797e+06 (false_exceeds_capacity) | 31.5491 | 5.92949 |
| t1 bn_latn | 1.18299e+07 (false_exceeds_capacity) | 1.08066e+07 (false_exceeds_capacity) | never (A1 cheaper at full load) | 5.92949 |
| t1 en | 1.33774e+07 (false_exceeds_capacity) | 1.33774e+07 (false_exceeds_capacity) | 41.0848 | 5.92949 |
| t10 bl | 4.1925e+07 (false_exceeds_capacity) | 1.45189e+07 (false_exceeds_capacity) | 35.0593 | 5.92949 |
| t10 bn | 3.74263e+07 (false_exceeds_capacity) | 1.96348e+07 (false_exceeds_capacity) | 36.6155 | 5.92949 |
| t11 bn | 2.77477e+07 (false_exceeds_capacity) | 1.10463e+07 (false_exceeds_capacity) | 23.7026 | NA |
| t12 bn2en | NA (no pass rule) | NA (no pass rule) | never (A1 cheaper at full load) | NA |
| t12 en2bn | NA (no pass rule) | NA (no pass rule) | never (A1 cheaper at full load) | NA |
| t13 bn | 3.36113e+07 (false_exceeds_capacity) | 1.87188e+07 (false_exceeds_capacity) | 29.902 | NA |
| t2 bn | 2.54587e+07 (false_exceeds_capacity) | 1.69725e+07 (false_exceeds_capacity) | 122.392 | NA |
| t2 en | 3.64331e+07 (false_exceeds_capacity) | 3.03609e+07 (false_exceeds_capacity) | 2552.32 | NA |
| t3 bn (multi_passage_~1200tok) | NA (no pass rule) | NA (no pass rule) | 42.2562 | NA |
| t3 en (multi_passage_~1200tok) | NA (no pass rule) | NA (no pass rule) | 39.8539 | NA |
| t3 bn (single) | NA (no pass rule) | NA (no pass rule) | 40.7246 | NA |
| t3 en (single) | NA (no pass rule) | NA (no pass rule) | 20.6247 | NA |
| t4b bn | -2.76418e+07 (false_dominated) | 1.46192e+07 (false_exceeds_capacity) | never (A1 cheaper at full load) | 3.4375 |
| t5 en | 5.58378e+06 (false_exceeds_capacity) | 3.82383e+06 (false_exceeds_capacity) | 30.2347 | 3.4375 |
| t6b bn | 2.51359e+06 (false_exceeds_capacity) | 1.18861e+06 (true) | 11.5268 | NA |
| t6b en | 2.55903e+06 (true) | 1.35065e+06 (true) | 11.8555 | NA |
| t7 bn | -1.31118e+06 (false_dominated) | 1.00797e+06 (false_exceeds_capacity) | never (A1 cheaper at full load) | 3.4375 |
| t9 bl | 1.95965e+07 (false_exceeds_capacity) | 1.71398e+07 (false_exceeds_capacity) | 117.304 | 5.92949 |
| t9 bn | 1.97938e+07 (false_exceeds_capacity) | 1.80791e+07 (false_exceeds_capacity) | 17.7747 | 5.92949 |
| t9 en | 2.14517e+07 (true) | 2.05404e+07 (true) | 18.5901 | 5.92949 |

Q* = monthly successful tasks at which A1-cheapest and the C base box cost the same. Validity: true = within one box's monthly capacity (in successes); false_dominated = A1 is cheaper per success at every volume (Q* <= 0); false_exceeds_capacity = more than one box is needed before C breaks even (step costs). Payback = landed capex / (A1 cost - C cash cost) at one C box at full load.

## Top missing inputs behind NA cells in this table

| Code | Input | Rows |
|---|---|---|
| no_item_pass_rule | generative task without an item-level pass rule (optional threshold off): cost per success not defined; see cost per task and mean_quality_score | 102 |
| M276 | `inputs/returns_inputs.yaml:minutes_saved_per_successful_task.t3` | 68 |
| M283 | `inputs/returns_inputs.yaml:value_occupation_by_task.t3 (absent)` | 68 |
| M273 | `inputs/returns_inputs.yaml:minutes_saved_per_successful_task.t12` | 34 |
| M275 | `inputs/returns_inputs.yaml:minutes_saved_per_successful_task.t2` | 34 |
| M278 | `inputs/returns_inputs.yaml:minutes_saved_per_successful_task.t6b` | 34 |
| M280 | `inputs/returns_inputs.yaml:value_occupation_by_task.t12 (absent)` | 34 |
| M282 | `inputs/returns_inputs.yaml:value_occupation_by_task.t2 (absent)` | 34 |
| M284 | `inputs/returns_inputs.yaml:value_occupation_by_task.t6b (absent)` | 34 |
| M272 | `inputs/returns_inputs.yaml:minutes_saved_per_successful_task.t11` | 17 |
| M274 | `inputs/returns_inputs.yaml:minutes_saved_per_successful_task.t13` | 17 |
| M279 | `inputs/returns_inputs.yaml:value_occupation_by_task.t11 (absent)` | 17 |

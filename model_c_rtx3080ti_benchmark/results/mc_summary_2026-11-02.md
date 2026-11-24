# Monte Carlo and Sobol summary (RQ3), 2 Nov 2026

Written by `cost_model_4opt.py --mc 1024 --mc-check 512 --seed 42` on 2026-11-02 05:00. Saltelli design, N = 1024 (21504 runs per output), 19 sampled parameters from `inputs/mc_distributions.yaml` (ranges, status and sources as set there), 200 bootstrap resamples for the 95% intervals. Summaries use the 2N independent rows (A, B). Every other input stays at its base value (Track 1 + 2-Nov-2026 web inputs; C on the headline tariff `office_commercial`). All costs BDT. Full tables: `results/mc_summary.csv`, `mc_prob_c_le_a1.csv`, `mc_crossover.csv`, `sobol_indices.csv`, `mc_convergence.csv`.

**Targets.** 23 headline keys; 17 have a cost per success. t12 bn2en, t12 en2bn, t3 bn (multi_passage_~1200tok), t3 en (multi_passage_~1200tok), t3 bn (single), t3 en (single): NA (codes no_item_pass_rule; generative tasks have no item pass rule). Options, chosen once at base: A1-cheapest = qwen3.7-flash (17 keys); A1-big-lab-small = gpt-6-luna (12 keys), claude-haiku-5-5 (5 keys). **C model, main rule `best_pass`** (highest pass rate on the box; ties go to the lower cost per success): C base box = gemma4_e4b (9 keys), gemma4_12b (4 keys), qwen3p5_9b (3 keys), qwen3p5_4b (1 keys); C low-cost box = gemma4_e4b (9 keys), gemma4_12b (4 keys), qwen3p5_9b (3 keys), qwen3p5_4b (1 keys). Sensitivity `cheapest_per_success` (cheapest per success at full load): C base box = gemma4_e4b (7 keys), lfm3_1p7b (6 keys), lfm3_vl_2b (3 keys), qwen3p5_4b (1 keys); C low-cost box = gemma4_e4b (7 keys), lfm3_1p7b (6 keys), lfm3_vl_2b (3 keys), qwen3p5_4b (1 keys). **Equal quality:** A1 pass = band_low (best local pass rate); under the main rule C's pass rate equals it in 17 of 17 keys. The other band is in the CSVs; Sobol indices do not depend on the band (a constant factor per key).

**Think basis, main `think_false_only`:** the C model choice and the A1 band_low pass use thinking-off runs only, because A1 is billed without thinking tokens in the base case (crediting thinking-on quality would mix bases). Sensitivity `with_thinking_runs` (thinking runs allowed) changes 2 key(s): t2 bn: C base gemma4_e4b pass 0.583 -> qwen3p5_4b (think) pass 0.667, P(C base <= A1-big-lab-small) at 1e7 0.61 -> 0.00; t2 en: C base qwen3p5_9b pass 0.8 -> qwen3p5_4b (think) pass 0.833, P(C base <= A1-big-lab-small) at 1e7 0.55 -> 0.00.

**† c_quality_flag = quality_limited**: best local pass rate below 0.5 (ASSUMPTION, a reporting threshold only; nothing is excluded): t10 bl 0.40, t11 bn 0.43, t7 bn 0.04.

## 1. Top-5 total-order indices (ST) per target class (C rule best_pass, think_false_only)

Median over the 17 keys; CI = median of the per-key bootstrap 95% bounds; range = min-max of ST over keys. Per-key values with S1 in `sobol_indices.csv`.

**A1-cheapest cost per success**

| Rank | Parameter | median ST | CI | range over keys |
|---|---|---|---|---|
| 1 | api_price_multiplier | 0.957 | 0.887-1.026 | 0.957-0.957 |
| 2 | api_friction_gamma | 0.085 | 0.075-0.096 | 0.085-0.085 |
| 3 | fx_bdt_per_usd | 0.014 | 0.013-0.017 | 0.014-0.014 |
| 4 | alpha_backup_share | 0.000 | 0.000-0.000 | 0.000-0.000 |
| 5 | c_energy_multiplier | 0.000 | 0.000-0.000 | 0.000-0.000 |

**C base box cost per success at Q = rq3.mc_sobol_volume (Q = 100000 tasks/month)**

| Rank | Parameter | median ST | CI | range over keys |
|---|---|---|---|---|
| 1 | life_years | 0.433 | 0.398-0.478 | 0.429-0.434 |
| 2 | capex_multiplier | 0.258 | 0.229-0.281 | 0.255-0.258 |
| 3 | maintenance_share_per_year | 0.169 | 0.154-0.184 | 0.168-0.169 |
| 4 | staff_multiplier | 0.098 | 0.088-0.107 | 0.097-0.098 |
| 5 | salvage_share | 0.042 | 0.039-0.046 | 0.042-0.043 |

**C base box cost per success at full load**

| Rank | Parameter | median ST | CI | range over keys |
|---|---|---|---|---|
| 1 | c_seconds_multiplier | 0.351 | 0.315-0.391 | 0.323-0.386 |
| 2 | utilization_cap | 0.308 | 0.276-0.340 | 0.283-0.326 |
| 3 | life_years | 0.140 | 0.127-0.155 | 0.129-0.148 |
| 4 | capex_multiplier | 0.084 | 0.075-0.091 | 0.077-0.089 |
| 5 | maintenance_share_per_year | 0.057 | 0.051-0.063 | 0.052-0.060 |

**log(C base box / A1-big-lab-small cost per success), full load**

| Rank | Parameter | median ST | CI | range over keys |
|---|---|---|---|---|
| 1 | api_price_multiplier | 0.797 | 0.739-0.860 | 0.760-0.809 |
| 2 | api_friction_gamma | 0.064 | 0.059-0.070 | 0.061-0.065 |
| 3 | c_seconds_multiplier | 0.060 | 0.053-0.067 | 0.049-0.085 |
| 4 | utilization_cap | 0.047 | 0.043-0.052 | 0.039-0.062 |
| 5 | life_years | 0.023 | 0.021-0.025 | 0.019-0.030 |

Sensitivity `cheapest_per_success`: same top-3 order in 3 of 4 target classes; largest change in a top-5 median ST 0.008 (C_base_cps_full, c_seconds_multiplier).

## 2. P(C base box cost per success <= A1), A1 pass band_low, C rule best_pass, think_false_only

Cell = A1-cheapest / A1-big-lab-small. Q in tasks/month; C boxes = ceil(Q / capacity); full load = one box at utilization_cap. A1 cost per success does not depend on Q.

| Key | Q = 10000 | Q = 100000 | Q = 1e+06 | Q = 1e+07 | full load |
|---|---|---|---|---|---|
| t1 bn | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.04 | 0.00 / 0.57 | 0.00 / 0.54 |
| t1 bn_latn | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.05 | 0.04 / 0.91 | 0.06 / 0.93 |
| t1 en | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.01 | 0.01 / 0.66 | 0.01 / 0.69 |
| t10 bl † | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.01 / 0.75 | 0.05 / 0.90 |
| t10 bn | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.01 / 0.78 | 0.07 / 0.92 |
| t11 bn † | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.32 | 0.00 / 0.40 |
| t13 bn | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.02 / 0.84 | 0.10 / 0.95 |
| t2 bn | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.04 / 0.61 | 0.22 / 0.86 |
| t2 en | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.55 | 0.02 / 0.80 |
| t4b bn | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.03 | 0.00 / 0.54 | 0.00 / 0.52 |
| t5 en | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.62 | 0.01 / 0.87 | 0.01 / 0.82 |
| t6b bn | 0.00 / 0.00 | 0.00 / 0.00 | 0.05 / 0.98 | 0.65 / 1.00 | 0.62 / 1.00 |
| t6b en | 0.00 / 0.00 | 0.00 / 0.00 | 0.05 / 0.98 | 0.97 / 1.00 | 0.98 / 1.00 |
| t7 bn † | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.71 | 0.00 / 0.77 |
| t9 bl | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.45 | 0.00 / 0.54 |
| t9 bn | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.14 / 0.93 | 0.25 / 0.98 |
| t9 en | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | 0.09 / 0.91 | 0.19 / 0.98 |
- C base box, A1 pass band_low: max P(C <= A1) over keys, references and volumes = 1.000 (t6b en, A1-big-lab-small, Q = 1e+07); cells with P > 0.5: 38 of 170.
- C low-cost box, A1 pass band_low: max P(C <= A1) over keys, references and volumes = 1.000 (t6b en, A1-big-lab-small, Q = 1e+07); cells with P > 0.5: 30 of 170.
- C base box, A1 pass band_high: max P(C <= A1) over keys, references and volumes = 1.000 (t6b en, A1-big-lab-small, Q = 1e+07); cells with P > 0.5: 23 of 170.
- C low-cost box, A1 pass band_high: max P(C <= A1) over keys, references and volumes = 1.000 (t6b en, A1-big-lab-small, Q = 1e+07); cells with P > 0.5: 19 of 170.
- Sensitivity `cheapest_per_success` (C base box, A1 pass band_low): cells with P > 0.5: 41 of 170 (main 38).
- Sensitivity `with_thinking_runs`: cells with P > 0.5: 34 of 170 (main 38).

## 3. Crossover volume Q* (C base box vs A1, A1 pass band_low, C rule best_pass, think_false_only)

Q* = first monthly volume (C tasks) at which C cost per success <= A1, with step costs (k boxes). Percentiles over all draws; `no_crossover` = the percentile falls among draws where A1 is cheaper at every volume.

| Key | A1 reference | share no crossover | p05 | p50 | p95 |
|---|---|---|---|---|---|
| t1 bn | A1-cheapest | 0.994 | no_crossover | no_crossover | no_crossover |
| t1 bn | A1-big-lab-small | 0.309 | 1.03982e+06 | 2.34728e+06 | no_crossover |
| t1 bn_latn | A1-cheapest | 0.893 | 4.90432e+06 | no_crossover | no_crossover |
| t1 bn_latn | A1-big-lab-small | 0.039 | 1.01846e+06 | 2.03272e+06 | 1.55381e+07 |
| t1 en | A1-cheapest | 0.986 | no_crossover | no_crossover | no_crossover |
| t1 en | A1-big-lab-small | 0.193 | 1.39607e+06 | 2.96169e+06 | no_crossover |
| t10 bl † | A1-cheapest | 0.882 | 1.84635e+07 | no_crossover | no_crossover |
| t10 bl † | A1-big-lab-small | 0.045 | 3.9481e+06 | 7.40404e+06 | 1.405e+08 |
| t10 bn | A1-cheapest | 0.851 | 1.41344e+07 | no_crossover | no_crossover |
| t10 bn | A1-big-lab-small | 0.035 | 3.7491e+06 | 7.03085e+06 | 3.52854e+07 |
| t11 bn † | A1-cheapest | 0.996 | no_crossover | no_crossover | no_crossover |
| t11 bn † | A1-big-lab-small | 0.419 | 3.10677e+06 | 1.61573e+07 | no_crossover |
| t13 bn | A1-cheapest | 0.808 | 1.18291e+07 | no_crossover | no_crossover |
| t13 bn | A1-big-lab-small | 0.024 | 3.36883e+06 | 6.3257e+06 | 1.99929e+07 |
| t2 bn | A1-cheapest | 0.630 | 1.03873e+07 | no_crossover | no_crossover |
| t2 bn | A1-big-lab-small | 0.065 | 4.8042e+06 | 9.00953e+06 | no_crossover |
| t2 en | A1-cheapest | 0.954 | no_crossover | no_crossover | no_crossover |
| t2 en | A1-big-lab-small | 0.110 | 4.67399e+06 | 9.34512e+06 | no_crossover |
| t4b bn | A1-cheapest | 0.999 | no_crossover | no_crossover | no_crossover |
| t4b bn | A1-big-lab-small | 0.340 | 1.0887e+06 | 2.74465e+06 | no_crossover |
| t5 en | A1-cheapest | 0.985 | no_crossover | no_crossover | no_crossover |
| t5 en | A1-big-lab-small | 0.101 | 326053 | 681977 | no_crossover |
| t6b bn | A1-cheapest | 0.248 | 1.00396e+06 | 2.13992e+06 | no_crossover |
| t6b bn | A1-big-lab-small | 0.000 | 221624 | 423433 | 861591 |
| t6b en | A1-cheapest | 0.009 | 987040 | 1.91455e+06 | 4.04272e+06 |
| t6b en | A1-big-lab-small | 0.000 | 223373 | 420936 | 834868 |
| t7 bn † | A1-cheapest | 0.992 | no_crossover | no_crossover | no_crossover |
| t7 bn † | A1-big-lab-small | 0.140 | 1.55119e+06 | 3.18241e+06 | no_crossover |
| t9 bl | A1-cheapest | 0.990 | no_crossover | no_crossover | no_crossover |
| t9 bl | A1-big-lab-small | 0.306 | 2.41013e+06 | 5.35055e+06 | no_crossover |
| t9 bn | A1-cheapest | 0.594 | 7.6139e+06 | no_crossover | no_crossover |
| t9 bn | A1-big-lab-small | 0.006 | 2.20322e+06 | 4.15164e+06 | 8.23038e+06 |
| t9 en | A1-cheapest | 0.674 | 8.46386e+06 | no_crossover | no_crossover |
| t9 en | A1-big-lab-small | 0.010 | 2.44172e+06 | 4.60243e+06 | 9.12928e+06 |

Sensitivity `cheapest_per_success` (vs A1-cheapest): median share with no crossover 0.541 (main 0.893); keys with a finite p50 8 (main 2).
Sensitivity `with_thinking_runs` (C base vs A1-big-lab-small, p50): t2 bn no_crossover (main 9.00953e+06); t2 en no_crossover (main 9.34512e+06).

## 4. Convergence (C rule best_pass, think_false_only)

ST of the top-5 parameters (ranked at N = 1024) recomputed with an independent N = 512 sample (seed 1042, so it does not reuse rows of the main sample; choice accepted by the lead 2-Nov-2026): largest absolute difference 0.093 (t2 bn, log_C_base_over_A1_bls_full, api_price_multiplier); median 0.004 over 340 comparisons.
- A1_cheapest_cps: max 0.088 (t1 bn, api_price_multiplier)
- C_base_cps_Q: max 0.018 (t2 bn, life_years)
- C_base_cps_full: max 0.011 (t2 bn, utilization_cap)
- log_C_base_over_A1_bls_full: max 0.093 (t2 bn, api_price_multiplier)
- Top-ranked parameter identical at N = 1024 and N = 512 in 68 of 68 key x target groups (among the N-ranked top 5). The A1-driven targets move most through the lognormal API price multiplier (heavy right tail).

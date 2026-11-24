# Feasibility maps (RQ3), 2 Nov 2026

Written by `feasibility_maps.py` on 2026-11-02 05:01 (7 s; 90186 grid rows). Deterministic grids on the cost engine: volume Q (26 log-spaced points, 1e3-1e8 tasks/month) x one driver at a time (FX, gamma, energy = tariff multiplier x alpha x diesel, capex multiplier, A1 price multiplier); every other input at base (Track 1 + 2-Nov-2026 web inputs; C on tariff `office_commercial`). Cell = cheapest cost per successful task at equal quality: A1 pass = band_low (best local pass rate) and, under the main C rule `best_pass`, each C box runs the model with the best pass rate for the key (ties -> lower cost per success), so both sides have the same pass rate. Sensitivity `cheapest_per_success` (cheapest C model per success) is in the CSVs (column c_model_rule) and in one line per section. All costs BDT. Tables: `results/feasibility_map_grid.csv`, `results/feasibility_breakeven.csv`, `results/feasibility_cost_curves.csv`; figures: `make_rq3_figures.py`.

**Think basis, main `think_false_only`:** the C model choice and the A1 band_low pass use thinking-off runs only, because A1 is billed without thinking tokens in the base case (crediting thinking-on quality would mix bases). Sensitivity `with_thinking_runs` (thinking runs allowed; column think_basis) changes 2 key(s): t2 bn: C base gemma4_e4b (0.583) -> qwen3p5_4b (think) (0.667); t2 en: C base qwen3p5_9b (0.8) -> qwen3p5_4b (think) (0.833).

**† c_quality_flag = quality_limited**: best local pass rate below 0.5 (ASSUMPTION, reporting threshold only; nothing is excluded): t10 bl 0.40, t11 bn 0.43, t7 bn 0.04.

t12 bn2en, t12 en2bn, t3 bn (multi_passage_~1200tok), t3 en (multi_passage_~1200tok), t3 bn (single), t3 en (single): NA (no item pass rule, so no cost per success; one NA row each).

## 1. Which option wins where (C rule best_pass, think_false_only)

Base column: winner by volume range at base. Share columns: cells won over all driver grids (FX, gamma, energy, capex, A1 price).

| Key | Winner at base (tasks/month) | A1-cheapest | A1-big-lab-small | C base box | C low-cost box |
|---|---|---|---|---|---|
| t1 bn | A1-cheapest (1e+03-1e+08) | 100% | 0% | 0% | 0% |
| t1 bn_latn | A1-cheapest (1e+03-1e+08) | 100% | 0% | 0% | 0% |
| t1 en | A1-cheapest (1e+03-1e+08) | 100% | 0% | 0% | 0% |
| t10 bl † | A1-cheapest (1e+03-1e+08) | 100% | 0% | 0% | 0% |
| t10 bn | A1-cheapest (1e+03-1e+08) | 100% | 0% | 0% | 0% |
| t11 bn † | A1-cheapest (1e+03-1e+08) | 100% | 0% | 0% | 0% |
| t13 bn | A1-cheapest (1e+03-1e+08) | 100% | 0% | 0% | 0% |
| t2 bn | A1-cheapest (1e+03-1e+08) | 100% | 0% | 0% | 0% |
| t2 en | A1-cheapest (1e+03-1e+08) | 100% | 0% | 0% | 0% |
| t4b bn | A1-cheapest (1e+03-1e+08) | 100% | 0% | 0% | 0% |
| t5 en | A1-cheapest (1e+03-1e+08) | 100% | 0% | 0% | 0% |
| t6b bn | A1-cheapest (1e+03-1e+07); C base box (1.6e+07-1.6e+07); A1-cheapest (2.5e+07-4e+07); C base box (6.3e+07-1e+08) | 89% | 0% | 11% | 0% |
| t6b en | A1-cheapest (1e+03-1.6e+06); C low-cost box (2.5e+06-2.5e+06); C base box (4e+06-6.3e+06); C low-cost box (1e+07-1e+07); C base box (1.6e+07-1e+08) | 66% | 0% | 27% | 8% |
| t7 bn † | A1-cheapest (1e+03-1e+08) | 100% | 0% | 0% | 0% |
| t9 bl | A1-cheapest (1e+03-1e+08) | 100% | 0% | 0% | 0% |
| t9 bn | A1-cheapest (1e+03-1e+08) | 100% | 0% | 0% | 0% |
| t9 en | A1-cheapest (1e+03-1e+08) | 100% | 0% | 0% | 0% |

A1-big-lab-small wins 0 cells under any variant (it is never cheaper than A1-cheapest at equal pass rate).
Sensitivity `cheapest_per_success`: a C box wins 4.6% of all grid cells (main 2.7%).
Sensitivity `with_thinking_runs`: a C box wins 2.7% of all grid cells (main 2.7%).

## 2. Break-even A1 multiplier (C full-load cost per success / A1 cost per success, A1 pass band_low, C rule best_pass, think_false_only)

The factor by which A1 would have to rise for the C box at full load to match it (below 1: C at full load is already cheaper). Q* = first volume at which C base box <= A1 at base (step costs). band_high values are in the CSV.

| Key | C base vs A1-cheapest | C low-cost vs A1-cheapest | C base vs A1-big-lab-small | C low-cost vs A1-big-lab-small | Q* C base vs A1-cheapest | Q* C base vs A1-big-lab-small |
|---|---|---|---|---|---|---|
| t1 bn | 4.24 | 5.44 | 1.2 | 1.54 | none | none |
| t1 bn_latn | 2.46 | 3.23 | 0.7 | 0.921 | none | 2.57e+06 |
| t1 en | 3.63 | 4.83 | 1.03 | 1.37 | none | 6.72e+06 |
| t10 bl † | 2.81 | 2.89 | 0.816 | 0.84 | none | 9.68e+06 |
| t10 bn | 2.63 | 2.7 | 0.766 | 0.785 | none | 9.19e+06 |
| t11 bn † | 4.82 | 4.99 | 1.42 | 1.47 | none | none |
| t13 bn | 2.41 | 2.5 | 0.706 | 0.731 | none | 8.25e+06 |
| t2 bn | 1.92 | 1.86 | 0.887 | 0.862 | none | 1.18e+07 |
| t2 en | 3.09 | 3.21 | 0.923 | 0.958 | none | 1.18e+07 |
| t4b bn | 4.88 | 6.68 | 1.22 | 1.67 | none | none |
| t5 en | 3.52 | 4.96 | 0.862 | 1.21 | none | 8.44e+05 |
| t6b bn | 1.12 | 1.43 | 0.261 | 0.334 | 1.14e+07 | 5.45e+05 |
| t6b en | 0.528 | 0.679 | 0.122 | 0.157 | 2.46e+06 | 5.48e+05 |
| t7 bn † | 4.13 | 5.38 | 0.954 | 1.24 | none | 3.97e+06 |
| t9 bl | 4.2 | 4.54 | 1.24 | 1.34 | none | none |
| t9 bn | 1.79 | 1.94 | 0.526 | 0.573 | none | 5.4e+06 |
| t9 en | 1.96 | 2.13 | 0.577 | 0.626 | none | 5.99e+06 |

Sensitivity `cheapest_per_success`: median break-even multiplier, C base vs A1-cheapest, 1.63 (main 2.81).
Sensitivity `with_thinking_runs` (C base vs A1-cheapest / vs A1-big-lab-small): t2 bn 256 / 104 (main 1.92 / 0.887); t2 en 396 / 118 (main 3.09 / 0.923).

## 3. Required throughput to match A1 (tasks/s) vs C throughput

B: F_B / (A1 cost per task x 3600 x 730 x u_cap), F_B = fixed cost without energy (lower bound; B_rtxpro6000_inhouse 104527 BDT/month, B_rtxpro6000_colo 134527 BDT/month). **A2 rented 24/7** (shown): price per GPU-hour x gamma x FX / (A1 cost per task x 3600 x u_cap 0.7): you pay for 730 h and do useful work in u_cap of them, as for B. **A2 on-demand matched to load** (lower bound, in the CSV) = the 24/7 value x u_cap. A2 prices (choices accepted by the lead 2-Nov-2026): the cheapest region-specific on-demand row per GPU family, price per GPU-hour = row price / GPUs per server (A100 and H100 rows are 8-GPU servers), the RTX PRO 6000 quarter-GPU slice excluded: L4 = Google Cloud/g2-standard-4, asia-south1 Mumbai, NVIDIA L4, 1 GPU/server, region-specific (Mumbai) (0.7358 USD/GPU-h); L40S = AWS/g6e.xlarge, ap-south-1 Mumbai, NVIDIA L40S, 1 GPU/server, region-specific (Mumbai) (2.235 USD/GPU-h); A100 80GB = AWS/p4de.24xlarge, ap-southeast-1 Singapore, NVIDIA A100 80GB, 8 GPU/server, region-specific (Singapore) (4.11706 USD/GPU-h); H100 = AWS/p5.48xlarge, ap-south-1 Mumbai, NVIDIA H100 80GB, 8 GPU/server, region-specific (Mumbai) (8.256 USD/GPU-h); RTX PRO 6000 = Azure/Standard_NC144ds_xl_RTXPRO6000BSE_v6, Southeast Asia (Singapore), NVIDIA RTX PRO 6000 Blackwell, 1 GPU/server, region-specific (Singapore) (8.932 USD/GPU-h). C: k=1 tasks/s of the C base box model under the main rule (measured RTX 3080 Ti speed). A1 cost per task does not depend on the pass band.

**vs A1-cheapest**

| Key | A1 BDT/task | B inhouse | B colo | A2 L4 24/7 | A2 L40S 24/7 | A2 A100 80GB 24/7 | A2 H100 24/7 | A2 RTX PRO 6000 24/7 | C base k=1 |
|---|---|---|---|---|---|---|---|---|---|
| t1 bn | 0.00252 | 22.6 | 29.1 | 16.5 | 50.3 | 92.6 | 186 | 201 | 1.19 |
| t1 bn_latn | 0.00247 | 23 | 29.7 | 16.9 | 51.3 | 94.5 | 189 | 205 | 2.08 |
| t1 en | 0.00185 | 30.7 | 39.4 | 22.5 | 68.2 | 126 | 252 | 273 | 1.91 |
| t10 bl † | 0.000617 | 92.1 | 119 | 67.5 | 205 | 378 | 758 | 820 | 6.45 |
| t10 bn | 0.00065 | 87.4 | 112 | 64 | 194 | 358 | 718 | 777 | 6.52 |
| t11 bn † | 0.000856 | 66.4 | 85.4 | 48.6 | 148 | 272 | 546 | 590 | 2.94 |
| t13 bn | 0.000729 | 77.9 | 100 | 57.1 | 173 | 319 | 640 | 693 | 6.36 |
| t2 bn | 0.000807 | 70.4 | 90.7 | 51.6 | 157 | 289 | 579 | 627 | 7.22 |
| t2 en | 0.000564 | 101 | 130 | 73.9 | 224 | 413 | 829 | 897 | 7.02 |
| t4b bn | 0.00215 | 26.4 | 34 | 19.4 | 58.8 | 108 | 217 | 235 | 1.23 |
| t5 en | 0.00679 | 8.37 | 10.8 | 6.13 | 18.6 | 34.3 | 68.8 | 74.4 | 0.544 |
| t6b bn | 0.00911 | 6.24 | 8.03 | 4.57 | 13.9 | 25.6 | 51.3 | 55.5 | 1.24 |
| t6b en | 0.00877 | 6.48 | 8.33 | 4.74 | 14.4 | 26.5 | 53.2 | 57.6 | 2.65 |
| t7 bn † | 0.00133 | 42.6 | 54.8 | 31.2 | 94.8 | 175 | 350 | 379 | 2.28 |
| t9 bl | 0.0011 | 51.6 | 66.4 | 37.8 | 115 | 211 | 424 | 459 | 2.64 |
| t9 bn | 0.00113 | 50.2 | 64.6 | 36.8 | 112 | 206 | 413 | 446 | 5.63 |
| t9 en | 0.00102 | 55.7 | 71.7 | 40.8 | 124 | 228 | 458 | 496 | 5.68 |

**vs A1-big-lab-small**

| Key | A1 BDT/task | B inhouse | B colo | A2 L4 24/7 | A2 L40S 24/7 | A2 A100 80GB 24/7 | A2 H100 24/7 | A2 RTX PRO 6000 24/7 | C base k=1 |
|---|---|---|---|---|---|---|---|---|---|
| t1 bn | 0.00889 | 6.39 | 8.23 | 4.68 | 14.2 | 26.2 | 52.5 | 56.8 | 1.19 |
| t1 bn_latn | 0.00866 | 6.56 | 8.44 | 4.81 | 14.6 | 26.9 | 53.9 | 58.4 | 2.08 |
| t1 en | 0.00654 | 8.69 | 11.2 | 6.37 | 19.3 | 35.6 | 71.4 | 77.3 | 1.91 |
| t10 bl † | 0.00212 | 26.8 | 34.5 | 19.6 | 59.6 | 110 | 220 | 238 | 6.45 |
| t10 bn | 0.00223 | 25.4 | 32.7 | 18.6 | 56.6 | 104 | 209 | 226 | 6.52 |
| t11 bn † | 0.00291 | 19.5 | 25.1 | 14.3 | 43.4 | 80 | 160 | 174 | 2.94 |
| t13 bn | 0.00249 | 22.8 | 29.4 | 16.7 | 50.8 | 93.6 | 188 | 203 | 6.36 |
| t2 bn | 0.0027 | 21.1 | 27.1 | 15.4 | 46.9 | 86.3 | 173 | 187 | 7.22 |
| t2 en | 0.00189 | 30.1 | 38.7 | 22 | 67 | 123 | 247 | 268 | 7.02 |
| t4b bn | 0.00861 | 6.6 | 8.49 | 4.83 | 14.7 | 27 | 54.2 | 58.7 | 1.23 |
| t5 en | 0.0277 | 2.05 | 2.64 | 1.5 | 4.56 | 8.4 | 16.8 | 18.2 | 0.544 |
| t6b bn | 0.039 | 1.46 | 1.88 | 1.07 | 3.24 | 5.97 | 12 | 13 | 1.24 |
| t6b en | 0.0379 | 1.5 | 1.93 | 1.1 | 3.34 | 6.15 | 12.3 | 13.3 | 2.65 |
| t7 bn † | 0.00577 | 9.84 | 12.7 | 7.21 | 21.9 | 40.3 | 80.9 | 87.5 | 2.28 |
| t9 bl | 0.00374 | 15.2 | 19.6 | 11.1 | 33.8 | 62.3 | 125 | 135 | 2.64 |
| t9 bn | 0.00384 | 14.8 | 19 | 10.8 | 32.9 | 60.7 | 122 | 132 | 5.63 |
| t9 en | 0.00347 | 16.4 | 21.1 | 12 | 36.5 | 67.2 | 135 | 146 | 5.68 |

Sensitivity `cheapest_per_success`: median C base k=1 throughput 5.89 tasks/s (main 2.65); B and A2 requirements do not depend on the C rule or the think basis.

## 4. Where data residency flips the answer (C rule best_pass, think_false_only)

Residency-constrained cell = cheapest C option (A1 / A2 excluded). Flipped = unconstrained winner is an A1 API. Premium = residency winner / unconstrained winner cost per success at base, equal quality.

| Key | Flipped cells (all grids) | Residency winner at base (tasks/month) | Premium at 1e5 | Premium at 1e7 |
|---|---|---|---|---|
| t1 bn | 100% | C low-cost box (1e+03-1e+06); C base box (1.6e+06-1e+08) | 61.6x | 4.1x |
| t1 bn_latn | 100% | C low-cost box (1e+03-1.6e+06); C base box (2.5e+06-2.5e+06); C low-cost box (4e+06-4e+06); C base box (6.3e+06-1e+08) | 62.1x | 2.52x |
| t1 en | 100% | C low-cost box (1e+03-1.6e+06); C base box (2.5e+06-1e+08) | 82.7x | 3.47x |
| t10 bl † | 100% | C low-cost box (1e+03-6.3e+06); C base box (1e+07-1e+07); C low-cost box (1.6e+07-1e+08) | 247x | 3.33x |
| t10 bn | 100% | C low-cost box (1e+03-6.3e+06); C base box (1e+07-1e+07); C low-cost box (1.6e+07-1e+08) | 234x | 3.16x |
| t11 bn † | 100% | C low-cost box (1e+03-2.5e+06); C base box (4e+06-4e+06); C low-cost box (6.3e+06-6.3e+06); C base box (1e+07-1.6e+07); C low-cost box (2.5e+07-1e+08) | 180x | 4.83x |
| t13 bn | 100% | C low-cost box (1e+03-6.3e+06); C base box (1e+07-1e+07); C low-cost box (1.6e+07-1e+08) | 209x | 2.82x |
| t2 bn | 100% | C low-cost box (1e+03-1.6e+07); C base box (2.5e+07-2.5e+07); C low-cost box (4e+07-1e+08) | 189x | 1.89x |
| t2 en | 100% | C low-cost box (1e+03-6.3e+06); C base box (1e+07-1e+07); C low-cost box (1.6e+07-1.6e+07); C base box (2.5e+07-2.5e+07); C low-cost box (4e+07-1e+08) | 271x | 3.91x |
| t4b bn | 100% | C low-cost box (1e+03-1e+06); C base box (1.6e+06-1e+08) | 71.7x | 4.88x |
| t5 en | 100% | C low-cost box (1e+03-4e+05); C base box (6.3e+05-1e+08) | 22.9x | 3.12x |
| t6b bn | 89% | C low-cost box (1e+03-1e+06); C base box (1.6e+06-1.6e+06); C low-cost box (2.5e+06-2.5e+06); C base box (4e+06-1e+08) | 17x | 1.12x |
| t6b en | 66% | C low-cost box (1e+03-2.5e+06); C base box (4e+06-6.3e+06); C low-cost box (1e+07-1e+07); C base box (1.6e+07-1e+08) | 17.4x | 1x |
| t7 bn † | 100% | C low-cost box (1e+03-1.6e+06); C base box (2.5e+06-1e+08) | 115x | 4.61x |
| t9 bl | 100% | C low-cost box (1e+03-2.5e+06); C base box (4e+06-4e+06); C low-cost box (6.3e+06-4e+07); C base box (6.3e+07-1e+08) | 140x | 5.08x |
| t9 bn | 100% | C low-cost box (1e+03-6.3e+06); C base box (1e+07-1.6e+07); C low-cost box (2.5e+07-2.5e+07); C base box (4e+07-4e+07); C low-cost box (6.3e+07-6.3e+07); C base box (1e+08-1e+08) | 135x | 1.85x |
| t9 en | 100% | C low-cost box (1e+03-6.3e+06); C base box (1e+07-1.6e+07); C low-cost box (2.5e+07-2.5e+07); C base box (4e+07-4e+07); C low-cost box (6.3e+07-1e+08) | 150x | 2.05x |

Sensitivity `cheapest_per_success`: median premium 152x at 1e5 and 2.52x at 1e7 (main 135x and 3.16x).
Sensitivity `with_thinking_runs` (premium at 1e5 / 1e7): t2 bn 294x / 225x (main 189x / 1.89x); t2 en 425x / 349x (main 271x / 3.91x).

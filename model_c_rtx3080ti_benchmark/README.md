# Model C benchmark suite (RTX 3080 Ti, Ollama)

Track 2 measurement suite (T2.1 power/thermal, T2.2 throughput). Primary deliverable:
`results/model_c_parameters.csv` (Track 3 handoff). Full spec: `../prompt.txt`.

## Setup
```
pip install -r requirements.txt
# optional: Bangla ROUGE + easyocr (see comments in requirements.txt)
```
FLORES+ and the Gemma tokenizers are license-gated on Hugging Face: accept their terms and `hf auth login`,
otherwise they are skipped and logged.

## Execution order (Section 12)
```
python verify_env.py --pull                     # manifest; resolve + pull tags; stop if a core model is missing
python run_tasks.py --dry-run                   # plan, query count, wall-clock estimate (aborts if > max_total_queries)
python load_public_datasets.py                  # sampled caches only (hf_slice_cache/ + sample_manifest.json)
python calibrate_energy.py --smoke --idle-s 5   # smoke: one L2 cell
python run_tasks.py --smoke --idle-s 5          # smoke: N=2, LFM3-1.7B + LFM3-VL-2B, all applicable tasks
python analyze_and_export.py --smoke
python tokenizer_study.py                       # Layer 1 (CPU)
python calibrate_energy.py                      # Layer 2: length, thinking, VL, context sweep
python calibrate_energy.py --parts concurrency --manage-ollama   # Layer 2: k in {1,4,8} (restarts ollama serve)
python run_tasks.py                             # Layer 3 pilot
python easyocr_baseline.py                      # Layer 3 classical OCR baseline
python analyze_and_export.py                    # Layer 4
```

### Bangladesh task set (added 1 Nov 2026)
```
python tests/test_new_tasks.py                  # metric/parser unit tests (synthetic strings)
python load_public_datasets.py --tasks t4b,t6b,t7,t8,t9,t10,t11,t12,t13   # sampled rows only (+ manifest)
python load_public_datasets.py --tasks t1,t5    # re-sample at N=30 (prefix-stable: first 16 row IDs unchanged)
python run_tasks.py --dry-run                   # planned / done / NEW per row and per task; cap + NEW-only wall clock
python run_tasks.py --smoke --idle-s 5 --tasks t4b,t6b,t7,t8,t9,t10,t11,t12,t13 [--models gemma4_e4b,...]
python rescore_t3.py --smoke; python analyze_and_export.py --smoke
python run_tasks.py                             # main L3 (resume skips the 1,744 done keys) -- launched by the lead
python rescore_t3.py                            # T3 ROUGE-L (whitespace) + chrF, en and bn -> results/t3_rescored.csv
python analyze_and_export.py
```

## Files
| File | Role |
|---|---|
| `config.yaml` | hardware, caps, models, tasks, decoding, calibration grid (physics only) |
| `economics_scenarios.yaml`, `published_reference.csv` | user-filled templates, read only by analysis |
| `bench_common.py`, `session.py`, `prompts.py` | shared helpers: raw-log writer, Ollama client, request/telemetry session, prompt templates |
| `verify_env.py` | `results/run_manifest.json`; tag/dataset/tokenizer resolution |
| `load_public_datasets.py` | sampled loading + caching |
| `tokenizer_study.py` | Layer 1 |
| `gpu_telemetry.py` | NVML energy counter + 100 ms sampler |
| `calibrate_energy.py` | Layer 2 |
| `run_tasks.py` | Layer 3 + suite dry-run |
| `easyocr_baseline.py` | Layer 3 OCR baseline |
| `metrics.py` | scoring |
| `rescore_t3.py` | offline T3 re-score (streams `responses.jsonl` read-only -> `results/t3_rescored.csv`) |
| `tests/test_new_tasks.py` | unit tests for the new metrics, parsers and plan plumbing |
| `feasibility_maps.py` | RQ3 feasibility grids and break-even table (reuses the `cost_model_4opt.py` engine) |
| `tests/test_cost_model_4opt.py`, `tests/test_rq3_mc_feasibility.py` | four-option cost model unit tests (synthetic values) |
| `inspect_row.py` | one-row debugging (`--file f --row k --trunc 200`) |
| `analyze_and_export.py` | Layer 4 |

## Notes on design choices
- Raw logs (`results/raw/requests.csv`) carry physics only; extra columns beyond Section 9:
  `t_think_method, subgroup, telemetry_source, batch_id, batch_wall_s, energy_attribution, t_start_unix,
  t_end_unix, score2, score2_metric, pred_label, gold_label, input_construction, think_supported`.
- L2 prompts start with a fixed-width nonce so Ollama's prefix cache cannot shrink `prompt_eval_count`.
  VL image-token calibration reloads the model before each request for the same reason.
- L2 length grid uses one `num_ctx` (8192) per model session so `num_ctx` never forces a mid-grid reload.
- Concurrency sweep: batch NVML energy is split equally over the k requests. OLS is fitted at k=1 only
  (k>1 has a single cell); cost at k>1 uses headline-ratio scaling, labelled in `cost_scenarios.csv`.
- L3 `prompt_eval_count` may exclude prefix-cached template tokens (Ollama behaviour); token-cost analysis
  uses Layer 1 fertility and the L2 fit, not L3 counts.
- T5 is not run for OCR-only models (plain text output cannot be scored by the T5 JSON parser) -> NA.
- Model C pass rates for cost-per-success use accuracy-type tasks only (T1, T2, T6).
- Smoke runs write to `results/smoke/` so N=2 rows never enter the pilot fits.
- T2 re-run (29 Oct 2026): the pilot used T2 `num_predict` 32, which truncated LFM3-1.7B / LFM3-VL-2B (82 and
  96 of 120 rows) and gemma4:12b (12 of 120) while they restated the question. `num_predict` was raised to 256 and
  the thinking-off T2 rows of those three models were re-run (temperature 0, seed 42; other models never reached
  32 tokens, so their rows are unchanged). Pre-re-run raw logs: `results/archive/raw_before_t2_rerun_20261029/`.
  The 22 empty LFM3-1.7B answers (EOS after 1 token) are model behaviour and stay as parse failures.
- Lower-bound cost scenarios (29 Oct 2026): `alpha_backup_share` includes 0.0 (grid only; `t_blended` then needs
  no generator inputs) and `k_wall` is 1.0 (GPU board only), both labelled SCENARIO in `economics_scenarios.yaml`.
  A `wall_meter_csv` replaces the 1.0 with a measured value.
- Layer 4 takes k=1 parameters from the length-grid OLS only (`fit_kind=length_grid_ols`); the k=1
  concurrency cell is the denominator of the k>1 headline-ratio scaling, never a replacement for the fit.

## Bangladesh task set (1 Nov 2026; `planning/Final_Plan_and_Team_Requests.md` Section 2)
Config: per-dataset `sample_size` (+ `lang_sample_size`, which can only lower N for one language), `models:` (task runs
only on those keys; text models never get image tasks, OCR-only models only plain transcription) and `think: false`.
No thinking runs for new tasks; existing tasks gain no thinking items (think prefix stays 4).

| Task | Dataset | Languages (raw `language`) | N/lang | Models | Score / score2 |
|---|---|---|---|---|---|
| t4b printed OCR | sarvamai/indic-ocr-bench test, Bengali | bn | 30 | VL x4 + glm_ocr | CER (graphemes, NFC) / WER |
| t6b knit-fabric fault | fabricfaultdetection/isl test, single-class images | en, bn prompts (same images) | 20 | VL x4 | accuracy; macro-F1, macro recall (aggregate) |
| t7 handwritten lines | swapnillo/BN-HTR, class=='line', first 2 row groups | bn | 30 | VL x4 + glm_ocr | CER / WER |
| t8 form key -> value | Mausul/bafco KIE | bn, en | 30 | VL x4 | token F1 / exact match |
| t9 bank intent | Badhon/BankChatIntent test.csv (mx dropped) | bn, bl, en | 30 | text x4 | accuracy; macro-F1 (aggregate) |
| t10 sentiment | BnSentMix (bl) + SentNoB Test (bn) | bl, bn | 30 | text x4 | accuracy; macro-F1 (aggregate) |
| t11 Bar Council | momahadi bar exam 2022+2023 Bangla | bn | 30 | text x4 | accuracy |
| t12 translation | davidstap/NTREX newstest2019 (line i <-> line i) | en2bn, bn2en | 20 | text x4 | chrF (0-100) |
| t13 BD knowledge | CohereLabs/include-base-44 Bengali, country=Bangladesh | bn | 30 | text x4 | accuracy |

VL x4 = lfm3_vl_2b, qwen3p5_4b, gemma4_e4b, gemma4_12b; text x4 = lfm3_1p7b, gemma4_e4b, qwen3p5_4b, gemma4_12b.
Existing tasks: t1 en/bn 16 -> 30 (bn_latn stays 16), t5 16 -> 30; t2/t3/t4/t6 unchanged (t4, t6 = appendix).

- Sampling is prefix-stable (seeded permutations / round-robin over strata / fixed scan pools), so raising N only adds
  items. Verified 1 Nov: t1/t5 first 16 row IDs unchanged at N=30, and all 1,744 done L3 keys are in the new plan.
  Access methods per task are in the `load_public_datasets.py` docstring and in each manifest entry.
- t10 polarity mapping: BnSentMix 1/2/3 -> positive/negative/neutral, 4 (Mixed) excluded; SentNoB 1/2/0 ->
  positive/negative/neutral. bl rows contain no Bengali-script characters, bn rows do. Balanced 10 per polarity.
- t9 and t10 are balanced by label (round-robin), so accuracy is not the natural-distribution accuracy; macro-F1 is
  computed in `analyze_and_export.py` over the gold label set from the item-level `pred_label` / `gold_label`.
- t12 uses the `language` column for the direction (`en2bn`, `bn2en`; `subgroup` repeats it); the same 20 sentences
  go both ways. chrF follows the sacrebleu chrF2 definition (char 1-6, beta 2, whitespace excluded) after NFC.
- Prompts: instructions in the task language (bn -> Bangla, en -> English); Banglish (bl) strata use English
  instructions; OCR prompts stay in English as in T4 (glm-ocr keeps "Text Recognition:"). Label/MCQ tasks pass a JSON
  schema with an enum (`format`), as T1 does; parsers still accept free text.
- t8: keys repeated on a page and empty keys/values are dropped; one item per distinct form first. Pages are
  2,000-4,200 px and are downscaled to 1,600 px; in the smoke test gemma4_e4b and qwen3p5_4b answered "" on most
  items, so t8 may floor near 0 at this resolution.
- T3 re-score: `rescore_t3.py` writes ROUGE-L over whitespace tokens (NFC, lowercase, punctuation removed, no stemming;
  identical for en and bn) and chrF per row; `analyze_and_export.py` adds task_quality rows with metrics
  `rougeL_ws_{en,bn}` and `chrf_{en,bn}` (same model/think/subgroup keys as the original T3 rows). Raw logs are untouched.
- Dry run: TOTAL counts all planned L2 + L3 queries including done ones (the spec cap rule, unchanged); the NEW line is
  what a resumed run executes, and the wall-clock budget check applies to NEW queries only.

## Four-option cost model (`cost_model_4opt.py`, added 1 Nov 2026)
Economics only (no GPU, no model calls; reads summary CSVs, never `results/raw/`). Compares A1 offshore API (per token),
A2 rented cloud GPU (per server-hour), B owned/colocated server and C the measured local box, per model x task x
language, in BDT per successful task (also per task, per 1M tasks, and per 1M tokens within one tokenizer).
```
python pass_rates_4opt.py                       # item pass rates (streams results/raw/requests.csv read-only)
python cost_model_4opt.py [--mc N] [--mc-check M] [--seed 42]
python tests/test_cost_model_4opt.py            # unit tests (synthetic values only)
```

### RQ3: global sensitivity and feasibility maps (2 Nov 2026)
Use the project venv (`.venv\Scripts\python.exe`, the one the tests use). Settings: `inputs/cost_inputs_4opt.yaml` block `rq3`
(targets, volumes, grid axes, A2 / B references); distributions: `inputs/mc_distributions.yaml`.
```
python cost_model_4opt.py --mc 1024 --mc-check 512 --seed 42   # base outputs (unchanged) + Monte Carlo / Sobol (~1 min)
python feasibility_maps.py                                     # deterministic grids, break-even, cost curves (seconds)
python make_rq3_figures.py                                     # Pillow figures from the result CSVs only
python tests/test_rq3_mc_feasibility.py                        # staff_multiplier, volume MC, best-pass rule, formulas
```
- Targets: the headline keys (non-appendix task x subgroup x language). Four options per key, chosen once at base:
  A1-cheapest; A1-big-lab-small (cheapest of gpt-6-luna, claude-haiku-5-5, gemini-3.5-flash-lite that prices the task's
  modality); C base box (`headline.c_profile`); C low-cost box (`rq3.c_profile_low_cost`, RTX 5060 Ti).
- C model (`rq3.c_model_rule`, column `c_model_rule` in every RQ3 CSV): main `best_pass` = the best pass rate on that
  box for the key, ties to the lower cost per success, so C's pass rate equals the A1 band_low pass (equal quality);
  sensitivity `cheapest_per_success`. A1 pass = band_low (best local pass rate); band_high is also reported.
  Think basis (`rq3.think_basis`, column `think_basis`): main `think_false_only` (C candidates and the A1 band_low pass
  from thinking-off runs, since A1 is billed without thinking tokens); sensitivity `with_thinking_runs`. The base
  outputs keep the engine's own band_low (all runs), so their hashes do not change.
  `c_quality_flag` = quality_limited where the best local pass rate is below 0.50 (ASSUMPTION, reporting only).
- `--mc N`: per draw, cost per success at full load, C cost per success at Q = 1e4 / 1e5 / 1e6 / 1e7 tasks/month
  (boxes = ceil(Q / capacity)) and C / A1 ratios. Outputs (compact, no per-draw dumps): `mc_summary.csv`,
  `mc_prob_c_le_a1.csv` (P(C <= A1) by Q), `mc_crossover.csv` (Q* with step costs: p05 / p50 / p95, share with no
  crossover), `sobol_indices.csv` (S1, ST with bootstrap CIs on A1-cheapest cost per success, C base box at Q = 1e5 and at
  full load, log(C / A1-big-lab-small)), `mc_convergence.csv` (`--mc-check M`: top-5 ST at N vs an independent sample of
  size M, seed + 1000) and `mc_summary_<date>.md`. `staff_multiplier` scales each profile's own staff cost.
- `feasibility_maps.py`: volume (26 log points, 1e3-1e8) x FX / gamma / energy (tariff x alpha x diesel) / capex /
  A1 price; cell = cheapest option, plus a residency-constrained cell (C options only). Outputs
  `feasibility_map_grid.csv` (long format), `feasibility_breakeven.csv` (break-even A1 multiplier, base Q*, B and A2
  required throughput, C throughput at k=1), `feasibility_cost_curves.csv` (base cost per success vs volume with every
  box step) and `feasibility_summary_<date>.md`. A2 required throughput: `rented_24_7` = price x gamma x FX / (A1 cost
  per task x 3600 x u_cap) (main, as B) and `on_demand_matched_lb` (no u_cap, lower bound).
- `make_rq3_figures.py` (Pillow; matplotlib is not in the venv): `results/figures/fig_rq3_cost_vs_volume.png`,
  `fig_rq3_map_t6b_en.png`, `fig_rq3_sobol.png`, `fig_rq3_residency_premium.png` (2000 px wide, Segoe UI, main case).
- t3 and t12 have no item pass rule: their cost-per-success outputs are NA (code `no_item_pass_rule`).
Pass rules per task live in `inputs/task_registry.csv`; the `missing` column of each output holds short codes defined
in `missing_inputs_4opt.md`.

Web inputs (2 Nov 2026; `../planning/web_inputs/loading_decisions_2026-11-02.md`) are loaded into `inputs/` with status
labels WEB-OFFICIAL / WEB-RETAIL / WEB-SECONDARY / WEB-SNIPPET: 15 API models with image-token rules, gamma scenarios, two
C boxes (RTX 5080 base, RTX 5060 Ti bandwidth-scaled), the B server (in-house / colocation / L40S import), finance, wages
and minutes saved. Track 1 stays the base; Nov-2026 values form the scenario `current_2026_11`. The run also writes
`results/headline_costs_<date>.csv` / `.md` (A1 cheapest and flagship cost per success, C base box at 10k / 100k / 1M tasks
a month, crossover, payback, value per success).
Outputs in `results/`: `four_option_costs.csv` (base + one-at-a-time sensitivity variants, full-load and optional
volume-grid rows), `crossover_volumes.csv` (Q*, payback, NPV with the Income Tax Act 2023 WDV tax shield),
`archetype_feasibility.csv` (RQ3 quality / data-residency feasibility and RQ2 hurdle value per archetype),
`missing_inputs_4opt.md` (every NA traced to an input key), and when inputs exist `forecast_costs.csv` (2026-2031),
`mc_summary.csv`, `sobol_indices.csv` (Saltelli sampling; Saltelli 2010 S1, Jansen ST).

`inputs/` holds the templates; every leaf carries value + status + source, unknowns are null and propagate to NA.
| File | Content |
|---|---|
| `cost_inputs_4opt.yaml` | FX sensitivity, gamma components and lower bound, finance and tax depreciation rates, life / salvage / maintenance sensitivities, volume grid, Model C and A1 method switches, post-cut-off dated overrides (off) |
| `hardware_profiles.yaml` | B and C profiles: landed capex per component (CIF x (1 + TTI) + logistics, or BD retail), life, salvage, maintenance, staff, colocation |
| `gpu_rental_prices.csv` | A2 list prices copied from the team spreadsheet (accessed 1 Nov 2026) |
| `api_prices.csv`, `api_quality.csv` | A1 prices and pass rates (placeholders, null) |
| `server_performance.csv` | measured A2 / B throughput, energy and pass rates (header only) |
| `task_registry.csv` | task metadata (modality, published benchmark match); new task families are added here |
| `org_archetypes.yaml`, `returns_inputs.yaml` | six organisation archetypes; minutes saved, wages, optional fiscal block |
| `forecast_paths.yaml`, `mc_distributions.yaml` | annual change rates (low/base/high) and Monte Carlo distributions |

Shared Track 1 values (tariffs, diesel, alpha, PUE, k_wall, FX base 123.34, gamma base, utilization cap) are read from
`economics_scenarios.yaml`, which this module never edits; post-cut-off changes enter only as dated sensitivity cases.

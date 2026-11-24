# Missing inputs

Every NA in the exported tables traces to one of the inputs below. No typical/default values were substituted. Fill the input (economics_scenarios.yaml, published_reference.csv or config.yaml) and re-run `python analyze_and_export.py`.

| Missing input | Affected outputs |
|---|---|
| `anchor_calibration_model (config.yaml)` | anchor reproduction gap |
| `api_friction_gamma` | C_A_bdt, breakeven |
| `api_image_token_formulas` | T_img_A for image tasks (standard query is text-only, T_img_A=0) |
| `generator_om_bdt_per_kwh` | T_blended -> c_C, F_C, breakeven |
| `generator_sfc_l_per_kwh` | T_blended -> c_C, F_C, breakeven |
| `grid_tariff_bdt_per_kwh.large_industrial_mv_hv` | T_blended[large_industrial_mv_hv] |
| `hardware_capex_bdt_cif` | F_C, breakeven |
| `hardware_tti` | F_C, breakeven |
| `published_reference.csv (no rows)` | Model A costs, anchor comparison, breakeven |
| `throughput for gemma4_e4b k=1 (L2 not run)` | Q_max |
| `throughput for glm_ocr k=1 (L2 not run)` | Q_max |
| `throughput for lfm3_vl_2b k=1 (L2 not run)` | Q_max |

cost_scenarios.csv: 0/540 rows have c_C.

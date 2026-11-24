# Web-sourced inputs: base-value decisions (2 Nov 2026)

This file decides which web-sourced values (CSV files in this folder, all accessed 2 Nov 2026) enter the cost model, and with which label.

**Status labels:**
- `WEB-OFFICIAL`: provider or government page read.
- `WEB-RETAIL`: retailer product page read.
- `WEB-SECONDARY`: press, tax guide or aggregator.
- `WEB-SNIPPET`: search snippet only; used only inside ranges.
- `DERIVED`: computed from the above.
- `ASSUMPTION` / `SCENARIO`: the lead's choice.

**Rules:**
- Track 1 values frozen at 15 Sep 2026 stay the base case where they exist. Newer values enter as a dated "current (Nov 2026)" scenario.
- The team still verifies every web value (team list, Section 4).

## A1 offshore API

**Model set (15)**, from `api_prices_2026-11-02.csv`. The lead spot-checked the OpenAI, Anthropic and Google pages on 2 Nov 2026.

| Provider | Model | USD per 1M tokens, input / output |
|---|---|---|
| OpenAI | gpt-6-astra | 10 / 50 |
| | gpt-6.1-sol | 2 / 10 |
| | gpt-6-luna | 0.10 / 0.50 |
| Google | gemini-4-argon | 2 / 10 |
| | gemini-3.8-flash | 0.75 / 3.75 |
| | gemini-3.5-flash-lite | 0.30 / 2.50 |
| Anthropic | claude-fable-5-1 | 10 / 50 |
| | claude-opus-5-5 | 4 / 20 |
| | claude-sonnet-5-5 | 2 / 10 |
| | claude-haiku-5-5 | 0.10 / 0.50 (prompts ≤100K tokens) |
| DeepSeek | v4-pro | 1.32 / 3.96 (peak; off-peak half as a scenario) |
| | flash | 0.30 / 1.20 (peak) |
| Qwen (Singapore) | qwen3.8-max | 2 / 6 |
| | qwen3.7-plus | 0.40 / 1.60 |
| | qwen3.7-flash | 0.03 / 0.13 |

- Dropped: gpt-6.1-terra, gemini-2.5-flash-lite (legacy), qwen3.8-flash.
- **Announced price rises** go in as dated scenarios: gemini-4-argon 4 / 20 from 1 Dec 2026; gemini-3.8-flash 1.50 / 7.50 from 1 Jan 2027.
- **Reasoning tokens bill as output** wherever the CSV says so.
- **Image tokens**, from `api_image_tokens.csv`, applied to mean sent sizes:
  - Anthropic: ceil(W/28)·ceil(H/28).
  - gpt-6-astra: ceil(W/32)·ceil(H/32)·1.2.
  - Qwen: the 32 px rule, +2.
  - Gemini: 1,120 per image as base, with the legacy 258/768-tile rule as a scenario.
  - Other OpenAI models and DeepSeek: NA.
- **A1 quality:**
  - T2 Bangla uses the published Kaggle Global-MMLU-Lite Bengali scores (`api_published_scores.csv`). gpt-6.1-sol's 70.0 is excluded as an unexplained outlier.
  - Other tasks: A1 pass rate is a band, from the best local model's pass rate (lower) to 1.0 (upper; ASSUMPTION_BOUND).

## γ, offshore payment friction (`bd_hardware_tax_finance_2026-11-02.csv`; SCENARIO; legally uncertain)

| Scenario | Who | Components | γ |
|---|---|---|---|
| low | VAT-registered firm that reclaims the 15% reverse-charge VAT; USD card; no withholding gross-up | FX spread 0.55% (card 124.98 vs Bangladesh Bank 124.30) | 1.0055 |
| base | Unregistered SME | 15% VAT not reclaimable × FX spread | 1.156 |
| high | Unregistered, and grosses up a 20% non-resident withholding | 1.15 × 1/(1 − 0.20) × 1.0055 | 1.445 |

The 3% card markup applies to non-USD transactions only, so it is excluded for USD-billed APIs.

## FX
- Base 123.34 (Track 1).
- Current scenario 124.30 (Bangladesh Bank selling rate, 1 Nov 2026).
- Range 120–145.

## A2 rented GPU
- Add the Mumbai and Singapore rows from `cloud_regional_and_labour_2026-11-02.csv` to `inputs/gpu_rental_prices.csv`. Azure Retail API rows are WEB-OFFICIAL; aggregator rows (Sparecores, DevZero) are WEB-SECONDARY.
- Cheapest on-demand per GPU-hour:

| GPU | Price (USD/hour) | Where |
|---|---|---|
| L4 | 0.736 | GCP Mumbai |
| L40S | 2.235 | AWS Mumbai |
| A100 40GB | ~3.29 | AWS Mumbai |
| A100 80GB | 4.775 (3-yr 1.77) | Azure Singapore |
| H100 | 8.26 | AWS Mumbai |

- Throughput on those GPUs is still unmeasured, so A2 cost per task stays NA. The model computes A2 monthly cost per server.

## C local box (BD retail, duty-inclusive; VAT status not stated on the retailer pages)

**Base box, "RTX 5080 class":** the current card closest to the measured RTX 3080 Ti, which is discontinued. It is assumed to deliver at least the measured throughput (ASSUMPTION; 16 GB VRAM).

| Component | BDT | Source |
|---|---|---|
| GPU RTX 5080 | 238,000 (low 210,000) | Star Tech, in stock (low: PQS) |
| CPU Ryzen 7 9700X | 25,500 | retail |
| AM5 board | 19,100 | retail |
| 32 GB DDR5 | 40,000 | retail (high 66,500) |
| 1 TB NVMe | 26,500 | retail |
| 850 W Gold PSU | 12,650 | retail |
| Case | 7,799 | retail |
| 1 kVA online UPS | 24,000 | retail; tax class: batteries 30% |
| **Total** | **393,549** | DERIVED |

**Low-cost box, "RTX 5060 Ti 16GB":**
- GPU 115,500 (Star Tech, in stock); same other parts; total **271,049** BDT.
- Throughput scaled by memory bandwidth (448/912 GB/s against the 3080 Ti) as a SCENARIO. The bandwidth figures come from NVIDIA product specs (to cite).

**Reference:** the RTX 3080 Ti is listed at 129,900 BDT (out of stock).

**Other inputs:**
- Life 3 years (5 and 6 as sensitivity); salvage 0 (0.1 and 0.2 as sensitivity).
- Maintenance 12% a year (SCENARIO; Lenovo).
- Staff: 10% of a sysadmin = 3,100 BDT a month (ASSUMPTION; Paylab sysadmin range 16–46k, midpoint 31k).
- PUE 1.25 (ASSUMPTION: office air-conditioning removes the GPU heat), range 1.0–1.5.

## B owned server

**Base:** one RTX PRO 6000 Blackwell (96 GB), BD retail 2,670,000 BDT (two retailers, 2.67–2.70M).

| Host component | BDT |
|---|---|
| Ryzen 7 9700X | 25,500 |
| AM5 board | 19,100 |
| 64 GB DDR5 | 67,800 |
| 1 TB NVMe | 26,500 |
| PSU | 12,650 (placeholder: a ≥1,200 W PSU is needed and its price wasn't collected; flagged) |
| Case | 7,799 |
| 2 kVA online UPS | 32,300 |
| **Host total** | **191,649** |
| **Server total** | **2,861,649** (DERIVED) |

- **Non-BD alternative:** L40S USD 6,599, at CIF × (1 + TTI) with TTI still OPEN.
- **Colocation option:** 4U at Tk 7,500 per U per month = Tk 30,000 a month (Alpha.net.bd, WEB-RETAIL; DERIVED). Otherwise an in-house room.
- **Other inputs:**
  - Life 5 years (3 and 6 as sensitivity); maintenance 12% a year.
  - Staff: 25% of a DevOps engineer = 12,500 BDT a month (ASSUMPTION; Paylab 21–79k, midpoint 50k).
  - PUE 1.8 for an in-house room (WEB-SECONDARY: measured small rooms 1.5–2.1), range 1.5–2.5.
- **Throughput:** NA until the rented-GPU test. The test should include an RTX PRO 6000 (Azure Central India or GCP g4), which gives both B and A2.

## Energy (`bd_energy_2026-11-02.csv`)

**Grid tariffs:**
- Commercial 15.36 and LT-C1 12.73 are confirmed unchanged after June 2026, so the Track 1 values stand.
- large_industrial_mv_hv = 12.75 (HT-3, 33 kV; WEB-SECONDARY, because BERC's official text was unreachable).
- Time-of-use scenario: commercial peak 18.43 / off-peak 13.82.
- VAT on electricity about 5%, as a sensitivity factor.

**Diesel:** base 115 (Track 1); current scenario 135 (since 21 Sep 2026; EMRD notice 29 Oct 2026).

**Generator:**
- Fuel use 0.35 L/kWh, range 0.27–0.63. WEB-SNIPPET: the datasheet PDFs couldn't be read; the range covers 20–100 kVA sets at 25–100% load.
- O&M USD 0.02/kWh = Tk 2.47 at 123.34 (literature, HOMER), range USD 0.005–0.025.
- **Implied generator cost:** about Tk 42.7/kWh (at Tk 115 diesel) or Tk 49.7/kWh (at Tk 135).

**Backup share α:** the grid stays 0–0.25 with base 0.10. Evidence note: World Bank Enterprise Survey 2022 shows 26.2 outages a month at about 1 hour each, roughly 3.6% of hours. 2026 load-shedding peaks were higher.

## Finance (`bd_hardware_tax_finance_2026-11-02.csv`)
- **Corporate tax:** 27.5% for non-listed companies (25% under cashless conditions) as base; listed companies 22.5% as a scenario.
- **Rates:**
  - Annuity and NPV discount rate: 11.83% (bank weighted-average lending rate, Aug 2026).
  - Low case: 9.27% (10-year treasury bond).
  - Policy rate 9.50% (for reference only).
- **Tax depreciation:** 25% WDV for computer hardware and 30% for UPS batteries (unchanged).
- **Import duty:**
  - Finance Act 2026 (gazetted 30 Jun 2026): CD and VAT are zero on laptops and desktops; AT 7.5% and AIT 2% remain (WEB-SECONDARY). Servers are uncertain.
  - Loose GPUs (8473.30) carry CD 5% on the NBR schedule; RD, SD, VAT and TTI are unknown. TTI stays OPEN.
  - The base case uses BD retail prices, which already include duty. The duty lever in RQ3 waits for the team's manual NBR lookup (B9, now narrowed).

## Returns (RQ2; `cloud_regional_and_labour_2026-11-02.csv`)
**Wages, BDT per month** (Paylab survey midpoints, n<20 per occupation; WEB-SECONDARY):

| Occupation | Midpoint | Range |
|---|---|---|
| Data entry | 16,500 | 11–22k |
| Call operator | 20,000 | 10–30k |
| Paralegal | 20,000 | 13–27k |
| QC inspector | 19,000 | 10–28k |
| Bank officer | 39,000 | post-probation floor |

The RMG minimum is 12,500 (reference).

**Working time:** 208 hours a month (48 hours a week under the Bangladesh Labour Act, × 4.33; DERIVED, to verify). Data entry is about Tk 1.32 per minute; a call operator about Tk 1.60.

**Minutes saved per success:**
- Form/OCR tasks: 2.6 minutes (6.0 manual vs 3.4 with OCR; ICU-form study; SCENARIO, non-BD context).
- Customer-service tasks: 3.7 minutes per contact (Brynjolfsson et al. 2023; SCENARIO, non-BD).
- Others: NA.

**Use:** compare these values with the RQ2 hurdle, the minimum value per successful task.

## Forecast (RQ1)
- **FX depreciation:** low 0% a year; base 4.4% a year (DERIVED from 109.75 at end-2023 to 123.34 in Sep 2026); high 8.8% a year (SCENARIO).
- **Other drivers stay null** until the team picks rates. Candidate evidence:
  - Epoch AI: about −47% per quarter at fixed capability.
  - Gemini list-price increases for specific models.
  - H100 one-year rental up 38% from Oct 2025 to Mar 2026 (SemiAnalysis).
  - Diesel up from 102 to 135 during 2026.

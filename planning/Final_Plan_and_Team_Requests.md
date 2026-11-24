# AI_FIN: final plan, team requests and policy directions

Status date: 1 Nov 2026. Covers RQ1–RQ3 from `context/Potential introduction_AIFIN.docx`.

## 1. Decisions

| Topic | Decision |
|---|---|
| Deployment options | **A1** offshore API (per token) · **A2** rented cloud GPU (per hour) · **B** owned or colocated server · **C** small quantised model on local hardware |
| Headline unit | Cost per **successful** task in BDT, and per 1M tasks. Cost per 1M tokens only within one tokenizer, because the same Bangla text costs 1.21× (Gemma) to 2.91× (LFM3) English token counts |
| RQ1 | Keep. The 3–5-year path becomes low, base and high scenario paths with bands, built from sourced trend rates. No ML point forecasts on short annual series |
| RQ2 | Split. (a) The volume at which one option becomes cheaper than another needs costs only. (b) Do returns cover cost? Answer it with the minimum value per successful task each option needs, compared with wage-based time savings. Government returns are limited to fiscal flows (duty, VAT or withholding, forex outflow) unless the team decides otherwise |
| RQ3 | Keep. Add a quality test (an option below a task's accuracy threshold is infeasible at any price) and a data-residency test (no cloud region in Bangladesh) |
| "ML" in the methods | A decision tree fitted to the Monte Carlo output, plus Sobol sensitivity indices |
| FX | Base 123.34 BDT/USD (re-verified 14 Sep 2026); sensitivity 120–145. The spreadsheet's 123.2589 (15 Sep) is unconfirmed, so the team must confirm one value |
| Hardware life | B 5 years, C 3 years; sensitivity 3/5/6. Salvage 0 base, 0–20% sensitivity. Tax depreciation 25% WDV (Income Tax Act 2023) |
| Energy | Re-measured with the localhost fix. Whole-machine power comes from a smart plug; until then it is labelled GPU-only |
| Data cut-off | Track 1 values stay as frozen at 15 Sep 2026 (the base case). Later changes enter as dated sensitivity cases once the team verifies them. Example: press reports diesel rose from Tk 115 to Tk 135/L on 21 Sep 2026 |
| Forecast inputs | API price at fixed capability: falling steeply in published trend data (Epoch AI, Sep 2026). GPU rental: not a steady decline, since H100 contract prices rose in 2026; the longest free history is about 27 months. Both enter as low/base/high bands, not a single trend |

## 1a. Re-measured energy (1 Nov 2026, localhost fix)

The energy calibration and concurrency sweep were re-run after the 2-second localhost wait was fixed. Pre-fix data are archived in `results/archive/before_l2_rerun_localhost_fix_20261101/`.
- **Fixed energy per request (c0)** fell from 106–144 J to about zero (−17 to +20 J). The old c0 was the idle wait.
- **Per-token energy changed little:** prefill −5 to −20%, decode within ±7%. All fits have R² ≥ 0.89.
- **Energy for a standard query (1,200 tokens in, 400 out)** fell 6.5–21%:

| Model | Joules (was) |
|---|---|
| Gemma-4 12B | 1,803 (1,928) |
| Qwen3.5-9B | 1,398 (1,526) |
| Gemma-4 E4B | 942 (1,110) |
| Qwen3.5-4B | 908 (1,033) |
| LFM3-1.7B | 456 (578) |
| LFM3-VL-2B | 440 (528) |

- **Single-request throughput** is 2.0–3.9× the old figure.
- **Parallel requests in Ollama help only LFM3.** At 8 at once it reaches 2.2× the throughput, with energy per request down 55%. Qwen3.5-4B and 9B gain nothing at 4 or 8: Ollama runs their requests one after another. The earlier "gain" came from overlapping waits. A batching server (vLLM) is needed for the owned-server and rented-GPU cases.
- **Local energy cost per task is now about Tk 0.0002–0.0025** (commercial tariff, GPU board only). One box handles roughly 1–14 million short tasks a month at 70% use.

## 1b. Task results, confirmatory run (1 Nov 2026; provisional)

All 1,758 new queries completed; 4 hit Ollama's repetition guard and count as failures. These results come from local models only. Cells are small: 15–30 items, so ±18–25 points on a pass rate.

| Family | Task | Best local result (model) | Energy per success, milli-Tk |
|---|---|---|---|
| Knowledge / FAQ | T1 reading comprehension | en 0.97 (E4B, G12B), bn 0.83 (G12B), Banglish 0.94 (E4B) | 0.38–0.56 (E4B) |
| | T2 knowledge MCQ | en 0.80 (Q9B), bn 0.58 (E4B) | 0.02–0.03 (E4B) |
| | T13 Bangladesh knowledge | 0.60 (E4B) | 0.03 (E4B) |
| Finance / customer | T9 bank intents | en 0.96, bn 0.92 (E4B); Banglish 0.88 (G12B) | 0.05–0.06 (E4B) |
| | T10 sentiment (3-class) | bn 0.57, Banglish 0.40 (E4B); chance is 0.33 | 0.03–0.05 (E4B) |
| | T5 receipts (en) | 0.80 (Q9B) | 2.3–3.2 |
| Legal | T11 Bar Council exam (4 options) | 0.43 (G12B); chance is 0.25 | 0.6 (G12B) |
| Office work | T12 translation, chrF | bn→en 62 (G12B), en→bn 51 (E4B) | no pass rule |
| | T3 summaries | ROUGE-L 0.13–0.16 bn, ≤0.23 en; chrF 32–37 | no pass rule |
| OCR / forms | T4b printed OCR (CER ≤ 0.10) | 0.50 (Q4B; mean CER 0.17) | 2.2 (Q4B) |
| | T7 handwriting | ≤0.04; mean CER 0.59–2.9, so all models fail | — |
| | T8 government forms (appendix) | ~0 for all models. Scoring checked and correct: 73% of answers are empty or echo the field label, and about half the sampled value regions are blank in the page image. Reported as not feasible, with a dataset caveat | — |
| Garment QC | T6b knit-fabric faults | 0.50–0.55 (G12B, E4B); the MVTec appendix set was 0.94–1.00 | 0.6–1.8 |

**Provisional findings:**
- **Gemma-4 E4B is the efficient workhorse:** among the best on quality at the lowest energy per success on most tasks.
- **Local small models are viable** for bank-intent routing, reading-comprehension FAQs and receipts.
- **They are marginal** for printed Bangla OCR, fabric QC, sentiment, Bangladesh knowledge and the legal exam.
- **They fail** at handwritten Bangla and full-page forms. For those tasks the comparison is with API or larger models, and local cost doesn't matter.
- **The OCR specialist loses to a general model.** GLM-OCR writes Bangla script, but badly: median CER 0.45–0.91, and up to 7 of 30 outputs run into repetition loops. On printed Bangla, a general vision model (Qwen3.5-4B, mean CER 0.17) beats it.
- **API token counts now cover all 15 tasks** (0 prompt mismatches). The new classification tasks use about 75–135 input tokens and 5–7 output tokens. Their API cost is mostly input, and for image tasks mostly image tokens, so B7's image-token formulas matter.

## 1c. First taka costs (2 Nov 2026; provisional)

**Basis:**
- Track 1 base values plus the web-sourced inputs of 2 Nov 2026 (`planning/web_inputs/loading_decisions_2026-11-02.md`); γ base 1.156 (unregistered SME).
- API counts answer tokens only, so thinking tokens are excluded and costs are a lower bound.
- API quality is a band, from the best local pass rate up to 1.0, except T2 Bangla, which uses published scores.
- The local box is an RTX 5080 workstation (Tk 393,549), assumed to match the measured RTX 3080 Ti.

Full tables: `model_c_rtx3080ti_benchmark/results/headline_costs_2026-11-02.md`.

| Cost per successful task, BDT | T1 FAQ (bn) | T9 bank intent (bn) | T6b fabric QC (bn) |
|---|---|---|---|
| Cheapest API (Qwen3.7-flash; no published Bangla score) | 0.0025–0.0030 | 0.0011–0.0012 | 0.009–0.018 |
| Cheapest APIs with a published Bangla score (GPT-6-luna, Claude Haiku 5.5; Bengali Global-MMLU-Lite ~89–90), per task | 0.0074 | 0.0037 | 0.038 (Haiku) |
| API flagships, per success | 0.10 (DeepSeek V4 Pro) – 0.89 (GPT-6-astra, Fable 5.1) | 0.05–0.38 | 0.39–3.9 |
| Local box at 10k tasks/month | 2.48 | 2.23 | 4.13 |
| Local box at 100k tasks/month | 0.25 | 0.22 | 0.42 |
| Local box at 1M tasks/month | 0.026 | 0.022 | 0.044 |
| Value of labour saved per success | 5.93 | 5.93 | not set |

**Provisional findings:**
- **Per-task API cost is tiny next to the labour it saves:** Tk 0.001–0.04 for low-cost models, against Tk 3.4–5.9 of saved time per success. Per-token price is therefore not the barrier to adoption in Bangladesh. Payment access, Bangla quality, data residency and skills matter more. γ moves API cost by up to 25%, but only on very small amounts.
- **The local box carries about Tk 20,000 a month in fixed cost** (depreciation, maintenance, staff, idle power). Against the cheapest APIs, it breaks even only at about 1–40 million successful tasks a month, which is usually more than one box can serve. The exception is fabric-image QC, which breaks even at 1.2–2.6 million successes a month within one box's capacity, because images make API calls costlier.
- **So local and owned hardware are justified mainly by data-residency rules, very high volumes, or comparison with flagship models,** not by price against low-cost APIs.
- **The local box covers the value of saved labour from about 10,000–100,000 tasks a month.** Below that volume, the API is the rational choice even where local quality is adequate.
- **Caveats:**
  - The cheapest API's Bangla quality is unknown (team item D21).
  - Reasoning models can multiply output tokens many times over.
  - Owned-server and rented-GPU costs per task wait for the throughput test (C16).

## 1d. Sensitivity analysis and feasibility maps (RQ3; 2 Nov 2026; provisional)

**Method:**
- **Monte Carlo.** 19 uncertain inputs, each with a range, a source and an evidence class (`model_c_rtx3080ti_benchmark/inputs/mc_distributions.yaml`).
  - Saltelli design, N = 1,024 (21,504 runs per output).
  - Total-order Sobol indices with 95% bootstrap intervals.
  - Checked against an independent N = 512 sample: largest change 0.09, same top driver in all 68 groups.
- **Feasibility maps.** Monthly volume (1,000 to 100 million tasks) against one driver at a time: FX, payment overhead γ, energy price, hardware price including duty, API price.
- **Equal quality.** The local box runs its best-quality model with thinking off. The API is credited with the same pass rate, which is the conservative end of its quality band. Thinking runs and the cheapest local model are sensitivity cases.
- **Coverage.** 17 task-language pairs have a pass rule. Summaries and translation have none, so they have no cost per success.

Full tables: `model_c_rtx3080ti_benchmark/results/mc_summary_2026-11-02.md` and `feasibility_summary_2026-11-02.md`.

**What drives cost** (median over the 17 tasks; 1 = all of the variance):

| Output | Main drivers (total-order Sobol index) | Little or no effect |
|---|---|---|
| Cheapest API, cost per success | API list price 0.96; payment overhead γ 0.09; FX 0.01 | All hardware and energy inputs (0) |
| Local box at 100,000 tasks/month | Hardware life 0.43; hardware price incl. duty 0.26; maintenance 0.17; staff 0.10; salvage 0.04 | Every energy input ≤ 0.003 (tariff, diesel, generator share and fuel use, PUE, whole-machine power) |
| Local box at full load | Speed (seconds per task) 0.35; utilisation 0.31; hardware life 0.14; hardware price 0.08 | Energy inputs ≤ 0.02 each (about 0.06 together) |
| Local box ÷ big-lab small API, full load | API list price 0.80; γ 0.06; speed 0.06; utilisation 0.05 | Energy inputs; FX 0.01 |

**Which option wins** (base inputs). The break-even column is the factor by which the API would have to rise before a fully loaded local box matched it; below 1 means a full box is already cheaper.

| Task | Cheapest option at equal quality | API price rise needed for a full local box to match (cheapest / big-lab small API) | Chance local box ≤ cheapest API at 10M tasks/month | Data-residency premium at 100k / 10M tasks/month |
|---|---|---|---|---|
| T1 FAQ (bn) | Cheapest API at every volume | 4.2× / 1.2× | 0% | 62× / 4.1× |
| T9 bank intent (bn) | Cheapest API at every volume | 1.8× / 0.53× | 14% | 135× / 1.9× |
| T9 bank intent (Banglish) | Cheapest API at every volume | 4.2× / 1.2× | 0% | 140× / 5.1× |
| T2 knowledge (bn) | Cheapest API at every volume | 1.9× / 0.89× | 4% | 189× / 1.9× |
| T13 BD knowledge (bn) | Cheapest API at every volume | 2.4× / 0.71× | 2% | 209× / 2.8× |
| T4b printed OCR (bn) | Cheapest API at every volume | 4.9× / 1.2× | 0% | 72× / 4.9× |
| T5 receipts (en) | Cheapest API at every volume | 3.5× / 0.86× | 1% | 23× / 3.1× |
| T6b fabric QC (en prompt) | API below 1.6M/month; local box from 2.5M | 0.53× / 0.12× | 97% | 17× / 1.0× |
| T6b fabric QC (bn prompt) | API up to 10M/month; local box from about 16M | 1.1× / 0.26× | 65% | 17× / 1.1× |

Three tasks are flagged quality-limited because the best local pass rate is below 0.50: T7 handwriting (0.04), T10 Banglish sentiment (0.40) and T11 legal (0.43). Their costs are reported but should not be read as feasible.

**What the owned server and rented GPUs would need to do.** Their speed is not measured yet, so the model gives the throughput each would need to match the cheapest API. These are lower bounds: energy is excluded, and utilisation is 70%.

| Tasks per second needed to match the cheapest API | T1 FAQ (bn) | T9 bank intent (bl) | T4b printed OCR (bn) | T6b fabric QC (en) |
|---|---|---|---|---|
| Owned RTX PRO 6000 server, in-house (Tk 104.5k/month) | 22.6 | 51.6 | 26.4 | 6.5 |
| Owned RTX PRO 6000 server, colocated (Tk 134.5k/month) | 29.1 | 66.4 | 34.0 | 8.3 |
| Rented L4, 24/7 (Mumbai, $0.74/h) | 16.5 | 37.8 | 19.4 | 4.7 |
| Rented H100, 24/7 (Mumbai, $8.26/h) | 186 | 424 | 217 | 53 |
| Rented RTX PRO 6000, 24/7 (Singapore, $8.93/h) | 201 | 459 | 235 | 58 |
| Measured local box (RTX 3080 Ti, one request at a time, best-quality model) | 1.2 | 2.6 | 1.2 | 2.7 |

![Figure 1. Cost per successful task against monthly volume for four tasks (BDT, log scales, equal quality, base inputs). The local box gets cheaper per task as volume grows, and steps up when another box is needed.](../model_c_rtx3080ti_benchmark/results/figures/fig_rq3_cost_vs_volume.png)

![Figure 2. Feasibility map for fabric-fault QC: the cheapest option by monthly volume against FX, payment overhead, electricity price and hardware price. The answer depends on volume; the other drivers barely move the boundary.](../model_c_rtx3080ti_benchmark/results/figures/fig_rq3_map_t6b_en.png)

![Figure 3. What drives each cost: total-order Sobol indices, median over 17 tasks, with 95% bootstrap intervals.](../model_c_rtx3080ti_benchmark/results/figures/fig_rq3_sobol.png)

![Figure 4. The cost of keeping data in Bangladesh: the best local option's cost per success divided by the cheapest unconstrained option's, by monthly volume.](../model_c_rtx3080ti_benchmark/results/figures/fig_rq3_residency_premium.png)

**Provisional findings:**
- **On cost alone, the cheapest API wins every text and OCR task at every volume tested.** That holds across the whole range of FX, γ, tariff, diesel and hardware price. A fully loaded local box would need the API to cost 1.8–4.9× more.
- **Against the big-lab small APIs** (GPT-6-luna and Claude Haiku 5.5, which have published Bangla scores), a fully loaded local box is already cheaper for 12 of the 17 tasks. That needs volume, though: the median crossover is 2.3M tasks a month for T1 Bangla and 4.2M for T9 Bangla bank intents.
- **Image tasks are where local hardware wins.** Fabric-fault QC breaks even with the cheapest API at about 2M tasks a month, with a 97% chance that the local box is cheaper at 10M. Image inputs make API calls costlier.
- **Hardware, not energy, sets local cost.**
  - At 100,000 tasks a month, hardware life, price, maintenance and staff explain about 95% of the variance; the energy inputs explain under 1%.
  - At full load, speed and utilisation explain about two-thirds. Efficient serving software therefore matters more than electricity prices.
- **Duty moves local cost but not the decision.** A ±15–20% change in hardware price is the second-largest driver of local cost at 100,000 tasks a month (0.26), yet in the feasibility maps it never flips the answer against the API at up to 1M tasks a month.
- **FX and γ are minor.** γ is the second driver of API cost (0.09), and FX within 120–145 explains about 1%. Both are small amounts in taka.
- **Data residency is the decisive constraint.**
  - If data must stay in Bangladesh, the local box is the only option. It then costs 17–271× more than the API at 100,000 tasks a month, falling to 1–5× at 10M.
  - Pooling demand until hardware runs near full load cuts that premium by 15–70 times.
- **The server and rented-GPU options need batched serving.**
  - To match the cheapest API on T1 Bangla, an owned RTX PRO 6000 server must sustain at least 23 tasks/s, a rented L4 at least 17, and a rented H100 at least 186.
  - One request at a time, our box manages 1–3 on the best-quality models.
  - So the rented-GPU test (C16) must measure throughput with many simultaneous requests.
- **Caveats:**
  - Equal quality assumes the API is no better than the best local model. This is conservative for the API: crediting it with a 1.0 pass rate makes it cheaper still.
  - The cheapest API's Bangla quality is unmeasured (D21).
  - Thinking tokens are excluded.
  - The local box is assumed at least as fast as the RTX 3080 Ti.
  - Whole-machine power is unmeasured (C17).
  - Organisation volumes do not yet come from interviews (E24).

## 2. Task taxonomy for Bangladesh

Final set, decided 1 Nov 2026 from the dataset scout report (`planning/bd_task_taxonomy_candidates.md`). Every dataset ID was verified on the Hugging Face Hub. Every task is scored offline, and the whole task layer stays under the 4,000-query cap.

| Family | Task | Dataset | Languages | Metric | Items/lang | Who uses it in Bangladesh |
|---|---|---|---|---|---|---|
| 1 Document digitisation / OCR | T4 printed OCR (**switched**) | `sarvamai/indic-ocr-bench` Bengali (Apache-2.0) | bn | CER | 30 | Land and civil records, archives |
| | T7 handwritten lines (**new**) | `swapnillo/BN-HTR-Handwritten-Dataset`, line crops | bn | CER, WER | 30 | Handwritten applications and registers |
| | T8 government forms (**new**) | `Mausul/bafco` key-value extraction, full page | bn, en | exact match, token F1 | 15 (smoke scores ~0 at 1,600 px) | NID/KYC, public-service forms |
| | T5 receipts (kept) | `naver-clova-ix/cord-v2` | en | field F1 | 30 | MFI and retail bookkeeping |
| 2 Finance / banking + 4 Customer-centric | T9 bank chat intents (**new**) | `Badhon/BankChatIntent` | bn, Banglish, en | accuracy, macro-F1 | 25 | Bank and MFS contact centres |
| 4 Customer-centric | T10 customer sentiment (**new**) | `aplycaebous/BnSentMix` + `khondoker/SentNoB` | Banglish, bn | macro-F1 | 30 | Telecom, e-commerce feedback |
| 3 Legal | T11 Bar Council exam (**new**) | `momahadi/bangladesh-bar-council-exam-dataset` | bn | accuracy | 30 | Law firms, compliance, legal aid |
| 5 Office work | T3 summaries (kept; **Bangla now scored**) | `csebuetnlp/xlsum` | en, bn | ROUGE-L (whitespace tokens), chrF | 16 (re-scored offline) | Reports, briefs, news monitoring |
| | T12 translation (**new**) | `davidstap/NTREX` | en→bn, bn→en | chrF | 20 | Circulars, correspondence |
| 6 Knowledge / public information | T1 reading comprehension (kept; relabelled "FAQ answering") | `facebook/belebele` | en, bn (+ bn_latn at 16) | accuracy | 30 | Service desks, NGO helplines |
| | T2 knowledge MCQ (kept as the API anchor) | `CohereLabs/Global-MMLU-Lite` | en, bn | accuracy | 60 (done) | Comparison with published API scores |
| | T13 Bangladesh knowledge (**new**) | `CohereLabs/include-base-44`, Bangladesh items | bn | accuracy | 30 | Public-service information |
| 7 Garment QC | T6 fabric faults (**replaces MVTec**) | `fabricfaultdetection/isl` (knit-fabric faults) | prompts en, bn | accuracy, per-class recall | 20 | RMG knit factories |
| 8 Health, agriculture, code | deferred | no Bangladesh-specific scorable public data; code needs a sandbox | | | | |

**Run design (Claude's decisions):**
- **Existing results stay.** Quality scores don't depend on the localhost bug, so T1–T6 rows are kept, and samples are extended from 16 to 30. Sampling takes prefixes, so the run adds only the new items.
- **Energy figures.** Per-task cost uses the re-measured calibration fit. Only rows from the new run are used to check measured against predicted energy.
- **Leaner model sets for new tasks.** New text tasks run on 4 models (LFM3-1.7B, Gemma-4 E4B, Qwen3.5-4B, Gemma-4 12B). New image tasks run on the 4 vision models, plus GLM-OCR for handwriting. Fewer models allows 30 items per cell instead of 15 (about ±18 instead of ±25 points).
- **No thinking runs on new tasks.** The thinking overhead is already measured.
- **Query budget.** The dry run counts every query, including the energy calibration and rows already run: 3,991 of 4,000. That is 1,758 new task queries; to fit, T8 dropped to 15 items per language and T9 to 25 per stratum. T11 runs in Bangla only, because its English side is machine-translated. The run started 1 Nov 2026.
- **Implementation notes.** T7 samples come from the first two data blocks of the handwriting set, which cover only about 5 writers (a limitation). T9 and T10 are balanced by label. BnSentMix "mixed" items are excluded. OCR and Banglish prompts use English instructions.
- **Licences.** MVTec stays only as an appendix robustness result. arobin79 OCR results move to the appendix because that dataset has no licence. Non-commercial licences (BaFCo, BankChatIntent, XL-Sum) are fine for research and are stated in the paper.

**Families with no usable public dataset** (these support policy direction 8):
- Bangla receipts and invoices.
- Real Bangla finance text with labels.
- Real bank and telecom complaints.
- Scorable reply drafting.
- Short legal judgments.
- Bangladesh health and agriculture Q&A.
- Handwritten forms.

Build recipes are in the scout report.

## 3. Work plan

| Phase | Work | Who | Depends on |
|---|---|---|---|
| 0 (started 1 Nov) | Corrected energy calibration and concurrency re-run (~1.6 h) | Claude | — |
| 0 (started 1 Nov) | Dataset scout for the taxonomy; per-task API token counts (offline); four-option cost model and input templates; forecast and policy source list | Claude (subagents) | — |
| 1 | Add the new tasks, fix Bangla scoring, then a confirmatory task run at 30 items per language (150 for T2), with the smart plug logging | Claude | Taxonomy approval (A5), installs (C19), smart plug (C17) |
| 2 | Rented-GPU run on L4, L40S and A100 80GB. Gives A2 throughput and B energy and throughput | Team rents; Claude supplies scripts | C16 |
| 3 | Per-task costs for all four options, break-even volumes, payback, NPV; Monte Carlo, Sobol and feasibility maps (API vs local box done 2 Nov, Section 1d; owned server and rented GPU wait for C16; maps per organisation type wait for E24); 2026–2031 scenario paths | Claude | Section 4, P1 items |
| 4 | Returns (RQ2); policy simulations (duty cut, tariff change, γ change, public compute); paper tables and figures; limitations | Claude and team | E22–E24, F27 |

## 4. What we need from the team

**Priority:** P1 blocks results · P2 needed for a strong paper · P3 nice to have. Please give every number a source URL or document, a date, and whether it is official.

### Status after web research (2 Nov 2026)

Many items below were found online. The values and their sources are in `planning/web_inputs/`, and the decisions on which values enter the model are in `planning/web_inputs/loading_decisions_2026-11-02.md`.

- **Found:** please **verify** the value against its source.
- **Partly found:** verify, and fill the stated gap.
- **Not found:** still needed from the team.

| Item | Status | What was found online / what is still missing |
|---|---|---|
| A1 FX | Found | Base 123.34 (Track 1); current scenario 124.30 (Bangladesh Bank selling rate, 1 Nov 2026). Confirm the base |
| A2 Life | Proposed | B 5 years, C 3 years, as in the team spreadsheet. Confirm |
| A4 API models | Proposed | 15 models from OpenAI, Google, Anthropic, DeepSeek and Qwen (flagship, mid and low tiers). Confirm or edit |
| B7 API prices | Found | Official pricing pages. The lead re-checked OpenAI, Anthropic and Google. Gemini 4 Argon doubles from 1 Dec 2026 and 3.8 Flash from 1 Jan 2027. **Missing:** image-token rules for Gemini (ambiguous), most GPT-6 models and DeepSeek; schema billing mostly undocumented |
| B8 γ | Partly found | 15% reverse-charge VAT on imported services (Finance Bill, PwC; secondary); withholding 10–20% for non-residents, but the classification of cloud/API fees is uncertain; card FX spread 0.55%. **Missing:** the NBR SRO or circular, and a legal reading of withholding on API and cloud fees |
| B9 Import duty | Partly found | Finance Act 2026: CD and VAT are zero on laptops and desktops, while AT 7.5% and AIT 2% remain (press, 25 Oct). Servers are uncertain. Loose GPUs (8473.30) carry CD 5%, but RD, SD, VAT and TTI are unknown. **Missing:** a manual NBR lookup for 8473.30, 8471.41 and 8471.50 |
| B10 Hardware | Partly found | BD retail (Star Tech, PQS and others): RTX 5080 Tk 210–238k, RTX 5060 Ti 16GB Tk 110–121k, RTX PRO 6000 Blackwell Tk 2.67–2.70M, plus workstation parts and UPS. **Missing:** whether retail prices include VAT; a quote for a 1-GPU server (chassis and ≥1,200 W PSU); A100/L4 prices (listed as "call for price") |
| B11 Regional cloud | Found (mostly secondary) | Mumbai and Singapore GPU prices (L4 from $0.74/h, A100 80GB from $4.78/h, H100 from $8.26/h). **Missing:** GCP disk, some AWS Singapore SKUs, egress |
| B12 Electricity and fuel | Found (secondary) | Commercial 15.36 and LT-C1 12.73 are unchanged after June; MT 12.85–13.93, HT 12.75, EHT ~12.66; ToU commercial 18.43 / 13.82; diesel Tk 135 since 21 Sep 2026 (EMRD notice). **Missing:** the official BERC order text (site unreachable); one readable genset datasheet (fuel use came from snippets); a Bangladeshi generator O&M figure |
| B13 Cooling | Partly found | Measured small server rooms: PUE 1.5–2.1 (no South Asian study). Measuring your own room's AC power would be better |
| B14 Staff | Partly found | Paylab salary ranges (small samples): sysadmin Tk 16–46k, DevOps 21–79k. Better salary data welcome |
| B15 Tax and rates | Found (secondary) | Corporate tax 27.5% (non-listed), 22.5% (listed), banks 37.5–40%; policy rate 9.50%; lending rate 11.83% (Aug); bonds 8.47% (5-year), 9.27% (10-year). **Missing:** the SME lending rate |
| D20 Published scores | Partly found | Kaggle Global-MMLU-Lite Bengali for 9 of the 15 models (86–96; gpt-6.1-sol's 70 looks anomalous). **Missing:** Fable 5.1, DeepSeek and Qwen |
| E22 Wages | Partly found | Paylab ranges: data entry Tk 11–22k, call operator 10–30k, paralegal 13–27k, QC inspector 10–28k; bank entry Tk 28–39k; RMG minimum 12,500. **Missing:** BBS Labour Force Survey earnings by occupation (the PDF was unreadable) |
| E23 Minutes per task | Partly found | Non-Bangladesh literature: contact centres +14% issues per hour (−3.7 minutes per contact); form entry 6.0 → 3.4 minutes with OCR; writing 40% faster. **Missing:** Bangladeshi time studies or interviews |
| G29 Intro [MISSING] | Partly found | FX and tariff sentences are ready. Duty: the Finance Act 2026 zero-rated laptops and desktops; servers and GPUs are still open |

**Still needed from the team, because they aren't online:**
- A3, A5, A6 decisions.
- C16 rented-GPU test (add an RTX PRO 6000; it measures both the owned-server and rented options).
- C17 smart plug.
- C18 Hugging Face login.
- C19 installs.
- C20 licence checks.
- D21 API evaluation run by a team member.
- E24 organisation types and volumes.
- E25 sector evidence.
- E26 data-residency rules.
- F27 forecast-rate choice.
- G28 literature-search record.

### A. Decisions
| # | Item | Priority |
|---|---|---|
| A1 | Confirm the FX base: 123.34 (14 Sep, re-verified) or 123.2589 (15 Sep, not re-confirmed) | P1 |
| A2 | Confirm hardware life (B 5 years, C 3 years, with 3/5/6 tested) and salvage (0–20%) | P1 |
| A3 | Government returns: fiscal flows only, or drop from RQ2 | P1 |
| A4 | Choose 4–6 API models to price (e.g. one each from OpenAI, Google, Anthropic, and one low-cost provider) | P1 |
| A5 | Approve the task set in Section 2 (13 tasks across 7 families), or name changes | P1 |
| A6 | One paper or two (cost comparison first; forecasts and returns second) | P2 |

### B. Prices, taxes and costs
| # | Item | Priority |
|---|---|---|
| B7 | **API list prices** for the chosen models: input and output USD per 1M tokens, cached-input and batch discounts, whether reasoning tokens bill as output, whether structured-output schemas bill as input, and each provider's image-token formula (needed for the OCR, receipt and defect tasks); page URL, access date, archived copy | P1 |
| B8 | **Offshore payment friction (γ):** the NBR rule (SRO or circular number) for VAT, AIT and withholding on payments to non-resident digital or cloud providers; bank FX selling rate vs Bangladesh Bank reference on one date for 3–5 banks; whether card markups apply to USD charges. A secondary source (PwC tax summary, Jul 2026) reports 15% reverse-charge VAT on imported services and 7.5–20% withholding for non-residents; please confirm against NBR text. Also confirm whether VAT-registered firms can claim that VAT back, since γ would then differ by organisation type | P1 |
| B9 | **Import duty:** FY2026-27 CD, RD, SD, VAT, AIT, AT and TTI for the seven HS lines in Track 1 Appendix B (manual transcription from the NBR portal, with screenshots). Check especially whether the Finance Act 2026 (6 Jul 2026) enacted the FY2026-27 budget proposal to remove customs duty, RD, SD and VAT on laptops, desktops and servers (bdnews24, 11 Jun 2026), and whether loose GPU cards are covered | P1 |
| B10 | **Hardware quotes** (dated; BD retail or importer CIF; say whether VAT is included): (a) a local workstation with a current 12–16 GB GPU, plus a used RTX 3080 Ti price if any; (b) an owned server with one L40S or RTX 6000-class GPU, and A100/H100 if available | P1 |
| B11 | Mumbai and Singapore prices for the same GPU SKUs (AWS ap-south-1, GCP asia-south1); storage and egress | P2 |
| B12 | Electricity and fuel: confirm whether the commercial (Tk 15.36) and small-industry (Tk 12.73) rates changed after the 4 Jun 2026 correction or the 23 Aug wholesale cut; confirm the 21 Sep diesel rise to Tk 135/L from a BPC notice. Also the MV/HV industrial tariff and demand charge (BERC, DESCO or DPDC); generator fuel use (L/kWh) from a 10–30 kVA datasheet; generator O&M per kWh; outage hours by area | P2 |
| B13 | Cooling: a PUE source for small server rooms in hot, humid climates, or measured AC power for the room | P2 |
| B14 | Staff and maintenance: monthly cost of a sysadmin or ML engineer (salary survey), internet cost, maintenance % per year | P2 |
| B15 | Corporate income tax rates by company type (Finance Act 2026); SME and corporate lending rates (Bangladesh Bank); the discount rate to use | P1 for NPV |

### C. Measurement support
| # | Item | Priority |
|---|---|---|
| C16 | Rent an L4, an L40S and an A100 80GB for about 6 hours each. That is about $21 at the spreadsheet's RunPod list prices, before γ. Add an RTX PRO 6000, which also stands in for the owned server; Azure Singapore lists it at about $8.9/h, so about $54 for 6 hours. The test must measure batched throughput, with many simultaneous requests. To match the cheapest API on T1 Bangla, a rented L4 must sustain about 17 tasks/s and an owned RTX PRO 6000 server about 23 (Section 1d); one request at a time reaches 1–3. Claude supplies the scripts; the team rents, pays, and either runs the script or gives shell access | P1 |
| C17 | A logging smart plug for the RTX 3080 Ti box (CSV with timestamp and watts) | P2 |
| C18 | Hugging Face: log in (`hf auth login`) and accept the terms for FLORES+, `shaoncsecu/BN-HTRd_Splitted` (the authoritative handwriting set, which would replace the unlicensed T7 copy), BnMMLU and banking14 | P2 |
| C19 | Approve installing easyocr and scikit-learn. A separate Bangla ROUGE install is no longer needed; installed packages work | P2 |
| C20 | Licence and provenance checks: `swapnillo/BN-HTR-Handwritten-Dataset` (no licence on the Hub), `fabricfaultdetection/isl` (believed to be the ISL-Knit set from Bangladeshi mills; please confirm with the authors or paper), `khondoker/SentNoB` (no-derivatives licence: confirm that evaluation-only use with reported scores is fine) | P2 |

### D. Quality of API models
| # | Item | Priority |
|---|---|---|
| D20 | Published scores of the chosen API models on Global-MMLU-Lite (bn, en) and any Bangla benchmark, for `published_reference.csv` | P1 |
| D21 | Optional, high value: a team member runs our sampled prompts (≤30 per task and language) on the chosen API models with their own key. Claude prepares the prompt file and the scorer; Claude cannot call APIs | P2 |

### E. Returns and organisations
| # | Item | Priority |
|---|---|---|
| E22 | Wages by occupation (BBS Labour Force Survey or wage-rate index): data-entry operator, customer-service agent, bank/MFI officer, legal assistant, QC inspector, office executive | P1 for RQ2 |
| E23 | Minutes per task today for each task family (literature, or 3–5 interviews or time studies with partner organisations) | P1 for RQ2 |
| E24 | Six organisation types (SME office, MFI branch network, bank contact centre, RMG factory QC line, government service desk, law firm), each with monthly volume per task family, the accuracy it needs, backup-power share, whether data must stay in Bangladesh, and in-house IT (yes/no) | P1 for RQ3 |
| E25 | Evidence that each task family matters in Bangladesh (e.g. RMG export share, MFI client numbers, contact-centre volumes, court case backlog), with sources | P2 |
| E26 | Rules on data residency for banks, telecom and government (Bangladesh Bank ICT guideline; status of the data protection law) | P2 |

### F. Forecast inputs
| # | Item | Priority |
|---|---|---|
| F27 | Verify the historical series in `planning/forecast_and_policy_sources.md` (being compiled): API price trends, GPU rental history, BERC tariff history, monthly FX, duty changes, IMF projections | P2 |

### G. Paper
| # | Item | Priority |
|---|---|---|
| G28 | Literature search record for the novelty claim: databases, search strings, date range | P2 |
| G29 | Intro [MISSING] items. From Track 1: the taka moved from 109.75 per USD (end-2023) to 123.34 (Sep 2026), about 12%; commercial power costs Tk 15.36/kWh after the June 2026 BERC revision. Import duty stays open until B9 | P2 |

## 5. Policy directions (provisional)

These are hypotheses to test, each tied to the result that would confirm or drop it. They must not be presented as findings before the RQ results exist.

**Update after the first taka costs (Section 1c):**
- **Strengthened:** 1 (Bangla per-task pricing), 2 (tax clarity, now mainly a compliance and access issue rather than a cost issue), 4 (shared compute for organisations that are data-restricted and below break-even), 5 (API for low-volume work; local hardware only at very high volume or under data rules), 8 (Bangla datasets).
- **Weakened:** 3 (import duty). Removing duty would barely move the local-vs-API break-even, which is in the millions of tasks a month. Duty relief matters mainly for data-restricted organisations.
- **New candidate, 10:** make offshore AI payments easy and legal for small firms. Card limits, FX access and a clear VAT and withholding route matter more than the price per token.

**Update after the sensitivity analysis and feasibility maps (Section 1d):**
- **Strengthened:**
  - **4 (shared public compute).** If data must stay in Bangladesh, local hardware costs 17–271× the API at 100,000 tasks a month but only 1–5× at 10M. Pooling demand across organisations is the main way to make data residency affordable.
  - **5 (API for most text work, local hardware for high-volume image tasks).** The cheapest API wins every text and OCR task on cost; fabric QC goes local from about 2M tasks a month.
  - **9 (skills), now in a new form: efficient serving.** At full load, speed and utilisation explain about two-thirds of local cost, and staff explains 10% at 100,000 tasks a month. Training in batched serving would do more than hardware subsidies.
- **Weakened:**
  - **6 (electricity).** Energy inputs explain under 1% of local-box cost variance at 100,000 tasks a month and about 6% at full load. No tariff or diesel change flips any decision.
  - **7 (FX and BDT billing).** FX within 120–145 explains about 1% of API cost variance. Keep it only as a payment-access point, merged with 10.
- **Still weak:** **3 (import duty).** A 15–20% hardware price change moves local cost but flips no decision at up to 1M tasks a month. It matters only for data-restricted organisations, by lowering their premium.

| # | Policy direction | Basis so far | Confirmed by |
|---|---|---|---|
| 1 | **Price and procure AI per Bangla task, not per token.** Public buyers (a2i, ministries, state banks) ask vendors for cost per Bangla task and tokenizer efficiency; fund Bangla-efficient open models and tokenizers as public goods | Measured: Bangla text needs 1.2–2.9× the tokens of English, depending on the tokenizer | Per-task API token counts; A1 cost per task |
| 2 | **Publish one clear tax rule for offshore AI and cloud payments.** A single NBR SRO on VAT, AIT and withholding; simplified registration for foreign providers so buyers are not taxed twice | Track 1: the largest unresolved input. A secondary source reports 15% reverse-charge VAT plus withholding, which may be reclaimable only by VAT-registered firms, so small firms could pay more | γ scenarios in RQ3, by organisation type |
| 3 | **Import duty on AI hardware.** If the FY2026-27 duty and VAT removal on computers and servers was enacted, extend it to loose GPU cards and accelerators and measure its effect. If not, consider targeted relief (universities, ICT-park firms, MSMEs) | Duty sets landed capex, which dominates B and C at low use. The FY2026-27 budget proposed removing duty on laptops, desktops and servers; enactment is unconfirmed | Break-even shift with and without duty. Recommend only if duty materially moves break-even |
| 4 | **Expand shared public compute**: upgrade the National Data Center GPU cloud and publish per-hour BDT pricing (compare India's subsidised compute programme) | The NDC launched a small GPU cloud in Jan 2026 (20+ older Volta GPUs, no published pricing). Many organisations must keep data in Bangladesh but have volumes below the owned-hardware break-even | Organisation types that are below break-even volume and data-restricted |
| 5 | **Small-model-first for narrow, high-volume public tasks** (form OCR, triage, receipts, defect screening); API for low-volume, open-ended work. Publish a one-page guide by monthly volume | Local models pass short closed tasks well but score ≤0.58 on Bangla knowledge Q&A | Break-even volumes and quality thresholds by task |
| 6 | **Electricity for AI rooms**: suitable industrial or time-of-use tariffs, solar plus battery for edge sites, backup cost in planning | Energy is small per query but material at high use: a box at ~300 W uses ~219 kWh a month | Energy share of monthly cost in RQ3 |
| 7 | **BDT billing and a local cloud presence**: encourage BDT-billed reselling or a local region; FX access for SME cloud payments | No hyperscaler region in Bangladesh, so FX moves pass straight into cost | FX sensitivity, 120–145 |
| 8 | **Public Bangla evaluation sets** for legal, finance, government forms and customer service | The scout found no usable public data for Bangla receipts, labelled finance text, real complaints, short legal judgments, health or agriculture Q&A, or handwritten forms. Several sets that do exist carry no licence or a non-commercial one | Taxonomy scout report (done) |
| 9 | **IT skills programmes** that lower the staff cost of running owned or local hardware | Staff is part of B and C fixed cost | Staff share of fixed cost |

## 6. Publishability
After phases 1–4 this is an applied techno-economic and policy paper. Suitable venues: Technological Forecasting and Social Change, Telecommunications Policy, Information Technology for Development, Technology in Society, ACM COMPASS.

**Strengths:**
- Measured local inference.
- A verified Bangladesh cost stack with evidence classes.
- The Bangla token cost.
- All four options in one framework.
- Global sensitivity analysis (Sobol) and feasibility maps, every input carrying its source and evidence class.

**Main risks:**
- The sensitivity analysis is done (Section 1d): API list price dominates API cost and γ comes second, while duty and energy do not flip the API-versus-local decision at up to 1M tasks a month. The open risks are API Bangla quality (D21) and batched throughput (C16).
- One local GPU type.
- Proxy tasks.
- Thin evidence on returns.

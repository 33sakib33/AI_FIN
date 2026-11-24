# Forecast series and policy comparators: source list for verification

Compiled: 1 Nov 2026 (desk research, WebSearch + WebFetch only; no hosted model APIs, no GPU use, no project data touched).
Purpose: a dated, sourced list of public data series and policy comparators for the paper on the cost of LLM deployment in Bangladesh (RQ1 forecast; RQ3 and policy section levers). This is a list for the team to verify, not a set of findings. Nothing here has been entered into project data.

Not re-researched (already held by the team): BERC June 2026 tariffs, BPC diesel Tk 115/L, Bangladesh Bank FX Aug-Sep 2026, bank card fee schedules (BRAC, City, EBL), cloud GPU list prices dated 1 Nov 2026. Where this research found later or conflicting information on a held item, it is flagged in the next section.

## Keys

Reliability class: **official** (government, regulator, central bank, multilateral) / **peer-reviewed** / **industry** (vendor, index provider, consultancy, trade press) / **grey** (preprint, working paper, think-tank or non-profit research, blog, aggregator).

Verification status (what I actually did):
- **F** = page opened and read by me this session; the facts stated come from that page.
- **S** = surfaced only in search results; URL and summary NOT confirmed from the page itself. Treat figures as leads.
- **X** = I tried to open it and the tool failed (HTTP 403, DNS or certificate error, or an unparseable PDF); contents unverified.

Where a figure is given, the source and date sit next to it. Quotes are avoided; everything is paraphrased.

## 0. Flags: items that may conflict with data the team already holds

1. **Diesel price (held: Tk 115/L).** bdnews24, 30 Sep 2026 (F): diesel stayed at Tk 115/L until the government added Tk 20/L on 20 Sep 2026 (effective 21 Sep), giving Tk 135/L, and kept Tk 135 for October. Reason given: higher global fuel prices linked to the war in West Asia; BPC had been losing money on fuel Mar-Aug 2026. The team's Tk 115 looks like a pre-21-Sep value. Check the capture date. URL: https://bdnews24.com/business/f3ub8nrf1p
   - A search summary (S, not opened) also reports an earlier Tk 15/L diesel rise on 18 Apr 2026, i.e. about Tk 35/L cumulative in under six months. Dhaka Tribune "Fuel hikes threaten millions as living costs soar": https://www.dhakatribune.com/amp/business/420370/fuel-hikes-threaten-millions-as-living-costs-soar
2. **BERC June 2026 tariffs (held).** Check the held numbers against two later revisions (both F):
   - Daily Star, 4 Jun 2026: BERC reversed the increase for lifeline (0-50 units, stays Tk 4.63/kWh) and first-slab (0-75 units, stays Tk 5.26/kWh) consumers; weighted-average retail falls from Tk 10.63 to Tk 10.40/kWh. https://www.thedailystar.net/news/environment/natural-resources/energy/news/berc-withdraws-electricity-price-hike-low-use-residential-consumers-4190646
   - Observer BD, 23 Aug 2026: BERC cut the average wholesale price from Tk 8.39 to Tk 8.20/kWh, applied from the June billing month; BERC says consumer bills are unaffected (internal adjustment). https://observerbd.com/news/589536
   - Original order (F), Daily Star 3 Jun 2026: weighted-average retail Tk 9.11 to Tk 10.63 (+16.68%), wholesale Tk 7.00 to Tk 8.39 (+19.85%), wheeling Tk 0.3135 to Tk 0.3886/kWh. https://www.thedailystar.net/news/environment/natural-resources/energy/news/electricity-price-hiked-consumers-pay-tk-152-more-kilowatt-hour-4189666
3. **Direction of cloud GPU prices (held: list prices 1 Nov 2026).** Several 2026 sources (section A2) report H100 rental prices RISING from late 2025 into 2026, after falling in 2024-25. A monotone-decline assumption for RQ1 is therefore not safe; see A2-3, A2-4.
4. **Customs duty on computers.** FY2026-27 budget proposals (11 Jun 2026) would drop duties and VAT on imported laptops, desktops and servers (A4-4). Whether this survived into the enacted Finance Act 2026 (NBR lists it as dated 6 Jul 2026) is NOT verified. Do not treat as law.

---

## A. Forecast series

### A1. LLM API price trends (price per million tokens; price at constant capability)

**A1-1. The plunging price of thought** - Luke Emberson and David Roodman, Epoch AI.
URL: https://epoch.ai/publications/the-plunging-price-of-thought
Date/coverage: published 22 Sep 2026; about 2023 to 2026, five benchmarks (maths, hard sciences, games); the authors argue the trend probably extends back to Nov 2021 using coarser evidence.
Provides: estimate that the cost of reaching a fixed performance level fell about 47% per quarter (roughly 13x per year) since 2023; says this is a constant-performance cost, not list price per token; data and code on GitHub, interactive plots, CC BY 4.0.
Access: free | Class: grey (research non-profit, not peer-reviewed) | Verified: F
Relevance: current headline estimate for the pace of API cost decline (RQ1, offshore-API option); use it as the upper end of a range, since other work (A1-3) finds a lower rate.

**A1-2. LLM inference prices have fallen rapidly but unequally across tasks** - Ben Cottier, Ben Snodin, David Owen, Tom Adamczewski, Epoch AI Data Insight.
URL: https://epoch.ai/data-insights/llm-inference-price-trends (same title and date also appear at https://epoch.ai/data-insights/ai-inference-price-trends)
Date/coverage: 12 Mar 2025; models released Nov 2021 (GPT-3) to Feb 2025 (Gemini 2.0 Flash); six benchmarks (MMLU, GPQA Diamond, MATH-500, MATH Level 5, HumanEval, LMSys Arena ELO); per-million-token prices and release dates in tables.
Provides: annual price declines at fixed performance milestones ranging from about 9x to 900x; about 40x per year for GPT-4-level on GPQA Diamond; authors caution the fastest declines were in the latest year and may not last. A search summary (S) says a later page update raised the median rate from about 50x to about 200x per year; I did not see that on the page text I read, so verify.
Access: free (CC BY per Epoch) | Class: grey | Verified: F (headline numbers); median-update claim S
Relevance: shows the spread of decline rates by capability level, which matters for choosing which capability tier the paper prices.

**A1-3. The Price of Progress: Price Performance and the Future of AI** - Hans Gundlach, Jayson Lynch, Matthias Mertens, Neil Thompson. arXiv:2511.23455.
URL: https://arxiv.org/abs/2511.23455
Date/coverage: v1 28 Nov 2025, v2 23 Mar 2026; uses Artificial Analysis and Epoch AI price data (historical Artificial Analysis snapshots via the Internet Archive, per a search summary); coverage period not stated on the abstract page.
Provides: cost to reach a fixed benchmark score for frontier models fell roughly 5x to 10x per year across knowledge, reasoning, maths and software-engineering tasks; algorithmic efficiency alone about 3x per year after removing open models and hardware price declines; cost of running the most advanced models rising 3x to 18x per year; recommends reporting benchmark costs.
Access: free | Class: grey (preprint; a NeurIPS 2025 workshop acceptance is reported in a search summary, but the arXiv page lists no venue, so do not call it peer-reviewed) | Verified: F (abstract page)
Relevance: a more conservative decline rate than A1-1, and the opposite-sign result for frontier models; useful for a low/central/high scenario band in RQ1. Appendix A reportedly links the price dataset (S).

**A1-4. Welcome to LLMflation: LLM inference cost is going down fast** - Guido Appenzeller, a16z.
URL: https://www.a16z.com/llmflation-llm-inference-cost
Date/coverage: 12 Nov 2024; Nov 2021 to late 2024.
Provides: price per million tokens at equal capability falling about 10x per year; at an MMLU score of 42, about $60 (GPT-3, Nov 2021) to $0.06 (Llama 3.2 3B), roughly 1,000x in three years; at MMLU 83 about 62x since GPT-4 (Mar 2023).
Access: free | Class: industry (VC blog) | Verified: F
Relevance: widely cited 10x/year reference point; useful as a comparator to the Epoch figures, not as primary evidence.

**A1-5. Artificial Analysis (model and API provider leaderboards)** - Artificial Analysis.
URL: https://artificialanalysis.ai/
Date/coverage: live site; I could not see a start date for the history charts.
Provides: cost per task on its Intelligence Index (split by token type), an Intelligence Index versus cost chart, and an API-provider leaderboard (price, speed, latency). The page does not state whether historical data are downloadable or whether API access is free; its data terms must be checked.
Access: web free; data and API terms unclear | Class: industry | Verified: F (home page only)
Relevance: the live source of price-versus-capability for the offshore-API option, and the upstream data for A1-2 and A1-3.

**A1-6. LLM demand paper (Mert Demirer and co-authors)** - working paper on demand using OpenRouter and Azure data.
URL: https://demirermert.github.io/Papers/Demirer_LLM_demand.pdf (301-redirects to https://www.mertdemirer.com/Papers/Demirer_LLM_demand.pdf)
Date/coverage: not verified.
Provides (per a search summary only): prices of models that were state of the art in 2023 fell about 1,000x, while the average price paid per token stayed roughly constant because users moved to better models.
Access: free | Class: grey (working paper) | Verified: X (fetch failed: file over the tool's 10 MB limit); S for the summary
Relevance: spend per token can stay flat even when price per capability falls; relevant to how the paper converts price decline into organisational cost.

**A1-7. BenchLM LLM pricing trends** - benchlm.ai (aggregator).
URL: https://www.benchlm.ai/llm-pricing-trends
Date/coverage: a search summary dates its data to Sep 2026.
Provides (per search summary only): frontier-model token prices up year on year while mid-tier prices fell slightly. Unverified claim from a low-grade aggregator.
Access: free | Class: grey (low reliability) | Verified: S
Relevance: flags that "prices are falling" is tier-dependent; do not cite without opening the page and its methodology.

### A2. Cloud GPU rental price history (H100 / A100 / L4 per GPU-hour)

No peer-reviewed or arXiv time series of GPU rental prices was found (see Gaps). The items below are index products and trade analyses. All are short histories (about 1 to 3 years).

**A2-1. Cloud GPU Rental Price Index** - Ekrem Sarı, AIMultiple.
URL: https://aimultiple.com/gpu-index
Date/coverage: history from Jul 2024; monthly publication (underlying data weekly); page shows update dates 16 Sep 2026 and 22 Sep 2026.
Provides: USD per GPU-hour, on-demand, spot and reserved tiers, 17 GPU models including H100, A100, L4, T4, L40S, H200; monthly medians per provider, GPU and tier, then medians across providers; excludes contract-sales quotes. A ZIP of summary data (seven CSVs) is free; granular data need a premium subscription.
Access: summary free, granular paid | Class: industry | Verified: F
Relevance: the only free multi-GPU series I found that includes L4 and A100 as well as H100; about 27 months is short for a 3-5-year forecast, so treat as a trend check, not a model input.

**A2-2. GPU Rental Price History dataset** - GetDeploying.
URL: https://getdeploying.com/dataset/gpu-prices (index page https://getdeploying.com/gpu-price-index returned HTTP 403 to my tool)
Date/coverage: weekly rows per GPU model and billing type; 103 GPU models, 92 providers; trailing 53-week window only; updated daily (page showed 1 Nov 2026).
Provides: minimum, maximum, median and provider-balanced median prices (USD per GPU-hour) plus provider and listing counts; CSV and JSON; CC BY 4.0.
Access: free | Class: industry | Verified: F (dataset page); X (index page)
Relevance: free and machine-readable but only about one year retained; the team should snapshot it now and keep archiving if it wants a longer self-built history (a data-collection step, not done here).

**A2-3. The Great GPU Shortage: Rental Capacity; Launching our H100 1 Year Rental Price Index** - SemiAnalysis.
URL: https://newsletter.semianalysis.com/p/the-great-gpu-shortage-rental-capacity
Date/coverage: 2 Apr 2026; monthly index of one-year contract prices built from surveys of 100+ market participants; start of the historical series not stated (SemiAnalysis says it has tracked contract prices for clients since 2023).
Provides: H100 one-year contract price rose almost 40%, from a low of $1.70 per GPU-hour in Oct 2025 to $2.35 by Mar 2026; first above $2 in late Jan 2026. The H100 one-year index is free on its dashboard; other GPUs and the full term structure are paywalled.
Access: H100 index free, rest paid | Class: industry | Verified: F
Relevance: direct evidence that rental prices can turn up (RQ1 sign risk). Contract, not on-demand, prices.

**A2-4. H100 Rental Price Over Time (2023-2025): A Complete Market Analysis** - Carmen Li, Silicon Data (index SDH100RT).
URL: https://www.silicondata.com/blog/h100-rental-price-over-time
Date/coverage: 21 Dec 2025; daily index (start date not stated); access terms not stated on the page.
Provides (as reported on the page): cohort medians per GPU-hour of about $7.76 for hyperscalers in Aug-Dec 2023, about $9.34 in Jun-Dec 2024, about $8.96 in Jan-May 2025, about $6.26 in Jul-Dec 2025; marketplace about $2.58 (2H 2024), $2.29 (Jan-May 2025), $1.95 (2H 2025); neocloud about $2.99, $3.50, $3.33 for the same periods. The page says its figures mix its own tracking with public prices, so they are not pure index values. A separate TechNews (Taiwan) item dated 4 Aug 2026 (F), citing Silicon Data, reports H100 moving from just under $2 in Jan 2026 toward $3 and H200 to about $5.50-$5.80: https://finance.technews.tw/2026/08/04/nvidia-a100-h100-and-h200-gpu-rental-rates-continue-to-price-upwards/
Access: unclear | Class: industry (vendor) | Verified: F
Relevance: the hyperscaler versus marketplace gap is central here, because the nearest regions for Bangladesh (Mumbai, Singapore) are hyperscaler regions.

**A2-5. Ornn Compute Price Index (OCPI)** - Ornn.
URL: official page not located (secondary coverage only, e.g. https://xenospectrum.com/en/a16z-gpu-rental-premium-ornn-index/ which returned HTTP 403 to my tool).
Date/coverage (per secondary coverage): daily index built from executed rental transactions; A100, H100, H200, B200, RTX PRO 6000; reported on Bloomberg Terminal from 2 Apr 2026; H100 reported at $2.94/hr on 25 May 2026 after a May spike; one report quotes A100 SXM4 $1.09, H100 SXM $3.03 for 25 Oct 2026. Secondary sources note Ornn also sells capacity priced against its own index (a conflict of interest).
Access: terminal/paid; some free summaries | Class: industry | Verified: S
Relevance: transaction-based A100 and H100 readings through Oct 2026 if the team can access them. Verify with Ornn's own methodology document before use.

**A2-6. $2 H100s: How the GPU Rental Bubble Burst** - Eugene Cheah, Latent Space.
URL: https://latent.space/p/gpu-bubble
Date/coverage: published 11 Oct (the page shows no year; context points to 2024); H100 rental 2023 to Aug 2024.
Provides: H100 rentals about $4.70/hr at 2023 start with spikes above $8; about $2.85 at start of 2024; $1-2/hr for small auctioned slices in Aug 2024; author's own estimate of at least 40% annual fall.
Access: free | Class: grey (blog) | Verified: F
Relevance: documents the 2023-24 falling leg; pair with A2-3 and A2-4 for the 2025-26 reversal.

**A2-7. Nvidia H100 Rental Price History and H200 Cost Trends 2026** - GPUSmith (aggregator).
URL: https://gpusmith.com/articles/h100-rental-price-history-trends
Date/coverage: published 13 Jul 2026, last updated 14 Oct 2026; compiles dated H100 prices from Latent Space, AIMultiple, Silicon Data, SemiAnalysis, AWS announcements.
Provides: a single timeline table (2023 to mid-2026) with its secondary citations. It reports an AWS on-demand H100 cut of 44% effective 1 Jun 2025, while Silicon Data's article (A2-4) says about 30%; this conflict is unresolved.
Access: free | Class: grey (aggregator) | Verified: F
Relevance: a map of leads to primary sources, not a primary source itself.

### A3. GPU hardware price-performance (FLOP/s per dollar)

**A3-1. Data on machine learning hardware** - Epoch AI.
URL: https://epoch.ai/data/machine-learning-hardware
Date/coverage: page shows last update 30 Oct 2026; more than 180 AI chips (GPUs, TPUs); release-year range not stated on the page.
Provides: chip specifications as a downloadable CSV (CC BY 4.0). A search summary (S) says prices are launch prices inflation-adjusted to 2024 USD and that Epoch cites roughly 30% a year improvement in performance per dollar; I did not confirm either on the page.
Access: free | Class: grey (open research data) | Verified: F (dataset page)
Relevance: the best open dataset to compute FLOP/s per dollar trends for the owned/colocated server and local-hardware options. Launch price is not Bangladesh landed cost.

**A3-2. Trends in GPU price-performance** - Marius Hobbhahn and Tamay Besiroglu, Epoch AI.
URL: https://epoch.ai/publications/trends-in-gpu-price-performance
Date/coverage: 27 Jun 2022; 470 GPU models released 2006-2021.
Provides: FLOP/s per dollar doubling time of about 2.5 years for all GPUs (regression estimate 2.46), about 2.95 years for top-performing GPUs, about 2.07 years for GPUs commonly used in ML.
Access: free | Class: grey | Verified: F
Relevance: the standard cited doubling-time range. Limitation: the data end in 2021 (pre-H100), so check against A3-1 for recent chips.

**A3-3. GPU price performance (chart)** - Our World in Data, republishing Epoch data.
URL: https://ourworldindata.org/grapher/gpu-price-performance
Date/coverage: search results show archived snapshots dated Sep 2025 to Mar 2026; a search summary says the last update was 10 Oct 2025 (S).
Provides: the same Epoch series as a chart with CSV download.
Access: free | Class: grey | Verified: S (my fetch of this URL returned unrelated content, so I could not confirm the page)
Relevance: convenient mirror if the Epoch CSV is awkward; confirm the series and licence before use.

### A4. Bangladesh macro and policy series

**Exchange rate (BDT per USD)**

**A4-1a. Taka exchange rate sheet** - Bangladesh Bank.
URL: https://www.bb.org.bd/en/index.php/econdata/exchangerate
Date/coverage: page showed the sheet effective 1 Nov 2026; USD bid, ask and weighted-average rate plus cross rates; history range not stated; has a "search previous data" tool and an archive link.
Provides: daily rates in .xls or .pdf.
Access: free | Class: official | Verified: F
Relevance: primary daily source; the team would need to aggregate to monthly averages itself unless using A4-1b.

**A4-1b. Major Economic Indicators: Monthly Update** - Bangladesh Bank, Monetary Policy Department.
URL pattern: https://www.bb.org.bd/pub/monthly/selectedecooind/2026_may.pdf (editions from 2023 to May 2026 surfaced in search; older ones use other file names)
Date/coverage: monthly; the May 2026 issue was the latest I saw in search, and I did not check for June-October 2026 issues.
Provides (per search summary, S): exchange-rate section, interbank rate, NEER/REER; the May 2026 issue says the taka depreciated about 0.10% from end-Jun 2025 to end-May 2026. A search summary also says Bangladesh Bank's own publication dates the crawling-peg mid-rate of Tk 117/USD to May 2024, while a Dhaka Courier piece dates it to May 2025: unresolved conflict, check.
Access: free | Class: official | Verified: X (PDF text could not be read by my tool; table layout unknown)
Relevance: official monthly series; confirm whether it gives period-average or end-period monthly rates.

**A4-1c. Official exchange rate, LCU per US$, period average (PA.NUS.FCRF)** - World Bank World Development Indicators API.
URL: https://api.worldbank.org/v2/country/BGD/indicator/PA.NUS.FCRF?format=json
Date/coverage: annual; API last-updated stamp 8 Oct 2026; I read 2018-2025.
Provides: annual average BDT per USD: 2018 83.47; 2019 84.45; 2020 84.87; 2021 85.08; 2022 91.75; 2023 106.31; 2024 115.60; 2025 121.92. Derived by me: the 2025 average is about 43% above the 2021 average.
Access: free | Class: official | Verified: F
Relevance: ready-made 8-year annual FX history for the USD-priced options (API and cloud rental) in BDT terms.

**A4-1d. CEIC Bangladesh exchange rate against USD** - CEIC (mirrors Bangladesh Bank).
URL: https://www.ceicdata.com/en/indicator/bangladesh/exchange-rate-against-usd
Date/coverage: monthly average; search summary quotes 122.31 for Nov 2025 and 122.00 for Oct 2025.
Access: paid for full download | Class: industry | Verified: S
Relevance: convenient monthly average if the team has a licence; otherwise use A4-1a or A4-1c.

**Electricity tariff revisions**

**A4-2a. BERC tariff orders (official source).** The domain berc.gov.bd did not resolve from my fetch tool (DNS failure for both berc.gov.bd and www.berc.gov.bd), so I could not open the official order PDFs or an order index. Class: official | Verified: X. The team should locate the order list directly.

**A4-2b. BERC June 2026 order, and revisions.** See Section 0, item 2 (all F): Daily Star 3 Jun 2026; Daily Star 4 Jun 2026; Observer BD 23 Aug 2026.

**A4-2c. Gazette notification: 8.50% retail power tariff rise** - Dhaka Tribune (via UNB).
URL: https://www.dhakatribune.com/bangladesh/power-energy/340667/gazette-notification-issued-to-raise-8.50%25-power
Date/coverage: 1 Mar 2024; effective 1 Feb 2024.
Provides: bulk Tk 6.70 to Tk 7.04/kWh (+5%); average retail Tk 8.25 to Tk 8.95 (+8.5%); lifeline Tk 4.35 to Tk 4.63. Distribution entities buy from BPDB at Tk 8.44 (230 kV), Tk 8.47 (132 kV), Tk 7.62 (33 kV) under a separate gazette dated 29 Feb 2024. This was a government gazette, not a BERC order.
Access: free | Class: industry (news report of an official gazette) | Verified: F
Relevance: the revision immediately before June 2026; fixes the baseline for the electricity lever.

**A4-2d. BERC subsidy estimate, 3 Jun 2026** - The Business Standard (UNB wire).
URL: https://www.tbsnews.net/bangladesh/energy/berc-estimates-power-sector-subsidy-tk41000-crore-2027-28-1453381
Date/coverage: 3 Jun 2026; FY2025-26 to FY2027-28.
Provides: BERC projects about Tk 56,000 crore of subsidy need over FY2025-26 to FY2027-28; the June revision brings in about Tk 14,200 crore; about Tk 41,000 crore remains for government support. Other measures: allowed return for BPDB generation companies cut from 12% to 6%; planned merit-order dispatch directive; review of capacity payments; 2,400 MW Rooppur plant and renewables as possible cost relief. The article describes no plan or timeline for ending subsidies; BERC says tariffs and subsidies cannot yet be cut. Note: the Daily Star (3 Jun 2026) describes the Tk 41,000 crore as annual; the two reports differ.
Access: free | Class: industry (news) | Verified: F
Relevance: the nearest thing to a "subsidy-removal plan" I found; it is an estimate, not a schedule.

**A4-2e. Earlier revisions (leads, all S):**
- TBS, "Energy regulator postpones retail power tariff adjustment processes": reports a BERC bulk rise of 19.92% to Tk 6.20/kWh (order 21 Nov 2022 per one source, effective 1 Dec per another), then a government executive-order rise of 5% on 12 Jan 2023 while BERC's own recommended retail rise of 15.43% was postponed. https://www.tbsnews.net/bangladesh/energy/energy-regulator-postpones-retail-power-tariff-adjustment-processes-568490
- A search summary reports a BERC order effective 1 Mar 2020 that raised bulk by 8.40% to Tk 5.17/kWh. I did not record which article it came from, so the source is unidentified and the claim needs a source before use.
- ADB "Tariff analysis" (project 42378-014): official multilateral document with FY2010-11 BPDB bulk-supply cost and tariff and a note on BERC's March 2012 decision. https://www.adb.org/sites/default/files/linked-documents/42378-014-ban-oth-05.pdf
- JICA report: FY2014-15 average bulk supply tariff about Tk 4.69/kWh, retail about Tk 6.26/kWh. https://openjicareport.jica.go.jp/pdf/12269759_03.pdf
- IEEFA, "Fixing Bangladesh's Power Sector", Dec 2024 (grey; X, PDF text unreadable by my tool): https://ieefa.org/sites/default/files/2024-12/Fixing%20Bangladesh%E2%80%99s%20Power%20Sector_Dec2024.pdf
Relevance: starting points for a 2010-2026 revision timeline (see Gaps: no official order list found).

**Diesel price history**

**A4-3a. Diesel price notices (official source).** BPC's site (https://bpc.gov.bd/) failed with a certificate error in my tool; I did not find an official time series. Price announcements come from the Ministry of Power, Energy and Mineral Resources, usually as press releases. Class: official | Verified: X.

**A4-3b. Bangladesh keeps diesel, petrol, octane and kerosene prices unchanged in October** - bdnews24.
URL: https://bdnews24.com/business/f3ub8nrf1p
Date/coverage: 30 Sep 2026.
Provides: diesel Tk 115 to Tk 135 on 21 Sep 2026; unchanged from 1 Oct. See Section 0, item 1.
Access: free | Class: industry (news) | Verified: F

**A4-3c. Earlier history (leads, all S, press reports):** Tk 68/L in 2013 and Tk 65/L after a Tk 3 cut in 2016 (TBS, https://www.tbsnews.net/node/325822); Tk 65 to Tk 80 in late 2021 (UNB, https://unb.com.bd/category/Bangladesh/diesel-kerosene-prices-raised-to-tk-80-per-litre/81683); Tk 80 to Tk 114 on 5 Aug 2022, re-fixed at Tk 109 on 30 Aug 2022 (Financial Express, https://old.thefinancialexpress.com.bd/national/prices-of-all-fuel-oils-raised-1659751903?amp=true, and Prothom Alo, https://en.prothomalo.com/amp/story/bangladesh/b4rzl83rgh). Nothing found for 2010-2012 or for the path from Aug 2022 to the pre-April-2026 price (implied by the Apr 2026 report to be about Tk 100).

**Customs duty on computer hardware**

**A4-4a. Finance Acts index** - National Board of Revenue.
URL: https://nbr.gov.bd/regulations/acts/finance-acts/eng
Date/coverage: lists 19 Finance Acts and ordinances, 2009 to Finance Act 2026 (dated 6 Jul 2026), each with a PDF link, for example https://nbr.gov.bd/uploads/acts/Finance_Act_2026.pdf and https://nbr.gov.bd/uploads/acts/Finance_Act-2024.pdf. Dates for 2009-2015 show 8 Apr 2016, likely the upload date.
Provides: primary legal text. I opened the index only, not the Acts. Customs tariff rates on specific tariff lines are normally set in the Customs Tariff schedule and in SROs, so the Acts alone may not give a duty series.
Access: free | Class: official | Verified: F (index)
Relevance: starting point for the Finance Act 2026 check noted in Section 0.

**A4-4b. SRO 214/2025 (file name suggests "Computer Digital Device")** - NBR.
URL: https://nbr.gov.bd/uploads/sros/236._SRO-214-2025-Computer-Digital-Device-Del-New_.pdf
Provides: unknown. Bengali text; my tool could not read it. The PDF metadata shows a creation date of 30 Jun 2026, which may not be the issue date. Do not cite its content until someone reads it.
Access: free | Class: official | Verified: X

**A4-4c. Budget 2026-27: Products, services that could become cheaper** - bdnews24.
URL: https://bdnews24.com/business/b1fe27f95774
Date/coverage: published 11 Jun 2026, updated 8 Sep 2026.
Provides: budget PROPOSALS to drop customs duty, regulatory duty, supplementary duty and VAT on imports of laptops, desktops, servers, printers and monitors; SSDs lose regulatory duty, supplementary duty and VAT but keep a 5% customs duty; advance tax on imports of printers, portable data-processing machines, flash memory and monitors cut from 5% to 2%; POS machines customs duty 10% to 5%. Data centres are not mentioned.
Access: free | Class: industry (news) | Verified: F
Relevance: the most direct hardware-duty lever for the owned/colocated and local-hardware options (RQ3). Status of enactment unverified (Section 0, item 4).

**A4-4d. Historical context on computer duty (leads, S):**
- Daily Star archive, 16 Jun 2007: computers and software reported to have had zero duty since 1998-99; 2002 budget proposed 7.5% on hardware. https://archive.thedailystar.net/2007/06/16/d70616050161.htm
- TBS, Computer Samity on the 5% additional duty on laptops (FY2024-25 proposals): https://www.tbsnews.net/node/872031
- Dhaka Tribune, "Budget FY25: laptops to become more affordable": https://www.dhakatribune.com/amp/bangladesh/348575/budget-fy25-laptops-to-become-more-affordable
Accounts of the FY2024-25 duty and VAT treatment of laptops conflict across search summaries (5%, 10%, VAT exempt, total burden 20.5% or 31%). Do not use these figures without the Finance Act or customs notification.
- PwC "Key budget proposals 2026": https://www.pwc.com/bd/en/assets/pdfs/budget/key-budget-proposals-2026.pdf (X, HTTP 403).

**Official projections**

**A4-5a. Bangladesh: 2025 Article IV consultation, press release** - IMF.
URL: https://www.imf.org/en/news/articles/2026/01/30/pr-26029-bangladesh-imf-executive-board-concludes-2025-article-iv-consultation
Date/coverage: Board concluded 26 Jan 2026; published 30 Jan 2026.
Provides: growth 3.7% in FY25, projected 4.7% in FY26 and FY27, about 6% medium term; inflation 8.2% year on year in Oct 2025, projected 8.9% in FY26 and about 6% in FY27; advice to implement the new exchange-rate framework with more flexibility, keep policy tight, rationalise subsidies and strengthen the finances of energy state enterprises. No exchange-rate path in the press release.
Staff report: IMF Country Report No. 26/024 (per the IDEAS/RePEc listing, which gives only the year 2026): https://ideas.repec.org/p/imf/imfscr/2026-024.html (F); IMF PDF URL from search (not opened): https://www.imf.org/-/media/files/publications/cr/2026/english/1bgdea2026001-source-pdf.pdf
Access: free | Class: official | Verified: F (press release, RePEc entry)
Relevance: official macro and FX-policy projection; note that growth forecasts have since been cut (A4-5b).

**A4-5b. Growth downgrades, October 2026** - bdnews24, 6 Oct 2026 (F).
URL: https://bdnews24.com/economy/kvj6d4hubo
Provides: World Bank cut FY2026-27 growth to 3.4% with 3.9% for FY2027-28 (earlier projections 4.6% in June and 6.1% in January); a headline in the page says the IMF cut its forecast to 3.2%, with no details. No FY27 inflation or exchange-rate projection in this article.
Access: free | Class: industry (news) | Verified: F
Relevance: shows the IMF Article IV numbers above are stale.

**A4-5c. Bangladesh Development Update, October 2026** - World Bank (press release 6 Oct 2026).
URL: https://www.worldbank.org/en/news/press-release/2026/10/06/bangladesh-needs-urgent-financial-energy-and-revenue-reforms-to-restore-growth-cre
Provides (per search summary, S): growth 3.4% in FY26 and FY27, 3.9% FY28; NPL ratio 33.2% (Jun 2026); revenue about 8.3% of GDP; energy, fertiliser and social-protection spending about 3.5% of GDP ($17.4 bn); special focus on subsidy and social-protection targeting. I have no FX or inflation projection from it.
Access: free | Class: official | Verified: S (press release page not opened)

**A4-5d. World Economic Outlook, October 2026** - IMF.
URL: https://www.imf.org/en/publications/weo/issues/2026/10/13/world-economic-outlook-october-2026
Provides: Bangladesh series are in the WEO database (fiscal-year basis per the database appendix); I did not retrieve the Bangladesh numbers. The IMF DataMapper profile page (https://www.imf.org/external/datamapper/profile/BGD) loads dynamically and could not be read.
Access: free | Class: official | Verified: S / X

**A4-5e. Lead on a new IMF programme.** A search summary (S) mentions a July 2026 IMF staff visit following a Bangladesh request for a new Fund-supported programme, with growth of 3.5% projected for FY27 (UNB: https://unb.com.bd/category/Business/economic-growth-may-slow-to-35-in-fy27-imf-staff-team/190799). Not opened.

---

## B. Policy context and comparators

### B1. Bangladesh AI policy and public compute

**B1-1. National Strategy for Artificial Intelligence - Bangladesh** - ICT Division (strategy dated March 2020 per a search summary).
URL (third-party copy): https://cdn2.ogrlegal.com/files/telecom/policy/National_Strategy_for_Artificial_intelligence_Bangladesh.pdf ; Bangladesh Computer Council portal copy of "Draft Version 3.0" (per search summary): https://bcc.portal.gov.bd/sites/default/files/files/bcc.portal.gov.bd/files/6d35d6a1_eb2d_48ac_80ff_2016cf3f3689/2023-05-23-12-48-e2e91fb83f6b1839303805f4753e86b3.pdf
Provides: the earlier national AI strategy; secondary summaries say it set sector priorities and a five-year roadmap (unverified). The official ICT Division copy was not located.
Access: free | Class: official (document), third-party host | Verified: X (PDF unreadable)
Relevance: baseline policy; a Jan 2026 commentary (B1-3) says most of its roadmaps were not carried out.

**B1-2. National Artificial Intelligence Policy 2024 (Draft)** - ICT Division; summary page by regulations.ai.
URL: https://regulations.ai/regulations/RAI-BD-NA-NAI2DXX-2024
Date/coverage: published Apr 2024; the page lists it as still a draft as of 10 Sep 2026.
Provides: a risk-based framework, a proposed National AI Centre of Excellence and an advisory council; penalties deferred to a future AI Act. On compute, it proposes shared computing resources but gives no capacity, funding or data-centre commitments (per the summary).
Access: free | Class: grey (secondary summary of an official draft; the draft itself not located) | Verified: F (summary page)
Relevance: shows that the policy text itself has no funded public-compute commitment.

**B1-3. Draft National AI Policy 2026-2030** - ICT Division.
Sources: Digi Bangla Tech, 28 Jan 2026 (F): https://digibanglatech.news/165642 ; Policy Magazine, "Bangladesh's AI Moment: Testing the Implementation Gap", Anil Wasif, 28 Jan 2026 (F): https://www.policymagazine.ca/?p=86978
Provides: draft opened for public feedback via aipolicy.gov.bd/feedback; risk tiers, bans on mass surveillance and social scoring, impact assessments for high-risk systems, secure data sharing building on the 2025 data ordinance. The Policy Magazine piece cites a UNESCO-UNDP readiness assessment that found GPU scarcity and a Bangla-language AI infrastructure gap, notes that the National Data Governance and Innovation Agency had no establishment timeline, and says status depends on the post-February-2026 election government. Neither article describes compute or data-centre commitments in the draft. A Daily Star report (X, HTTP 403) reportedly says the draft makes a Bangla LLM a cornerstone: https://online-d11.thedailystar.net/business/economy/news/draft-ai-policy-targets-innovation-better-public-services-4090431
Access: free | Class: industry (news/commentary on an official draft) | Verified: F (two pages)
Relevance: current policy direction; finalisation status after the 2026 election is unknown to me.

**B1-4. Bangladesh expands high-performance computing for research and AI** - Dhaka Tribune.
URL: https://www.dhakatribune.com/science-technology-environment/401027/bangladesh-expands-high-performance-computing-for
Date/coverage: 14 Jan 2026.
Provides: the National Data Center launched a GPU Cloud and PaaS under the BDSAT project (ICT Division, World Bank support); Hi-Tech Park Authority contributed more than 20 NVIDIA Volta tensor-core GPUs, described as the first public-sector facility of its kind; researchers, students and gaming companies can request access by email; no pricing or subsidy stated.
Access: free | Class: industry (news) | Verified: F
Relevance: the closest existing Bangladeshi public-compute analogue for the public-compute lever (RQ3); Volta-class and about 20 GPUs is small and old.

**B1-5. Bangladesh Data Center Company Limited (BDCCL) / National Data Center.**
URL: https://bdccl.portal.gov.bd/ (pages surfaced in search, not opened). Search summaries describe a state-owned Tier IV facility at Kaliakair with Uptime Institute certification and a company statement that any Bangladeshi organisation can host data there; cost and funding figures conflict across sources (Tk 1,500 crore vs Tk 1,600 crore). BSS on added cloud services at the NDC: https://b.bssnews.net/others/354723 (S).
Access: free | Class: official (portal) / industry | Verified: S
Relevance: domestic hosting option for the owned/colocated and data-residency cases.

**B1-6. Cloud policy.** The government describes a cloud-first approach rather than data localisation (statement in Financial Express, 25 Oct 2025, F, see B3-1). I did not locate the text of a Bangladesh cloud policy. A search result mentions a 2021 draft Cloud Computing Policy (RAPID presentation, S, https://www.rapidbd.org/wp-content/uploads/2023/03/2023-Digital-sectors-cross-border-data-flows_27Feb2023.pdf) and the Government Information Security Manual (GoBISM) 2016 from the Bangladesh Computer Council as guidance for agencies using cloud (S, not opened).

### B2. Tax treatment of payments to non-resident digital or cloud providers (LEGALLY UNCERTAIN: confirm in primary law)

**B2-1. Bangladesh: Other taxes (VAT)** - PwC Worldwide Tax Summaries.
URL: https://taxsummaries.pwc.com/bangladesh/corporate/other-taxes
Date/coverage: page "last reviewed" 31 Jul 2026.
Provides: imported services attract 15% VAT under reverse charge, with the importer accounting for it; when payment is remitted the bank or authorised dealer deposits the VAT (a-challan) which serves as the invoice and, if the service qualifies, as input credit. Non-resident suppliers of electronic services to VAT-unregistered customers must register through a VAT agent and file (Mushak 9.1) quarterly or monthly; no local presence or Bangladeshi bank account is required. Standard VAT rate 15%.
Access: free | Class: industry (reputable secondary) | Verified: F
Relevance: whether the 15% falls on API and cloud invoices paid by organisations (and who bears it) is a cost lever for the offshore options.

**B2-2. Bangladesh: Withholding taxes** - PwC Worldwide Tax Summaries.
URL: https://taxsummaries.pwc.com/bangladesh/corporate/withholding-taxes
Date/coverage: last reviewed 31 Jul 2026.
Provides: non-treaty withholding rates for non-resident recipients: royalties 20%; technical-services fees 20% if paid to an individual and 10% if to another entity; rental of machinery and equipment 7.5%; digital marketing 10%; courier and bandwidth 10%; other payments 20%; treaty rates and NBR certificate for lower or nil deduction. It does not say how per-hour GPU rental or per-token API fees are classified. That classification (royalty, technical fee, equipment rental, or "other") is the open legal question and is NOT answered by this page.
Access: free | Class: industry (reputable secondary) | Verified: F
Relevance: rate bands (7.5% to 20%) bracket the possible withholding cost on offshore payments.

**B2-3. Income Tax Act, 2023 (English texts, Income Tax (Amendment) Ordinance 59/2025)** - NBR.
URL (listing): https://nbr.gov.bd/regulations/acts/income-tax-acts/eng ; authentic English text dated 20 Nov 2025 under S.R.O. 404-Law/2025 as listed: https://nbr.gov.bd/uploads/acts/3190-SRO-404-NBR-16_October_2025(10455-10741).pdf ; English version dated 23 Oct 2025: https://nbr.gov.bd/uploads/acts/Income_tax_act_2023.pdf
Provides: primary law. I did not read the withholding sections. Search snippets show the Act defines fees for technical services and royalties and taxes them where used in a Bangladesh business or sourced from Bangladesh. Older NBR guides citing sections 52A and 56 refer to the repealed 1984 Ordinance.
Access: free | Class: official | Verified: F (listing only); X for contents
Relevance: the place to resolve B2-2's classification question.

**B2-4. Dilemma of VAT registration of non-resident entities and their VAT agents** - The Daily Star.
URL: https://www.thedailystar.net/business/news/dilemma-vat-registration-non-resident-entities-and-their-vat-agents-2069317
Date/coverage: 30-31 Mar 2021; VAT regime effective 1 Jul 2019.
Provides: foreign service providers must register and appoint an NBR-approved local agent who is jointly and severally liable; two years in, no agent applications and no non-resident registrations had been received; the online system for non-residents was not working; no clear payment route for non-residents. Dated: it describes 2021, not today.
Access: free | Class: industry (news/analysis) | Verified: F
Relevance: explains why the reverse-charge route (B2-1) matters in practice for payments to foreign providers.

**B2-5. Finance Act, 2026 and FY2026-27 budget proposals on digital businesses.**
Primary text (not read): https://nbr.gov.bd/uploads/acts/Finance_Act_2026.pdf (NBR date 6 Jul 2026).
Leads (all S, proposals unless stated): a single secondary source says the Finance Act 2026 widened reverse charge to all imported services from 1 Jul 2026 (https://lookuptax.com/docs/country/bangladesh): UNVERIFIED, conflicts with older descriptions. Search results also mention a proposed "digital presence" test (100,000 or more digital customers or subscribers) and a possible withdrawal of a 7.5% withholding tax on creators' income from international platforms; I could not pin down which article stated each (candidates: the Dhaka Tribune pre-budget item https://www.dhakatribune.com/amp/business/412184/fy27-budget-may-offer-tax-relief-for-solar-sector and the PwC budget PDF in A4-4d, which returned HTTP 403). Enactment not confirmed.
Class: official (Act) / industry (leads) | Verified: S / X
Relevance: a "digital presence" test could change who pays tax on offshore API and cloud revenue; read the Act.

### B3. Data protection and localisation (LEGALLY UNCERTAIN: sources conflict on status)

**B3-1. No mandatory data localisation in final PDPO** - The Financial Express.
URL: https://thefinancialexpress.com.bd/national/no-mandatory-data-localisation-in-final-pdpo
Date/coverage: 25 Oct 2025.
Provides: government statement (open letter by the special assistant on ICT) that the finalised Personal Data Protection Ordinance does not require all personal data to be stored in Bangladesh; "cloud-first" not "localisation-first"; data may be stored and processed abroad if platforms stay accountable to Bangladeshi courts; a narrow restricted category (national ID numbers, biometrics, voter rolls, dates of birth, core banking identifiers per the statement); 18-month compliance period; a planned authority. This is a government clarification as reported by the press, not the ordinance text.
Access: free | Class: industry (news carrying a government statement) | Verified: F
Relevance: sets the baseline expectation that offshore LLM use is not blanket-banned for personal data.

**B3-2. Personal Data Protection Ordinance, 2025.** Search summaries (S) say Council of Advisers approval 9 Oct 2025, gazetted 6 Nov 2025, Ordinance No. 61 of 2025, with an authority power (cited as Article 29(7) by an industry critic) to order relocation of cloud infrastructure within 60 days. Gazette text not located. Related companion law reported as the National Data Governance Ordinance 2025 (also called National Data Management Ordinance; authority name differs across sources; 68 sections): TBS https://www.tbsnews.net/node/1281356 (S).
Class: official (law) / industry (reports) | Verified: S

**B3-3. Personal Data Protection (Amendment) Ordinance, 2026 (Ordinance No. 23 of 2026)** - Digital Policy Alert tracker.
URL: https://digitalpolicyalert.org/event/38601-president-implemented-personal-data-protection-amendment-ordinance-2026-ordinance-no-23-of-2026
Date/coverage: promulgated 5 Feb 2026 and in force on that date (F); the entry is tagged as affecting cloud and storage providers, but the detail is behind a sign-in.
Provides (S, from a linked change entry https://digitalpolicyalert.org/change/18757-personal-data-protection-amendment-ordinance-2026-ordinance-no-23-of-2026, not opened): reportedly narrows localisation to at least one synchronised real-time copy within Bangladesh of cloud-stored data that is "restricted" or processed by Critical Information Infrastructure (as defined in the Cyber Security Ordinance 2025). Press reports say the amendment eased earlier localisation and penalty provisions after objections from technology firms (e.g. https://en.techworldbd.com/news/325, S).
Access: free (partly gated) | Class: industry (tracker) | Verified: F (title/date), S (content)
Relevance: if confirmed, a local copy requirement raises cost for offshore options handling restricted or CII data (banks, telecom, government).

**B3-4. An Overview of Bangladesh's Personal Data Protection Act, 2026** - Securiti (vendor).
URL: https://securiti.ai/bangladesh-personal-data-protection-act-overview/
Date/coverage: 29 Jun 2026.
Provides: says Parliament repealed the 2025 Ordinance and passed the Act as Law 63 of 2026 in April 2026 (no exact day); transfers classed by sensitivity; large-scale transfers of ID, passport, tax-ID, biometric, genetic and criminal-record data restricted; authority can suspend transfers; no general localisation mandate and cloud not addressed in the summary; no effective date or transition period stated. Single vendor source; naming of the regulator is inconsistent within the page.
Conflict: a CCIA paper of April 2026 (title confirmed; contents unreadable by my tool) is reported in a search summary as saying the revised text was still awaiting parliamentary approval: https://ccianet.org/wp-content/uploads/2026/04/CCIA-Views-on-Bangladeshs-Personal-Data-Protection-Ordinance.pdf
Access: free | Class: industry (vendor); CCIA grey (industry advocacy) | Verified: F (Securiti); X (CCIA)
Relevance: the current statutory status must be confirmed from the gazette or Parliament record before the paper states it.

**B3-5. Cyber Security Ordinance, 2025 (Ordinance No. 25 of 2025).** Search summaries (S): gazetted 21 May 2025, repealing the Cyber Security Act 2023; keeps the National Cyber Security Agency and Council; criminalises unauthorised access to Critical Information Infrastructure; officials say 35 institutions are listed as CII. Sources: https://digitalpolicyalert.org/event/38587-cyber-security-ordinance-2025-ordinance-no-25-of-2025-enters-into-force ; https://today.thefinancialexpress.com.bd/print/govt-issues-gazette-of-cyber-security-ordinance-1747937964
Class: official (law) / industry (reports) | Verified: S
Relevance: the CII definition decides which organisations face the cloud local-copy duty (B3-3).

**B3-6. Guideline on ICT Security, Version 4.0 (2023)** - Bangladesh Bank.
URL (from search, not opened): https://www.bb.org.bd/aboutus/regulationguideline/brpd/jun192023_ictsecurityv4.pdf ; circular (secondary citation): https://www.bb.org.bd/mediaroom/circulars/brpd/jun192023brpd10.pdf
Date/coverage: 2023; release date conflicts (April vs June 2023 across sources); applies to banks, NBFIs, MFS providers, PSPs, PSOs, white-label ATMs and merchant acquirers per vendor material.
Access: free | Class: official | Verified: S
Relevance: the governing ICT-security baseline for banks; I could not confirm what it says on offshore hosting.

**B3-7. Guidelines on Cloud Computing, Circular No. 05, 16 Mar 2023** - Bangladesh Bank (Banking Regulation and Policy Department).
URLs: VDB Loi summary (F) https://vdb-loi.com/bd_publications/circular-no-05-dated-16-march-2023-issued-by-the-banking-regulation-and-policy-department-of-the-bangladesh-bank-on-guidelines-on-cloud-computing/ ; Financial Express, 17 Mar 2023 (F) https://thefinancialexpress.com.bd/trade/central-bank-issues-cloud-computing-guideline-for-financial-sector
Provides: applies to banks, NBFIs, mobile financial services, payment system operators and other financial service providers; compliance by Dec 2023; the central bank gets monitoring access; due diligence, security, privacy, business continuity; no specific provider or deployment model prescribed. Neither summary mentions data location or approval for offshore cloud, so that is unresolved; read the circular itself on bb.org.bd.
Access: free | Class: official (circular), summaries industry | Verified: F (summaries)
Relevance: central for banks choosing offshore API or rented GPU.

**B3-8. Other leads (S):** one secondary source states that section 12 of the Bank Companies Act 1991 bars a bank from moving business records outside Bangladesh without prior Bangladesh Bank permission (appeared among results for Bangladesh Bank cloud rules, possibly the Daily Star opinion https://www.thedailystar.net/opinion/business-analysis/news/case-adoption-cloud-services-and-related-legal-framework-1796569; not opened; UNVERIFIED). A search snippet mentions a mandatory Bangladesh Bank cybersecurity framework with a Dec 2026 compliance deadline: UNVERIFIED single mention. RAPID/CUTS research on the economic cost of cross-border data-flow restrictions: https://www.rapidbd.org/wp-content/uploads/2022/12/Impact-of-Cross-Border-Data-Flow-Restrictions-on-Bangladesh-Economy-Report-Two.pdf (grey, S).

### B4. Comparator public-compute programmes and duty/incentive treatment

**B4-1. India: IndiaAI Mission compute portal (subsidised GPU access).**
Sources (all S unless noted): Minister's statement of GPUs at about Rs 67 per hour (March 2025) reported by ETV Bharat https://www.etvbharat.com/en/!bharat/gpus-indiaai-compute-portal-it-minister-ashwini-vaishnaw-enn25030606333 and Millennium Post https://www.millenniumpost.in/business/gpus-will-be-available-at-rs-67hr-on-indiaai-compute-portal-vaishnaw-601438 ; Business Standard analysis dated 29 Jun 2026 (X, HTTP 403) https://business-standard.com/technology/artificial-intelligence/india-ai-compute-race-subsidised-gpu-capability-gap-126062900734_1.html ; official portal named in a search summary as compute.indiaai.gov.in (not opened).
Provides: a state-subsidised GPU pool at roughly Rs 65-67 per GPU-hour for startups, academia and researchers (blog and aggregator sources put the average near Rs 65 and about Rs 92 for an H100). Capacity numbers conflict across sources (about 34,300-34,400 GPUs; "more than 38,000 onboarded"). One aggregator reports empanelled-bid prices of about Rs 115.85 (standard) and about Rs 150 (high-end): UNVERIFIED.
Access: free | Class: industry (news) | Verified: S
Relevance: the standard reference for a public-compute lever (RQ3). Obtain the official rate card and eligibility before citing numbers.

**B4-2. India: Budget 2026 data-centre tax holiday** - India Briefing (Archana Rao).
URL: https://www.india-briefing.com/news/india-union-budget-2026-cloud-data-centers-tax-incentives-42311.html/
Date/coverage: 2 Feb 2026 (budget presented 1 Feb 2026).
Provides: income from data-centre services linked to India exempt until 31 Mar 2047 for notified foreign companies serving customers from specified Indian data centres, with conditions (no ownership or operation of the facility; sales to Indian customers via an Indian reseller); 15% safe-harbour margin for related-party data-centre services; IT/ITeS safe-harbour ceiling raised from INR 3 bn to INR 20 bn. A search summary found no customs-duty exemption for GPU servers in the budget (the customs waiver noted was for nuclear power goods): UNVERIFIED either way.
Access: free | Class: industry (professional-services publisher) | Verified: F
Relevance: a comparator on a tax lever aimed at hosting foreign cloud capacity locally.

**B4-3. Pakistan.**
Leads (S): National AI Policy approved by cabinet (Express Tribune https://tribune.com.pk/story/2558712/cabinet-approves-hajj-2026-national-ai-policies; date not verified); 2,000 MW of surplus electricity earmarked for AI data centres and bitcoin mining (Dawn https://www.dawn.com/news/1913238 and https://www.dawn.com/news/1913342; dates not verified); Finance Bill FY2026-27 presented 12 Jun 2026 with 0% customs duty on submarine cable landing station equipment and no GPU or server duty relief found (ProPakistani https://propakistani.pk/2026/06/13/federal-budget-fy2026-27-advances-ministry-of-it-telecoms-vision-for-a-digital-nation-pakistan/); first locally hosted AI cloud (Arab News https://www.arabnews.pk/node/2624100/pakistan; date not verified). Presented bill, not confirmed enacted.
Class: industry (news) | Verified: S

**B4-4. Sri Lanka.**
Leads (S): National AI Strategy for Sri Lanka, Ministry of Technology (documents https://mot.gov.lk/assets/files/National_AI_strategy_for_Sri_Lanka-08a88c78d541a0746aeb8c71ed312231.pdf and annexes https://mot.gov.lk/assets/files/National_AI_strategy_Annexes-a07a4000e1cb01b59a67dcf0dae77f15.pdf; commentary labels it 2024-2028; date unverified). Budget 2026: Rs 500 million set aside to attract data-centre investment with subsidised land, lower initial electricity rates and green-energy subsidies (Sunday Times, 23 Nov 2025: https://www.sundaytimes.lk/251123/business-times/sri-lanka-risks-losing-ai-future-without-urgent-investment-push-621550.html). KPMG Budget Analysis 2026 snapshot says customs duty bands are being revised to 0/10/20/30% from April 2026; treatment of computer equipment not shown: https://assets.kpmg.com/content/dam/kpmg/lk/pdf/2025/Budget_Analysis_2026_Snapshot_Report.pdf
Class: official (strategy), industry (press, KPMG) | Verified: S

**B4-5. Vietnam: Law on Digital Technology Industry.**
Leads (S, none official): adopted by the National Assembly in June 2025 and effective Jan 2026 per search summaries; Vietnam Briefing https://www.vietnam-briefing.com/news/vietnam-passes-first-ever-law-on-digital-technology-industry.html ; Baker McKenzie https://insightplus.bakermckenzie.com/bm/data-technology/vietnam-digital-technology-law-legal-foundations-and-strategic-incentives-to-accelerate-digital-economic-growth ; Ministry of Science and Technology page https://english.mst.gov.vn/national-assembly-adopts-law-on-digital-technology-industry-197250616203643956.htm . Reported incentives include preferential corporate income tax for AI and data-centre activities, import-duty exemption for hi-tech equipment on large projects, and land-rent relief, but sources CONFLICT on rates (10% for 15 years vs 17% for 10 years; 5% for 37 years on very large projects) and thresholds. GPUs are not named in anything I saw.
Class: industry (law-firm and news summaries) | Verified: S

**B4-6. Indonesia.**
Leads (S): Makarim & Taira S. advisory on data-centre investment in Indonesia (about Mar 2026) lists non-collection of import duty on capital goods during construction as part of an incentive package tied to a tax-holiday regime: https://www.makarim.com/news/data-center-investments-and-opportunities-in-indonesia . CNA (Oct 2026, Chinese) reports the general data-centre tax-holiday application window closed at end-2025, with a replacement under Pillar Two awaiting regulation: https://www.cna.com.tw/business/chinese/446271 . Danantara sovereign AI fund plans: https://futurumgroup.com/insights/from-blaize-to-nvidia-why-is-ai-infrastructure-converging-on-indonesia/ . No official Ministry of Finance regulation found; current duty status on GPU servers unclear.
Class: industry | Verified: S

**B4-7. Kenya.**
Leads (S): National AI Strategy 2025-2030, launched 27 Mar 2025 (summary https://regulations.ai/regulations/RAI-KE-NA-KNAISXX-2025 ; implementation roadmap PDF https://maarifa.cog.go.ke/sites/default/files/2026-01/Kenya%20National%20AI%20Strategy%202025-2030%20Implementation%20Roadmap_1.pdf ). A vendor blog claims reduced corporate tax and import-duty exemption for data centres in special economic zones (https://evernex.com/blog/why-data-center-growth-kenya-needs-reliable-infrastructure/); no statutory citation, UNVERIFIED.
Class: official (strategy), industry (blog) | Verified: S

**B4-8. Nigeria.**
Leads (S): National AI Strategy launched Apr 2025 per Nairametrics (https://nairametrics.com/2025/04/16/nigeria-launches-national-ai-strategy-to-drive-ai-development-and-productivity/); a March 2026 report says National Assembly approval was still awaited. No national GPU access programme found; NSIA-backed KASI "AI factory" (BusinessDay https://businessday.ng/technology/article/nsia-backs-kasi-to-position-nigeria-in-global-ai-infrastructure-race/); private builds (MTN GPU phase, Airtel 38 MW Eko Atlantic). No GPU or server duty waiver found.
Class: industry (news) | Verified: S

### B5. Bangla language-technology public goods

**B5-1. Bangla AI Boost: Govt Nears Completion of Language Tech Project** - Digi Bangla Tech.
URL: https://digibanglatech.news/160356
Date/coverage: 10 Dec 2025.
Provides: the Bangla language enrichment through ICT R&D project (the EBLICT project, run by the Bangladesh Computer Council since 2016) building 16 technology components; tools reported: OCR, streaming and non-streaming speech recognition, spell checker, Bangla-English translation, text-to-speech, transcription (speech-to-text piloted in the D-Nothi e-filing system); kagoj.ai platform with 1,000 free credits a month, module input limits of about 100-200 words and voice-to-text accuracy described as not yet satisfactory; feasibility study under way for a multimodal Bangla LLM in a next phase; budget raised from Tk 159 crore to Tk 855.48 crore after two extensions; APIs due to open on 16 Dec 2025; a large spoken and written Bangla corpus is being built, with no size stated.
Access: free | Class: industry (trade news on a government project) | Verified: F
Relevance: the main publicly funded Bangla NLP stack; shows what "free/public" Bangla services exist and their limits for the local-model and API comparison.

**B5-2. EBLICT procurement notices** - BPPA/CPTU (official procurement portals).
Examples: https://www.bppa.gov.bd/advertisement-services/details-7884.html ; https://cptu.gov.bd/advertisement-services/details-6226.html
Provides (S): official project title "Enhancement of Bangla Language in ICT through Research & Development Project", Bangladesh Computer Council, Posts, Telecommunications and IT ministry; notices describe an API manager integrating 20-35 services and a public web application aggregating about 20 text, speech and image services; staffing notices run roughly 2019-2026. Project sites listed: eblict.gov.bd and bcc.gov.bd (not opened).
Access: free | Class: official | Verified: S

**B5-3. Kagoj.ai and the Julai font launch** - The Daily Star, Dec 2025 (about 15 Dec 2025 per search summary): https://online-d11.thedailystar.net/business/news/ai-based-bangla-platform-kagojai-launched-4059926 (X, HTTP 403). "Anirban" Bangla AI system report: https://digibanglatech.news/160848 (S, unverified).
Class: industry | Verified: X / S

**B5-4. UNESCO-UNDP national AI readiness assessment (first).** BSS report: https://www.bssnews.net/news/334126 (S, not opened). The Policy Magazine piece (B1-3) cites it for GPU scarcity and Bangla-language infrastructure gaps.
Class: official (assessment) / industry (report) | Verified: S

**B5-5. Private Bangla LLM efforts, for contrast (not public goods).** Intelsense AI's Sense.ai (Dhaka Tribune, S, https://www.dhakatribune.com/amp/business/339934/intelsense-ai-introduces-sense.ai-country%E2%80%99s-first) and Hishab (named in the Policy Magazine piece as the only local firm building Bengali LLMs, F). Funding and openness not established.
Class: industry | Verified: S / F

No openly released, government-funded Bangla corpus or Bangla LLM weights were found. Academic open-source Bangla models and datasets (for example from universities) were not searched in this pass.

---

## Gaps: what I could not find or verify

1. **Cloud GPU rental history, 5 years.** No peer-reviewed or arXiv series. Public indices are short: AIMultiple since Jul 2024; GetDeploying keeps about 53 weeks; SemiAnalysis H100 index public only from Apr 2026 (and series start not stated); Silicon Data and Ornn are terminal or paid products with unclear terms. No public L4 history beyond AIMultiple's partial coverage. A longer record would need archived provider price pages (not attempted here).
2. **Stable download for the LLM price series.** Epoch's page says code and data are on GitHub, but I did not open the repository; Artificial Analysis data terms for historical use are unclear; the Stanford AI Index primary page (source of the often-quoted fall from $20 to $0.07 per million tokens, Nov 2022 to Oct 2024, which I saw only in secondary articles) was not retrieved.
3. **Electricity tariff history 2010-2023.** No official BERC/BPDB order list was reachable (berc.gov.bd did not resolve from my tool). Only fragments: Mar 2020, Nov 2022 or Jan 2023, Feb 2024, Jun 2026 revisions and a few early data points. 2010-2019 revisions in particular are missing.
4. **Diesel history.** Official BPC/Energy Division series not reachable (certificate error). Path from Aug 2022 (Tk 109) to the pre-April-2026 level, and any 2023-2025 formula-pricing changes, are not mapped. 2010-2012 not found.
5. **Customs duty on computer hardware, year by year.** No tariff-line series for servers, GPUs or AI accelerators was found. SRO 214/2025 was unreadable. The FY2026-27 proposals (A4-4c) are not confirmed as enacted in Finance Act 2026. Accounts of FY2024-25 laptop duty conflict.
6. **Official FX and inflation projections.** IMF Article IV staff-report tables, the Bangladesh-specific October 2026 WEO figures, and the World Bank October 2026 FX and inflation projections were not retrieved. No official future exchange-rate path was found. The conflict on when the crawling peg started (May 2024 vs May 2025) is unresolved.
7. **Subsidy-removal plan.** No formal BERC or government timetable found; only a BERC subsidy-gap estimate (A4-2d) and a statement that subsidies cannot yet be cut.
8. **Tax on payments abroad.** Classification of GPU-hour rental and per-token API fees for non-resident withholding (royalty, technical fee, equipment rental, other) is not answered by any source I read. The Finance Act 2026 was not read, so the reported widening of reverse-charge VAT and the "digital presence" proposal are unconfirmed. Bank-side foreign-payment rules beyond the held card schedules were not found.
9. **Data protection status.** Whether the 2025 Ordinance was replaced by Act 63 of 2026 rests on one vendor article and conflicts with an industry paper; the exact cloud localisation text (Amendment Ordinance 23 of 2026) is secondhand. The text of Bangladesh Bank's cloud circular on data location and offshore approval, and ICT Security Guideline v4 contents, were not read. The Bank Companies Act s.12 point and the Dec 2026 cybersecurity-framework deadline are single, unverified mentions.
10. **Policy documents themselves.** The official ICT Division texts of the 2020 AI strategy and the 2024 and 2026-2030 draft AI policies were not read (secondary summaries only); the cloud policy text was not found; finalisation status of the AI policy after the Feb 2026 election is unknown.
11. **Comparators.** No confirmed duty exemption on GPU servers for India, Pakistan, Sri Lanka, Kenya or Nigeria. Vietnam and Indonesia sources are secondary and conflict on rates. IndiaAI's official rate card and GPU count were not opened. Pakistan items are a presented bill, not an enacted act.
12. **Bangla public goods.** No dataset sizes, licences or model weights for EBLICT outputs; no open government Bangla LLM; academic open resources not searched.
13. **Tool limits.** HTTP 403: Daily Star (several), Business Standard, PwC budget PDF, GetDeploying index, Xenospectrum. DNS or certificate failure: berc.gov.bd, bpc.gov.bd. PDFs my tool could not read: Bangladesh Bank May 2026 indicators, CCIA, NBR SRO 214/2025, IEEFA, the 2020 AI strategy copy, Demirer paper (size limit). The team should open these directly.

# G1: Text tasks, English and Bangla (data collected 10 Nov 2026)

Tags: [fetched] = I opened the page and saw the number. No number below comes from a snippet alone. NOT FOUND = searched, not located.
Rows marked **>=90** reach 90% or more on the stated metric.
Caution: "Type" = FT-small (fine-tuned small model), OPEN (open-weight general LLM), API.

## 0. Verification of the prior draft's claims

| # | Claim | Verdict | What the source actually shows | Source | Tag |
|---|---|---|---|---|---|
| 1 | ModernBERT-base fine-tuned 94.0% Banking77 | CONFIRM | accuracy 0.9399 on 3,080-query test set; about 149M params; card dated 2026 (citation year only). Third-party model card, not a paper. | https://huggingface.co/sukhrobnurali/modernbert-base-banking77 | fetched |
| 2 | Fine-tuned Qwen3.5-0.8B 88.8% vs GPT-5.4 82.5%, Claude Opus 4.6 81.3% | CONFIRM, with caveats | Post of 21 Apr 2026 gives exactly 88.8 / 82.5 / 81.3 (GPT-5.4-mini 78.0). The post's own wording calls 88.8 "zero-shot accuracy" of the fine-tuned model, so the draft's "fine-tuned vs zero-shot" reading is right; the LLMs got no fine-tuning. Vendor blog (Oumi), not independent. Cost claim: about $0.01 per 1k queries vs $1.08 GPT-5.4 and $2.13 Opus 4.6; 80 ms median latency. | https://oumi.ai/blog/building-customer-support-with-a | fetched |
| 3a | BERT 93.6% (arXiv 2311.06102) | CONFIRM (as a cited baseline) | 93.6% full-data is from Casanueva et al., cited in 2311.06102, not measured by it. 10-shot 85.1%. | https://arxiv.org/pdf/2311.06102.pdf | fetched |
| 3b | Few-shot GPT-4 about 94% | CONTRADICT | GPT-4 micro-F1: 1-shot 80.4, 3-shot 83.1, RAG 5 examples 84.5, RAG 10 examples 81.2, RAG 20 examples 87.7 (best). Nothing near 94. | https://arxiv.org/pdf/2311.06102.pdf | fetched |
| 4 | BanglaBERT 70.3% vs GPT-4 5-shot 61.0% on MUBASE (LREC-COLING 2024) | CONFIRM | Plain BanglaBERT 69.08 acc / 67.98 weighted F1. 70.33 / 69.39 is BanglaBERT* trained on MUBASE + SentNoB + Alam et al. GPT-4 5-shot 60.95 acc / 61.17 F1. 3-class (pos/neutral/neg). | https://aclanthology.org/2024.lrec-main.1549.pdf and https://arxiv.org/html/2308.10783v2 | fetched |
| 5 | Motamot: BanglaBERT 88.1%, Gemini 1.5 Pro few-shot 96.33% | CONFIRM, with caveats | BanglaBERT 0.8810. Gemini 1.5 Pro 0.9633 is the 15-shot setting (0-shot 0.8608, 5-shot 0.8981, 10-shot 0.9200). GPT-3.5 Turbo 15-shot 0.9400. Binary task (pos/neg), 7,058 instances total; PLMs fine-tuned on full train split, LLMs evaluated on a small subset (the paper is inconsistent about 200 vs 300 items). GPT-4 was NOT evaluated. | https://arxiv.org/html/2407.19528v1 | fetched |
| 6 | Daraz e-commerce Bangla-BERT 94.5% binary | COULD NOT CHECK | I did not search or find this source. | none | NOT FOUND |
| 7 | Global-MMLU-Lite Bengali: Claude Opus 4.8 95.8, Opus 5 95.0, Gemini 3.5 Flash 94.8, GPT-5.6 Sol 93.5, Gemma 4 31B 90.5 | CONFIRM | Page shows 95.75, 95, 94.75, 93.5, 90.5. Aggregator page (not the official Cohere/MBZUAI leaderboard); dated 2026-08-28 for verified rows, page says updated 5 Nov 2026; some "Imported" rows differ and were ignored. | https://benchmarklist.com/benchmarks/global_mmlu_lite/ | fetched |
| 8 | TigerLLM-9B 0.72 MMLU-bn vs GPT-3.5 0.55 | CONFIRM, with caveats | Table 2 gives 0.72 and 0.55. Same table: GPT-4o-mini 0.67, Gemini-Flash 1.5 0.66, TigerLLM-1B 0.61, Gemma 2 27B 0.35. The caption says "% in Pass@1" but values are decimals, so units are unclear. The comparison API models are old (GPT-3.5, GPT-4o-mini, Gemini 1.5 Flash); TigerLLM is not compared with 2026 models. Self-reported by TigerLLM authors. | https://arxiv.org/html/2503.10995v3 | fetched |
| 9 | BanglaNMT En->Bn BLEU: NLLB-3.3B 19.73, NLLB-600M 17.56, BanglaT5 17.40, LLaMA-3-70B 18.92, Google Translate 28.15 | CONFIRM | All five match Table 2 of arXiv 2407.00416 (NLLB-600M is the distilled variant). The authors flag the Google Translate gap (API used 21 Jun 2024) as possible data contamination. | https://arxiv.org/pdf/2407.00416 | fetched |
| 10 | XL-Sum Bengali ROUGE-2 BanglaT5 13.7 | CONFIRM | BanglaT5-FT 13.7; Mistral-7B-v0.3 6.40; Qwen-2-72B 7.54; LLaMA-3 cells empty. | https://arxiv.org/pdf/2407.00416 | fetched |

## (i) Intent classification (Banking77, CLINC150)

| Model | Type | Size | Dataset | Metric | Score | Model date | Source | Tag |
|---|---|---|---|---|---|---|---|---|
| ModernBERT-base fine-tuned (sukhrobnurali) | FT-small | about 149M | Banking77 | acc | 94.0 **>=90** | 2026 | https://huggingface.co/sukhrobnurali/modernbert-base-banking77 | fetched |
| BERT + USE fine-tuned (Casanueva et al.) | FT-small | about 110M (size not stated in source) | Banking77 full data | acc | 93.6 **>=90** | 2020 baseline | https://arxiv.org/pdf/2311.06102.pdf | fetched |
| BERT (same) | FT-small | n/a | Banking77 10-shot | acc | 85.1 | 2020 baseline | same | fetched |
| Qwen3.5-0.8B fully fine-tuned (Oumi) | FT-small | 0.8B | Banking77 | acc | 88.8 | Apr 2026 | https://oumi.ai/blog/building-customer-support-with-a | fetched |
| GPT-5.4 zero-shot | API | n/a | Banking77 | acc | 82.5 | Apr 2026 post | same | fetched |
| Claude Opus 4.6 zero-shot | API | n/a | Banking77 | acc | 81.3 | Apr 2026 post | same | fetched |
| GPT-5.4-mini zero-shot | API | n/a | Banking77 | acc | 78.0 | Apr 2026 post | same | fetched |
| GPT-4 RAG-20 examples | API | n/a | Banking77 | micro-F1 | 87.7 | 2023 | https://arxiv.org/pdf/2311.06102.pdf | fetched |
| GPT-4 3-shot / 1-shot | API | n/a | Banking77 | micro-F1 | 83.1 / 80.4 | 2023 | same | fetched |
| Best of 41 open-weight LLMs, zero-shot | OPEN | 7-9B class | Banking77 (500-item subset) | acc | best 70.8, mean 38.8, 0 of 41 above 80% | paper ID 2607.27421 (Jul 2026 by ID) | https://www.alphaxiv.org/abs/2607.27421.md | fetched |
| Same study, best on CLINC150 zero-shot | OPEN | 7-9B class | CLINC150 | acc | best 83.6, mean 46.8, 3 of 41 above 80% | same | same | fetched |
| Mistral-7B-Instruct-v0.3 / Llama-3.1-8B-Instruct | OPEN | 7B / 8B | CLINC150+Banking77+SNIPS avg (IC 3ds) | acc | 82.3 / 82.2 | same | same | fetched |
| CLINC150 fine-tuned encoders (ModernBERT, DeBERTa, SetFit) | FT-small | n/a | CLINC150 | acc | NOT FOUND (search returned only leaderboards I did not open) | | | NOT FOUND |

Notes: SetFit vs LLM (HINT3/AID3, not Banking77): SetFit-MPNet avg F1 0.600 (0.658 with negative augmentation) vs Claude 3 Haiku 0.736, 56x faster than Haiku (https://arxiv.org/html/2410.01627v1, fetched). The paper does NOT report Banking77/CLINC150.
Takeaway: fine-tuned small encoders (about 0.15B) beat zero/few-shot frontier LLMs on Banking77 by 6-12 points, and are the only options at or above 90%.

## (ii) Sentiment

| Model | Type | Size | Dataset | Metric | Score | Model date | Source | Tag |
|---|---|---|---|---|---|---|---|---|
| BanglaBERT | FT-small | about 110M (size not stated in source) | MUBASE (3-class) | acc / wF1 | 69.08 / 67.98 | 2024 paper | https://arxiv.org/html/2308.10783v2 | fetched |
| BanglaBERT* (+SentNoB etc.) | FT-small | same | MUBASE | acc / wF1 | 70.33 / 69.39 | 2024 | same | fetched |
| GPT-4 5-shot | API | n/a | MUBASE | acc / wF1 | 60.95 / 61.17 | 2024 (GPT-4) | same | fetched |
| GPT-4 0-shot | API | n/a | MUBASE | acc / wF1 | 60.21 / 59.99 | 2024 | same | fetched |
| BLOOMZ 7.1B 0-shot | OPEN | 7.1B | MUBASE | acc / wF1 | 62.83 / 56.24 | 2024 | same | fetched |
| BanglaBERT | FT-small | about 110M | Motamot political (binary) | acc | 88.10 | 2024 | https://arxiv.org/html/2407.19528v1 | fetched |
| XLM-RoBERTa | FT-small | about 280M for base (size not stated in source) | Motamot | acc | 87.53 | 2024 | same | fetched |
| Gemini 1.5 Pro 15-shot | API | n/a | Motamot (small subset) | acc | 96.33 **>=90** | 2024 | same | fetched |
| Gemini 1.5 Pro 10-shot / 5-shot / 0-shot | API | n/a | Motamot | acc | 92.00 **>=90** / 89.81 / 86.08 | 2024 | same | fetched |
| GPT-3.5 Turbo 15-shot / 10-shot / 5-shot / 0-shot | API | n/a | Motamot | acc | 94.00 **>=90** / 91.33 **>=90** / 89.00 / 85.00 | 2024 | same | fetched |
| Bengali news classification LoRA-FT (not sentiment): Qwen2.5-7B / Llama-3.2-3B / Llama-3.1-8B | OPEN | 7.6B / 3B / 8B | Prothom Alo 9-class | acc | 72 / 56 / 53 | 2026 (arXiv 2601.12132) | https://arxiv.org/pdf/2601.12132 | fetched |
| English SST-2, IMDb (any model) | | | | | NOT FOUND (not searched within budget) | | | NOT FOUND |
| SentNoB direct scores, BLP-2023 Task 2, Bangla e-commerce/Daraz | | | | | NOT FOUND | | | NOT FOUND |
| 2026 LLM (GPT-5.x, Gemini 3.x, Gemma 4) on Bangla sentiment | | | | | NOT FOUND. Possible lead: "Can LLMs Follow the Pulse of a Crisis? ... July Uprising", https://arxiv.org/pdf/2609.16997 (seen in search only, not opened) | | | NOT FOUND |

Note: Motamot's 90%+ LLM results are from a few-hundred-item subset and a binary task; the 3-class MUBASE task tops out near 70%, so "90%+" depends heavily on task definition.

## (iii) Bangla knowledge

Global-MMLU-Lite, Bengali column (aggregator, verified rows 2026-08-28, page updated 5 Nov 2026). Source for all rows: https://benchmarklist.com/benchmarks/global_mmlu_lite/ [fetched]

| Model | Type | Size | Bengali acc | Overall acc | >=90 |
|---|---|---|---|---|---|
| Claude Opus 4.8 | API | n/a | 95.75 | 94.85 | yes |
| Claude Opus 5 | API | n/a | 95.0 | 95.7 | yes |
| Gemini 3.5 Flash | API | n/a | 94.75 | 95.39 | yes |
| Gemini 3 Pro Preview | API | n/a | 94.25 | 94.53 | yes |
| Claude Opus 4.1 | API | n/a | 94.25 | 94.3 | yes |
| Grok 4.5 | API | n/a | 94.0 | 93.28 | yes |
| GPT-5.6 Sol | API | n/a | 93.5 | 94.14 | yes |
| Gemini 3.6 Flash | API | n/a | 93.0 | 94.25 | yes |
| Gemini 2.5 Pro | API | n/a | 92.75 | 93.23 | yes |
| GPT-5.6 Terra | API | n/a | 91.5 | 92.7 | yes |
| Gemini 2.5 Flash | API | n/a | 91.0 | 91.45 | yes |
| Claude Sonnet 4 | API | n/a | 90.75 | 90.58 | yes |
| **Gemma 4 31B** | OPEN | 30.7B (model card) | 90.5 | 90.68 | yes (only open model at or above 90) |
| GPT-5 | API | n/a | 90.0 | 88.95 | yes |
| Grok 4 | API | n/a | 89.25 | 88.81 | no |
| Qwen3 235B A22B Instruct 2507 | OPEN | 235B total, 22B active | 88.75 | 87.98 | no |
| Aya Expanse 32B | OPEN | 32B | 87.91 | 87.34 | no |
| Gemini 3.5 Flash-Lite | API | n/a | 86.5 | 89.47 | no |
| Gemma 4 26B A4B | OPEN | 25.2B total, 3.8B active | 83.08 | 85.71 | no |
| Command A | OPEN (weights available) | n/a | 84.65 | 86.29 | no |
| DeepSeek V3.1 | OPEN | n/a | 81.57 | 80.44 | no |
| Gemma 3 27B | OPEN | 27B | 75.0 | 76.3 | no |
| Gemma 3 4B | OPEN | 4B | 68.0 | 65.11 | no |

Other Bangla knowledge benchmarks:

| Model | Type | Size | Dataset | Metric | Score | Date | Source | Tag |
|---|---|---|---|---|---|---|---|---|
| Gemma 4 31B / 26B-A4B / 12B / E4B / E2B | OPEN | 30.7B / 3.8B active / 11.95B / 4.5B eff. / 2.3B eff. | MMMLU (multilingual avg, not Bengali-specific) | acc | 88.4 / 86.3 / 83.4 / 76.6 / 67.4 | card updated 2026-07-30 | https://ai.google.dev/gemma/docs/core/model_card_4 | fetched |
| TigerLLM-9B | FT-small/OPEN | 9B | MMLU-bn | pass@1 (units unclear) | 0.72 | Mar 2025 | https://arxiv.org/html/2503.10995v3 | fetched |
| GPT-4o-mini / Gemini-Flash 1.5 / GPT-3.5 | API | n/a | MMLU-bn | same | 0.67 / 0.66 / 0.55 | 2025 | same | fetched |
| TigerLLM-1B | FT-small | 1B | MMLU-bn | same | 0.61 | 2025 | same | fetched |
| Gemma 2 27B / LLaMA3.2 11B / Titu-LLM / Bangla-LLaMA / Bong-LLaMA | OPEN | | MMLU-bn | same | 0.35 / 0.22 / 0.06 / 0.02 / 0.05 | 2025 | same | fetched |
| Gemini 2.0 Flash / 2.0 Flash-Lite / GPT-4o / Claude 3.5 Sonnet | API | n/a | BnMMLU | overall acc | 75.80 / 71.99 / 69.38 / 66.71 | 2025 | https://arxiv.org/html/2505.18951v2 | fetched |
| Llama 3.3 70B / Gemma 2 27B / Gemma 2 9B / Llama 3.1 8B | OPEN | 70B / 27B / 9B / 8B | BnMMLU | overall acc | 59.30 / 53.45 / 48.35 / 39.96 | 2025 | same | fetched |
| TituLLM-1b/3b-v2.0 | OPEN | 1B / 3B | Bangla MMLU (normalized, 0/5-shot) | acc | 0.25 / 0.25 (near chance) | Feb 2025 | https://arxiv.org/html/2502.11187v1 | fetched |
| Llama-3.2-3B / Qwen2.5-1.5B (same table) | OPEN | 3B / 1.5B | Bangla MMLU 0-shot | acc | 0.33 / 0.33 | 2025 | same | fetched |
| Per-model Global-MMLU (full) Bengali, IndicMMLU-Pro, BenLLM-Eval, SIB-200 Bengali | | | | | NOT FOUND | | | NOT FOUND |
| BanglaLlama | | | | | NOT FOUND as a standalone score (only appears as "Bangla-LLaMA 0.02" in TigerLLM table) | | | |

Note: TigerLLM and TituLLM scores are weak or self-reported; general models (Gemma 4 31B) beat them by a wide margin on the Global-MMLU-Lite measure, but the benchmarks differ so rows are not directly comparable.

## (iv) Reading comprehension: Belebele

| Model | Type | Size | Dataset | Metric | Score | Source | Tag |
|---|---|---|---|---|---|---|---|
| InfoXLM-large translate-train-all | FT-small | 550M | Belebele ben_Beng | acc | 69.6 | https://benchlm.ai/benchmarks/belebele | fetched |
| XLM-V-large translate-train-all | FT-small | 1.2B | Belebele ben_Beng | acc | 65.6 | same | fetched |
| XLM-R-large translate-train-all | FT-small | 550M | Belebele ben_Beng | acc | 63.7 | same | fetched |
| GPT-3.5-turbo zero-shot | API | n/a | Belebele avg all languages | acc | 51.1 | same | fetched |
| Any 2025-2026 LLM (API or open) on Belebele Bengali or English | | | | | NOT FOUND (page view truncated; only 2023 paper numbers seen) | | NOT FOUND |

## (v) NER / information extraction

| Model | Type | Size | Dataset | Metric | Score | Source | Tag |
|---|---|---|---|---|---|---|---|
| XLM-RoBERTa-base fine-tuned | FT-small | base | BanglaHealthNER (Bangla medical, 7 types) | F1 | 0.5959 | https://arxiv.org/pdf/2609.29101 | fetched |
| mBERT / BanglaBERT fine-tuned | FT-small | base | same | F1 | 0.5738 / 0.4937 | same | fetched |
| GPT-4o-mini 0-shot / 5-shot | API | n/a | same (200-sample subset) | F1 | 0.1585 / 0.1293 | same | fetched |
| GLiNER2 | FT-small | 205M | CrossNER avg (English zero-shot) | F1 | 0.590 | https://arxiv.org/pdf/2507.18546 | fetched |
| GLiNER-M (original) | FT-small | 195M | CrossNER avg | F1 | 0.615 | same | fetched |
| GPT-4o | API | n/a | CrossNER avg | F1 | 0.599 | same | fetched |
| CoNLL-2003 F1 (any model) | | | | | NOT FOUND (GLiNER2 paper does not report it) | | NOT FOUND |
| General Bangla NER (e.g., MultiCoNER, Bangla NER corpora) with LLMs | | | | | NOT FOUND | | NOT FOUND |

Takeaway: on Bangla NER, small fine-tuned encoders beat GPT-4o-mini by a large margin, but absolute scores are low (about 0.6 F1); nothing reaches 90.

## (vi) Translation En <-> Bn

| Model | Type | Size | Dataset | Metric | Score (En->Bn) | Date | Source | Tag |
|---|---|---|---|---|---|---|---|---|
| Google Translate API | API | n/a | BanglaNMT | BLEU | 28.15 (possible contamination) | 21 Jun 2024 | https://arxiv.org/pdf/2407.00416 | fetched |
| NLLB-3.3B | FT-small/OPEN | 3.3B | BanglaNMT | BLEU | 19.73 | 2024 paper | same | fetched |
| LLaMA-3-70B | OPEN | 70B | BanglaNMT | BLEU | 18.92 | 2024 | same | fetched |
| NLLB-600M (distilled) | FT-small | 0.6B | BanglaNMT | BLEU | 17.56 | 2024 | same | fetched |
| BanglaT5 | FT-small | 248M | BanglaNMT | BLEU | 17.40 | 2024 | same | fetched |
| TranslateGemma 27B / 12B / 4B | OPEN | 27B / 12B / 4B | WMT24++ en->bn_IN | MetricX (lower is better) | 1.88 / 2.12 / 2.92 (base Gemma 3: 2.56 / 2.87 / 3.86) | Jan 2026 (arXiv 2601.09012) | https://arxiv.org/pdf/2601.09012v2 | fetched |
| FLORES-200 / FLORES+ chrF++, BLEU, COMET for NLLB 600M/1.3B/3.3B, MADLAD-400, IndicTrans2 (Bengali) | | | | | NOT FOUND (IndicTrans2 paper table in my view only covered IN22-Gen and was truncated before Bengali; codesota page empty) | | | NOT FOUND |
| Bn->En direction for any model | | | | | NOT FOUND | | | NOT FOUND |
| LLM APIs 2026 (GPT-5.x, Gemini 3.x) on En<->Bn | | | | | NOT FOUND | | | NOT FOUND |

## (vii) Summarisation: XL-Sum Bengali

| Model | Type | Size | Dataset | Metric | Score | Source | Tag |
|---|---|---|---|---|---|---|---|
| BanglaT5 fine-tuned | FT-small | 248M | XL-Sum Bengali | ROUGE-2 | 13.7 | https://arxiv.org/pdf/2407.00416 | fetched |
| Qwen-2-72B | OPEN | 72B | XL-Sum Bengali | ROUGE-2 | 7.54 | same | fetched |
| Mistral-7B-v0.3 | OPEN | 7B | XL-Sum Bengali | ROUGE-2 | 6.40 | same | fetched |
| mT5 + mBART pipeline (BLP-2025) | FT-small | n/a | BANSData | ROUGE-1 / BERTScore | 0.54 / 0.88 | https://aclanthology.org/2025.banglalp-1.13 | fetched |
| Human-evaluated or LLM-judged Bangla summarisation comparison | | | | | NOT FOUND. BanglaSummEval (https://arxiv.org/pdf/2602.16843) is a metric paper, no summariser comparison | | NOT FOUND |

## (viii) RAG / grounded QA / hallucination

Vectara HHEM leaderboard via aggregator (rows sampled 2026-05-06; result run dates in column). Source: https://benchmarklist.com/benchmarks/vectara_hhem/ [fetched]. Lower hallucination rate is better. All rows here are English summarisation-grounding.

| Model | Type | Size | Hallucination rate | Factual consistency | Run date | Note |
|---|---|---|---|---|---|---|
| GPT-5.4 Nano | API | n/a | 3.1% | 96.9 | 2026-03-20 | rank 2 |
| Gemini 2.5 Flash Lite | API | n/a | 3.3% | 96.7 | 2025-12-10 | rank 3 |
| Llama-3.3-70B-Instruct-Turbo | OPEN | 70B | 4.1% | 95.9 | 2025-12-10 | |
| Gemma 3 12B IT | OPEN | 12B | 4.4% | 95.6 | 2025-12-10 | |
| Qwen3 8B | OPEN | 8B | 4.8% | 95.2 | 2025-12-10 | |
| Gemma 4 26B-A4B IT | OPEN | 25.2B / 3.8B active | 5.2% | 94.8 | 2026-04-20 | |
| GPT-5.4 Mini | API | n/a | 5.5% | 94.5 | 2026-03-20 | |
| Qwen3 4B | OPEN | 4B | 5.7% | 94.3 | 2025-12-10 | |
| GPT-5.4 | API | n/a | 7.0% | 93.0 | 2026-03-05 | |
| Gemma 4 31B IT | OPEN | 30.7B | 7.4% | 92.6 | 2026-04-20 | |
| Claude Sonnet 4.6 | API | n/a | 10.6% | 89.4 | 2026-02-17 | |
| Gemini 3.1 Pro Preview | API | n/a | 10.4% | 89.6 | 2026-02-23 | |
| Claude Opus 4.7 | API | n/a | 12.0% | 88.0 | 2026-04-20 | |
| Qwen3.5-27B | OPEN | 27B | 12.1% | 87.9 | 2026-02-25 | |

Many models at or above 90% factual consistency (hallucination rate 10% or below) in this English test; newer and larger "thinking" models tend to be worse than small ones.

| Item | Result | Source | Tag |
|---|---|---|---|
| FACTS Benchmark Suite overall: Gemini 3 Pro 68.8, Gemini 2.5 Pro 62.1, GPT-5 61.8 (Dec 2025). Sub-scores Gemini 3 Pro: Search 83.8, Parametric 76.4, Multimodal 46.1 | the Suite, NOT the Grounding sub-board | https://the-decoder.com/facts-benchmark-shows-that-even-top-ai-models-struggle-with-the-truth/ | fetched |
| FACTS Grounding per-model scores | NOT FOUND. benchlm.ai lists only boards (v2 updated 9 Nov 2026) without per-model scores; official Kaggle board not opened | https://benchlm.ai/benchmarks/kaggle | fetched (no model scores) |
| RAGTruth, CRAG | NOT FOUND (not searched) | | NOT FOUND |
| BanglaRQA (generative QA), BERTScore-F1: Qwen3-14B 4-bit 0.67, Qwen3-8B 4-bit 0.67, mT5-base 0.61, BanglaT5 0.59 | https://arxiv.org/pdf/2602.16843 (BanglaSummEval paper) | fetched |
| BanglaCQA counterfactual QA, semantic similarity with chain-of-thought: Qwen-2.5-32B 0.74-0.78 (best), DeepSeek-R1-Distill-32B 0.68-0.70, Mistral-3-Small-24B 0.63-0.64, Llama-3.3-70B 0.55-0.59; BanglaT5 base fine-tuned 0.23-0.27 | https://arxiv.org/pdf/2602.01451v1 | fetched |
| NCTB-QA (textbook extractive): BERT-base F1 0.620 / EM 0.509; ELECTRA 0.550; RoBERTa 0.469 | https://arxiv.org/pdf/2603.05462.pdf | fetched |
| SQuAD-bn, TyDiQA Bengali F1/EM, LLM scores on them | NOT FOUND | | NOT FOUND |

## Summary of options reaching 90% or more
- Banking77 accuracy: ModernBERT-base FT (94.0, 0.15B) and BERT FT (93.6). Nothing from LLMs zero-shot (best seen 82.5 for GPT-5.4 on the Oumi post).
- Bangla sentiment (binary Motamot only): Gemini 1.5 Pro 10/15-shot, GPT-3.5 Turbo 10/15-shot. No fine-tuned small model reached 90 in what I saw (BanglaBERT 88.1). On 3-class MUBASE nothing exceeds 71.
- Global-MMLU-Lite Bengali: 13 API models plus one open model (Gemma 4 31B, 90.5).
- HHEM factual consistency: many models, both API and open.
- Not reaching 90: all Bangla NER, translation (BLEU), summarisation, BanglaRQA results seen.

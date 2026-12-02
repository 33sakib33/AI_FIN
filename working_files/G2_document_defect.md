# G2: Document understanding, OCR, visual defect inspection (collected 2026-11-10)

Tags: [fetched] = number seen on opened page; [snippet] = search snippet only. All fetched pages were read through WebFetch (summarised extraction), so quote-level verification is by that tool's reading. "NOT FOUND" = not located within budget (~48 tool calls).
**>=90% marker**: rows flagged `>=90 (metric)` reach 90% or more on the stated metric only.

## (i) Receipt / invoice key-information extraction

| Model | Type | Size | Dataset | Metric | Score | Model date | Price | Source | Tag |
|---|---|---|---|---|---|---|---|---|---|
| LayoutLMv3-BASE (fine-tuned) | specialist | 133M | CORD | entity F1 | 96.56 (>=90 F1) | 2022 | self-host | https://arxiv.org/pdf/2204.08387 | fetched |
| LayoutLMv3-LARGE (fine-tuned) | specialist | 368M | CORD | entity F1 | 97.46 (>=90 F1) | 2022 | self-host | https://arxiv.org/pdf/2204.08387 | fetched |
| LayoutLMv3-BASE / LARGE | specialist | 133M / 368M | FUNSD | entity F1 | 90.29 / 92.08 (>=90 F1) | 2022 | self-host | same | fetched |
| LayoutLMv3 on SROIE | - | - | SROIE | - | NOT in that paper | - | - | same | fetched |
| 3-shot LLM, no fine-tuning (LLM-TKIE 2025, via imagetotable) | open/API LLM | n/s | CORD / SROIE | field F1 | 80.9 / 83.9 | 2025 | - | https://imagetotable.ai/references/receipt-ocr-accuracy (cites PMC12354842) | fetched (secondary) |
| Qwen3-VL-235B (Doubleword vendor benchmark) | open VLM | 235B | SROIE 626 receipts | overall field accuracy | 93.0 (>=90 field acc) | 2026 | - | same page (cites docs.doubleword.ai/batches/structured-extraction) | fetched (secondary; page grades it D, vendor) |
| GPT-5-mini (same) | API | n/s | SROIE | field accuracy | 87.7 | 2026 | - | same | fetched (secondary) |
| Five LLM engines (Qwen3-VL-235B, -30B, GPT-5-mini, GPT-5.2, GPT-5-nano) | mixed | - | SROIE | field accuracy range | 84.3-93.0 overall; total-amount 94.9-98.9 (>=90 on totals only) | 2026 | - | same | fetched (secondary) |
| ReceiptBench: Qwen3-VL-8B SFT+GRPO | specialist (fine-tuned VLM) | 8B | ReceiptBench (10,656 imgs, 2,000 test) | overall F1 | 0.7950 | 2026-05 | self-host | https://arxiv.org/html/2605.22413 | fetched |
| same: Qwen3-VL-4B SFT+GRPO | specialist | 4B | ReceiptBench | F1 | 0.7788 | 2026 | self-host | same | fetched |
| same: Qwen3-VL-8B SFT only | specialist | 8B | ReceiptBench | F1 | 0.7736 | 2026 | self-host | same | fetched |
| same: Gemini-3-Pro | API | n/s | ReceiptBench | F1 | 0.7373 | 2026 | see Gemini prices below | same | fetched |
| same: Qwen3-VL-Plus | API | n/s | ReceiptBench | F1 | 0.7210 | 2026 | - | same | fetched |
| same: GPT-5 | API | n/s | ReceiptBench | F1 | 0.7076 | 2026 | - | same | fetched |
| same: Qwen3-VL-32B base / 8B base | open VLM | 32B / 8B | ReceiptBench | F1 | 0.6751 / 0.6545 | 2026 | - | same | fetched |
| same: PaddleOCR-VL | OCR VLM | 0.9B | ReceiptBench | F1 | 0.6344 | 2025 | - | same | fetched |
| same: olmOCR-7B / DeepSeek-OCR-small(3B) | OCR VLM | 7B / 3B | ReceiptBench | F1 | 0.6228 / 0.3959 | - | - | same | fetched |

Note: no option on ReceiptBench (harder reasoning benchmark) reaches 0.90; best is 0.795. On clean CORD/SROIE, fine-tuned LayoutLMv3 (96-97 F1) and large LLMs (93% SROIE field acc) pass 90 on those metrics. Metrics are not comparable across CORD F1, SROIE field accuracy and ReceiptBench F1. Donut CORD score: NOT FOUND. Speed: NOT FOUND.

## (ii) Form understanding

| Model | Type | Size | Dataset | Metric | Score | Date | Source | Tag |
|---|---|---|---|---|---|---|---|---|
| LayoutLMv3-LARGE | specialist | 368M | FUNSD | F1 | 92.08 (>=90 F1) | 2022 | https://arxiv.org/pdf/2204.08387 | fetched |
| LayoutLMv3-BASE | specialist | 133M | FUNSD | F1 | 90.29 (>=90 F1) | 2022 | same | fetched |
| GPT-4o zero-shot, text+vision prompt | API | n/s | FormNLU-P / -H | F1 | 59.88 / 49.15 | 2024 | https://arxiv.org/html/2410.01609 | fetched |
| GPT-4o zero-shot, text-only prompt | API | n/s | FormNLU-P / -H | F1 | 42.09 / 36.00 | 2024 | same | fetched |
| LXMERT, full training set | specialist | n/s | FormNLU-P / -H | F1 | 94.15 / 82.80 (>=90 on printed only) | 2024 | same (Table 1) | fetched |
| LXMERT, guidance-set tuning | specialist | n/s | FormNLU-P / -H | F1 | 81.21 / 64.66 | 2024 | same | fetched |
| DAViD-ZS (zero-shot) | specialist | n/s | FormNLU-P / -H | F1 | 87.42 / 81.74 | 2024 | same | fetched |
| DAViD-D_g (guidance-set tuned) | specialist | n/s | FormNLU-P / -H | F1 | 92.62 / 88.78 (>=90 on printed only) | 2024 | same | fetched |

XFUND: NOT FOUND. Modern VLM scores on FUNSD/FormNLU (2026): NOT FOUND.

## (iii) Document VQA (DocVQA / ChartQA / InfoVQA)

| Model | Type | Size | Dataset | Metric | Score | Date | Source | Tag |
|---|---|---|---|---|---|---|---|---|
| LayoutLMv3-LARGE | specialist | 368M | DocVQA | ANLS | 83.37 (<90) | 2022 | https://arxiv.org/pdf/2204.08387 | fetched |
| LayoutLMv3-BASE | specialist | 133M | DocVQA | ANLS | 78.76 | 2022 | same | fetched |
| "qwen3vl" (page links it only loosely to Qwen3-VL 235B) | open VLM | 235B (unconfirmed) | DocVQA | "Score" (metric unnamed; likely ANLS) | 0.9725 (>=90) | board updated 2026-05-27 | https://benchmarklist.com/benchmarks/docvqa/ and /models/qwen-3-vl/ | fetched (aggregator; weak) |
| NEXT-8B, ORCA, Seed-VL-1.5, qwen2-vl (leaderboard entries) | mixed | 8B for NEXT only | DocVQA | Score | 0.9728, 0.9729, 0.9691, 0.967 (>=90) | 2026-05-27 | same | fetched (aggregator) |
| Human baseline | - | - | DocVQA | Score | 0.9811 | - | same | fetched |
| Qwen3-VL family on ChartQA, InfoVQA, DocVQA by size | open VLM | 2B-235B | - | - | NOT FOUND (tables were images or truncated on HF card, liner.com, arXiv html 2511.21631) | - | - | - |
| Gemini / GPT / Claude / InternVL3.5 / Gemma on DocVQA, ChartQA, InfoVQA | - | - | - | - | NOT FOUND | - | - | - |
| Qwen3-VL-8B-Instruct license | - | 8B | - | - | Apache-2.0 | HF card updated 2025-12-31 | https://huggingface.co/Qwen/Qwen3-VL-8B-Instruct | fetched |

Qwen3-VL report says 30B-A3B and 32B beat Gemini-2.5-Flash and GPT-5-mini on most OCR benchmarks (qualitative; https://arxiv.org/html/2511.21631) [fetched].

## (iv) Document parsing / OCR to markdown

### OmniDocBench v1.5 overall (higher is better)

| Model | Type | Size | Score | Date | Source | Tag |
|---|---|---|---|---|---|---|
| PaddleOCR-VL-1.5 | specialist small | 0.9B (HF metadata says 1.0B) | 94.50 (>=90) | 2026-01-29 | https://arxiv.org/html/2601.21957 ; https://huggingface.co/PaddlePaddle/PaddleOCR-VL-1.5 (94.5) | fetched |
| PaddleOCR-VL | specialist small | 0.9B | 92.86 (>=90) | 2025 | https://arxiv.org/html/2601.21957 | fetched |
| Qwen3.8 Max | API | n/s | 92.1 (>=90) | 2026 | https://benchlm.ai/md/benchmarks/omnidocbench15.md (updated 2026-11-09) | fetched (aggregator) |
| MiniMax M3 | API/open? | n/s | 91.6 (>=90) | 2026 | same | fetched (aggregator) |
| Qwen3.7 Plus | API | n/s | 91.4 (>=90) | 2026 | same | fetched (aggregator) |
| Qwen3.8-27B | open VLM | 27B dense, Apache-2.0 | 91.1 (>=90) | Aug 2026 (citation month) | https://ai.gitcode.com/hf_mirrors/Qwen/Qwen3.8-27B (model card says 91.1) | fetched |
| Qwen3.5 397B | open? | 397B | 90.8 (>=90) | 2026 | benchlm | fetched (aggregator) |
| MinerU2.5 | specialist small | 1.2B | 90.67 (>=90) | 2025 | arXiv 2601.21957 table | fetched |
| Gemini-3 Pro | API | n/s | 90.33 (paper's own run) vs 88.5 (benchlm) | 2026 | arXiv 2601.21957 ; benchlm | fetched |
| Qwen3-VL-235B-A22B-Instruct | open VLM | 235B | 89.15 | 2025 | arXiv 2601.21957 | fetched |
| Qwen3.6-35B-A3B | open VLM | 35B (3B active) | 89.9 | 2026 | benchlm | fetched (aggregator) |
| MonkeyOCR-pro-3B | specialist | 3.7B | 88.85 | 2025 | arXiv 2601.21957 | fetched |
| dots.ocr | specialist | 3B | 88.41 | 2025 | arXiv 2601.21957 | fetched |
| Gemini-2.5 Pro | API | n/s | 88.03 | 2025 | arXiv 2601.21957 | fetched |
| Claude Opus 4.5 | API | n/s | 87.7 | 2025 | benchlm | fetched (aggregator) |
| DeepSeek-OCR (v1) | specialist | 3B | 87.01 | 2025 | arXiv 2601.21957 | fetched |
| Qwen2.5-VL-72B | open VLM | 72B | 87.02 | 2025 | arXiv 2601.21957 | fetched |
| Nanonets-OCR-s | specialist | 3B | 85.59 | 2025 | arXiv 2601.21957 | fetched |
| GPT-5.2 | API | n/s | 85.50 (paper) / 85.7 (benchlm) | 2025-26 | both | fetched |
| Dolphin-1.5 | specialist | 0.3B | 83.21 | 2025 | arXiv 2601.21957 | fetched |
| olmOCR-7B | specialist | 7B | 81.79 | 2025 | arXiv 2601.21957 | fetched |
| Mistral OCR (version n/s) | paid service | n/s | 78.83 | - | arXiv 2601.21957 | fetched |
| GPT-4o | API | n/s | 75.02 | - | arXiv 2601.21957 | fetched |
| Marker 1.8.2 | specialist/paid | n/s | 71.30 | - | arXiv 2601.21957 | fetched |

Not on OmniDocBench v1.5 in what I saw: DeepSeek-OCR-2, Chandra, olmOCR 2, GOT-OCR 2.0, Granite-Docling, LightOnOCR, Mistral OCR 3, Google/AWS/Azure services (all NOT FOUND). Pages-per-second: NOT FOUND (PaddleOCR-VL-1.5 card shows speed only in a chart image).

### olmOCR-bench (pass rate %, unit tests), https://www.codesota.com/ocr/benchmark/olmocr-bench (board updated 2026-05-21; aggregator; sizes inferred from names; dates not given) [fetched]

| Model | Size | Score |
|---|---|---|
| infinity-parser2-pro | n/s | 87.6 |
| chandra-2 | 5B | 85.9 |
| dots.mocr | 3B | 83.9 |
| LightOnOCR-2-1B | 1B | 83.2 |
| chandra (v0.1) | n/s | 83.1 |
| olmocr-2-7b-1025 | 7B | 82.4 |
| PaddleOCR-VL / PaddleOCR-VL-1.5 | 0.9B | 80.0 / 79.1 |
| Qwen3-VL-4B | 4B | 79.2 |
| Mistral OCR 3 | API | 78.0 |
| MinerU 2.5 | 1.2B | 77.5 |
| Marker 1.10.0 | n/s | 76.5 |
| DeepSeek-OCR-2 | n/s | 76.3 |

No model reaches 90% on olmOCR-bench (best 87.6). OCRBench v2: NOT FOUND.

### ReceiptBench parse-type reference: see (i) (PaddleOCR-VL 0.634 F1, olmOCR-7B 0.623).

### Paid document services, price per 1,000 pages (USD)

| Service | Tier | Price / 1,000 pages | Source | Tag |
|---|---|---|---|---|
| Mistral OCR 3 (released 2025-12-17) | standard / Batch API / annotated | $2 / $1 / $3 | https://mistral.ai/news/mistral-ocr-3 | fetched |
| Google Document AI | Enterprise Document OCR | free 0-1k, $1.50 (to 5M), $0.60 (5M+) | https://cloud.google.com/document-ai/pricing | fetched |
| Google Document AI | Layout Parser | $10 | same | fetched |
| Google Document AI | Form Parser / Custom extractor | $30 (to 1M), $20 (1M+) | same | fetched |
| Google Document AI | Expense / Invoice parser | $0.10 per count of up to 10 pages (about $10 per 1,000 at full counts) | same | fetched |
| AWS Textract | DetectDocumentText | $1.50 | https://aws.amazon.com/textract/pricing/ (from worked examples, Oregon) | fetched |
| AWS Textract | Tables / Queries / Forms / AnalyzeExpense / AnalyzeID | $15 / $15 / $50 / $10 / $25 | same | fetched |
| Azure Document Intelligence | official page | NOT FOUND (placeholders rendered "$-") ; third-party summary: Read $1.50, Layout $10, Prebuilt invoice $10, Custom $30 | https://www.activepieces.com/blog/azure-document-intelligence-pricing-per-model-in-2026.md | fetched (third-party, unverified) |
| LlamaParse | credits | $1.50 per 1k credits pay-as-you-go ($1.25 Pro, +$500/month); credits per page by mode NOT FOUND; 1 credit/page floor = $1.50 per 1,000 pages | https://www.llamaindex.ai/pricing | fetched |
| Reducto | r-1 mini Parse / r-1 Parse / Extract / Deep Extract | $1 / $10 / $20 / $40 (effective 2026-09-01) | https://docs.reducto.ai/reference/pricing-migration.md | fetched |
| Datalab (Marker) | Fast / Accurate | $4 / $10 | https://reducto.ai/compare/reducto-vs-datalab (competitor page, updated 2026-11-04) | fetched (competitor source) |

Gemini API (exact names, USD per 1M tokens, standard in/out; batch is half), https://ai.google.dev/gemini-api/docs/pricing [fetched]: gemini-3.1-pro-preview $2.00/$12.00 (<=200k); gemini-3.5-flash $1.50/$9.00; gemini-3-flash-preview $0.50/$3.00; gemini-3.1-flash-lite $0.25/$1.50. Cost per page not stated (depends on image tokens; NOT FOUND).

## (v) Bangla OCR

| Model | Type | Size | Dataset | Metric | Score | Date | Source | Tag |
|---|---|---|---|---|---|---|---|---|
| BornoDrishti (ViT-B/16 encoder, retrieval classifier) | specialist | ~86M | printed only-trained | top-1 acc | 94.7 (>=90, top-1) ; top-5 99.74 | 2026 | https://aclanthology.org/2026.eacl-industry.20.pdf | fetched |
| BornoDrishti | specialist | ~86M | handwritten only-trained | top-1 / top-5 | 68.9 / 95.22 (top-5 >=90) | 2026 | same | fetched |
| BornoDrishti | specialist | ~86M | combined, progressive learning | top-1 / top-5 | 83.77 / 96.89 (top-5 >=90) | 2026 | same | fetched |
| Tesseract (ben) in BornoDrishti paper | classic OCR | - | printed / handwritten / combined / overall | accuracy | 73.49 / 35.80 / 44.64 / 57.56 | 2026 | same | fetched |
| Rabby et al. 2024 "Bengali OCR" baseline | specialist | n/s (needs 2 T4 GPUs) | printed / handwritten / overall | accuracy | 90.06 (>=90) / 86.84 / 87.20 | 2024 | same | fetched |
| GraDeT-HTR (Word_BnG_Random) | specialist | 87M | BN-HTRd | CER / WER | 6.19 / 14.20 (4.58 / 12.59 after filtering detection failures) | 2025-09 | https://arxiv.org/html/2509.18081 | fetched |
| GraDeT-HTR | specialist | 87M | Bongabdo | CER / WER | 8.68 / 23.56 | 2025 | same | fetched |
| GraDeT-HTR cross-dataset | specialist | 87M | BanglaWriting->BN-HTRd ; BN-HTRd->BanglaWriting | CER | 18.04 ; 12.66 | 2025 | same | fetched |
| Gemini 2.5 Flash | API | n/s | BN-HTRd / Bongabdo | CER / WER | 19.39 / 32.49 ; 37.42 / 56.39 | 2025 | same | fetched |
| Imagetotext.info | web service | n/s | BN-HTRd / Bongabdo | CER / WER | 20.90 / 37.10 ; 14.36 / 31.14 | 2025 | same | fetched |
| Hybrid Tesseract+EasyOCR+Google Vision (BRAC thesis) | pipeline | - | 216 Bengali doc images, 9 categories, only 3 handwritten | char-level accuracy / CER (all images, raw) | 82.10 / 17.90 ; best categories 96.63 / 3.37 (>=90 on best categories only) | thesis, date n/s | https://dspace.bracu.ac.bd/bitstreams/ba79fe28-fbb3-41bb-8f7b-53990b1f892d/download | fetched |
| EasyOCR (same thesis) | open OCR | - | same | CLA / CER | all 69.99 / 30.01 ; best cats 90.98 / 9.02 | same | same | fetched |
| Tesseract ben (same thesis) | open OCR | - | same | CLA / CER | all 56.88 / 43.12 ; best cats 88.54 / 11.46 | same | same | fetched |
| Google Vision API | API | - | same | picked as best output on 160/216 images (74%) | no standalone CER | same | same | fetched |
| gemini-3.1-flash-lite via OpenRouter | API | n/s | Bongabdo/BN-HTRd/Chaos handwriting, 20,007 predictions | composite error (50% WER+50% CER, lower better) | 22.35 overall, ranked 1 (only model listed) | undated | https://reza2kn-banglaocr-triplethreat.hf.space/ | fetched |

NOT FOUND: Surya, PaddleOCR, Google Document AI, GPT/Claude on Bangla with CER/WER; any 2026 multi-model Bangla printed-text benchmark. No Bangla OCR option reaches 90% character accuracy on handwriting. Only printed-focused numbers pass 90 (BornoDrishti 94.7 top-1 on a character-classification task, not full-page OCR; Rabby 90.06 printed).

## (vi) Industrial visual defect / anomaly detection

| Model | Type | Dataset | Metric | Score | Source | Tag |
|---|---|---|---|---|---|---|
| Dinomaly multi-class | specialist (DINOv2 recon) | MVTec AD / VisA / Real-IAD | image AUROC | 99.6 / 98.7 / 89.3 (>=90 on first two) | https://arxiv.org/pdf/2405.14325v5 | fetched |
| Dinomaly single-class | specialist | same | image AUROC | 99.7 / 98.9 / 92.0 (>=90 on all three) | same | fetched |
| PatchCore (as tabulated in Dinomaly) | specialist | same | image AUROC | 99.1 / 94.7 / 89.4 | same | fetched |
| EfficientAD-S | specialist small | MVTec AD / VisA | image AUROC | 98.8 / 97.5 ; latency 2.2 ms, 614 img/s (RTX A6000) | https://arxiv.org/pdf/2303.14535 | fetched |
| EfficientAD-M | specialist small | MVTec AD / VisA | image AUROC | 99.1 / 98.1 ; 4.5 ms, 269 img/s | same | fetched |
| PatchCore (as tabulated in EfficientAD) | specialist | MVTec AD / VisA | image AUROC | 98.7 / 94.3 ; 32 ms, 76 img/s | same | fetched |
| AnomalyGPT unsupervised | VLM-based | MVTec AD | accuracy / image AUC | 93.3 / 97.4 | https://arxiv.org/pdf/2308.15366 | fetched |
| AnomalyGPT 1-shot (abstract) | VLM-based | MVTec AD | accuracy / image AUC | 86.1 / 94.1 | https://arxiv.org/abs/2308.15366 | fetched |
| AnomalyGPT 1-shot transfer | VLM-based | VisA | accuracy / image AUC | 77.4 / 87.4 | https://arxiv.org/pdf/2308.15366 | fetched |
| AnomalyGPT / LogSAD / AA-CLIP zero-shot etc. | various | MVTec AD | I-AUROC | 97.4 (AnomalyGPT, original prompt) ; 82.6 minimal prompt ; LogSAD 1-shot 89.1, full 98.0 ; AA-CLIP zero-shot ~84.5-84.9 | https://arxiv.org/pdf/2606.01992 (2026) | fetched |
| Same models on Assembled Panel (new dataset) | various | Assembled Panel | I-AUROC | AnomalyGPT 78.6 ; LogSAD 62.6 ; AA-CLIP 33.2 (all <90) | same | fetched |
| GPT-4o | API MLLM | MMAD (39,672 Qs, 8,366 images), 1-shot | avg accuracy | 74.92 | https://arxiv.org/html/2410.09453v3 | fetched |
| Gemini-1.5-pro / flash | API | MMAD | avg accuracy | 73.09 / 68.90 | same | fetched |
| Claude-3.5-sonnet | API | MMAD | avg accuracy | 68.36 | same | fetched |
| InternVL2-76B (best open) | open VLM | MMAD | avg accuracy | 70.75 | same | fetched |
| Human expert / ordinary | - | MMAD | avg accuracy | 86.65 / 78.69 | same | fetched |
| MVTec AD 2 | benchmark | 8,000+ images, 8 scenarios | AU-PRO0.05 | SOTA below 31% at 256x256 (per a summary) | https://www.themoonlight.io/en/review/the-mvtec-ad-2-dataset-advanced-scenarios-for-unsupervised-anomaly-detection | fetched (AI-generated review, weak) |
| Bangladesh textile defect thesis (BRAC) | specialist | ~1,909 factory photos, 4 classes (Hole, Knot/Slub, Spot, Thick/Missing Yarn); internal totals inconsistent | precision / recall / F1 | YOLOv8l+EfficientNet-B0 0.842/0.819/0.830 ; Faster R-CNN R50 0.802/0.785/0.793 ; SSD-VGG16 0.776/0.764/0.770 ; YOLOv8n 0.741/0.728/0.734 (all <90) | https://dspace.bracu.ac.bd/bitstreams/d596cd7c-1937-4126-bc77-bb6ad5462d67/download | fetched |

NOT FOUND: MVTec AD / VisA numbers for AnomalyDINO, WinCLIP, AnomalyCLIP; MMAD scores for any model newer than 2025 (GPT-5, Gemini 3, Qwen3-VL); AITEX, TILDA, ZJU-Leaper accuracy values (only ZJU-Leaper dataset pages surfaced in search, not opened); MVTec AD 2 per-method numbers. Image-level AUROC >=90: Dinomaly, PatchCore, EfficientAD on MVTec AD and VisA (PatchCore VisA 94.3-94.7). MLLM question-answer accuracy is far below 90.

## Prior-claim verification

| Claim | Verdict | Evidence |
|---|---|---|
| CORD F1 LayoutLMv3-base 96.56, large 97.46 | CONFIRM, but cited paper wrong | Numbers confirmed in LayoutLMv3 paper arXiv 2204.08387 (133M / 368M). arXiv 2207.13979 is a different paper (UTel, "Knowing Where and What"), which I saw reporting no CORD/SROIE/FUNSD numbers. |
| SROIE LayoutLMv2 96.25-96.61 (arXiv 2207.13979) | COULD NOT CHECK / source mismatch | 2207.13979 is UTel; no SROIE numbers on the page. LayoutLMv3 paper does not report SROIE. |
| imagetotable: 3-shot 80.9 CORD / 83.9 SROIE | CONFIRM (as stated on page) | Page cites LLM-TKIE 2025; I did not open the primary PMC12354842. |
| imagetotable: Qwen3-VL-235B 93.0, GPT-5-mini 87.7 SROIE; totals 94.9-98.9 | CONFIRM (as stated on page) | Page cites Doubleword vendor benchmark (D-grade); primary not opened. Range across five LLMs 84.3-93.0. |
| ReceiptBench ACL 2026, arXiv 2605.22413: Qwen3-VL-8B 0.795 vs Gemini-3-Pro 0.737, GPT-5 0.708 | CONFIRM numbers (0.7950, 0.7373, 0.7076) ; ACL 2026 venue NOT confirmed | abs page shows only arXiv preprint submitted 2026-05-21. Title: "From Recognition to Reasoning: Benchmarking and Enhancing MLLMs on Real-World Receipt Document Understanding". |
| FormNLU (2410.01609): GPT-4o 59.88 / 49.15; LXMERT 94.15 / 82.80; DAViD 92.62 / 88.78 | CONFIRM, with context | GPT-4o 59.88/49.15 is the text+vision zero-shot prompt (text-only is 42.09/36.00). LXMERT 94.15/82.80 is full-training-set; DAViD 92.62/88.78 is guidance-set-tuned. Metric is F1. (The abs page itself showed a different paper; numbers came from the html version.) |
| BornoDrishti: ViT-B 86M, printed 94.7, handwritten 68.9, Tesseract 73.5 | CONFIRM, with context | 94.7 and 68.9 are top-1 when trained on that domain only; Tesseract 73.49 is its printed score (35.80 handwritten, 57.56 overall). Combined top-1 is 83.77. Task is character-retrieval classification, no CER/WER, so not comparable with full-page OCR. |
| GraDeT-HTR 87M CER 6.19 vs Gemini 2.5 Flash CER 19.39 on BN-HTRd | CONFIRM | Also WER 14.20 vs 32.49. Gemini 2.5 Pro reportedly "slightly better" than Flash but not tested. On Bongabdo Gemini Flash CER 37.42 vs 8.68. |
| OmniDocBench 1.5: Qwen3.8 27B 91.1, Qwen3.8-Max 92.1 | CONFIRM | 91.1 on the Qwen3.8-27B model card (gitcode mirror of HF) ; 92.1 only on benchlm aggregator. Note that PaddleOCR-VL-1.5 (0.9B) scores higher at 94.50. |
| MVTec AD image AUROC PatchCore 99.1-99.6 | PARTLY | 99.1 confirmed (Dinomaly paper). 99.6 is Dinomaly multi-class in that table, not PatchCore. EfficientAD paper tabulates PatchCore at 98.7. |
| EfficientAD 99.8 | CONTRADICT | EfficientAD paper: 98.8 (S) / 99.1 (M). |
| AnomalyGPT accuracy 93.3% (2308.15366) | CONFIRM, with context | 93.3 is the unsupervised MVTec AD setting (image AUC 97.4). 1-shot is 86.1 MVTec, and VisA 1-shot transfer is 77.4. |
| GPT-4o 74.9% on MMAD (2410.09453) | CONFIRM | 74.92 average, 1-shot. Human expert 86.65. |

## Key takeaways for the paper
- Local small specialist OCR now matches or beats big APIs on parsing: PaddleOCR-VL-1.5 (0.9B) 94.50 on OmniDocBench v1.5 vs Gemini-3 Pro 90.33 and GPT-5.2 85.50 (same paper).
- Cheapest paid parsing seen: Reducto r-1 mini $1 per 1,000 pages, Mistral OCR 3 batch $1, Google Document AI Enterprise OCR $0.60-$1.50; Datalab Fast $4.
- Harder receipt reasoning (ReceiptBench) tops out at 0.795 F1 for any model; 90%+ results exist only on clean CORD/SROIE.
- Bangla handwriting OCR is the weakest area; best full-page number is GraDeT-HTR CER 6.19 / WER 14.20 on BN-HTRd (CER 93.8% char accuracy equivalent, own arithmetic from CER).
- Defect inspection: unsupervised specialists (PatchCore, EfficientAD, Dinomaly) exceed 94% image AUROC on MVTec AD and VisA; EfficientAD-S runs 614 img/s on an RTX A6000 (paper figure); MLLM API accuracy on MMAD is about 75% (2025 models).

# -*- coding: utf-8 -*-
"""Builds bd_task_taxonomy_candidates.md and .csv from rows_data.py (single source of truth)."""
import csv, sys, io
sys.path.insert(0, r"D:\FA_SKIB\AI_FIN\planning\_scout_scripts")
from rows_data import ROWS, GROUPS, FIELDS

OUT_DIR = r"D:\FA_SKIB\AI_FIN\planning"


def esc(s):
    return str(s).replace("|", "/").replace("\n", " ").strip()


# ------------------------------------------------------------------ CSV
with open(OUT_DIR + r"\bd_task_taxonomy_candidates.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=FIELDS, quoting=csv.QUOTE_MINIMAL)
    w.writeheader()
    for r in ROWS:
        row = dict(r)
        row["group"] = GROUPS[r["group"]].split(" - ", 1)[0] + " | " + GROUPS[r["group"]].split(" - ", 1)[1]
        w.writerow(row)

# ------------------------------------------------------------------ budget maths
MODELS_TEXT = 6      # lfm3_1p7b, lfm3_vl_2b, qwen3p5_4b, qwen3p5_9b, gemma4_12b, gemma4_e4b
MODELS_VIS = 5       # all but lfm3_1p7b (config.yaml modality: text)
MODELS_OCR = 6       # 5 vision + glm_ocr
NEW = [
    # id, family, dataset, langs, metric, units, models, n_lean, n_full
    ("T7", "1b", "swapnillo/BN-HTR-Handwritten-Dataset (class=='line')", "bn", "CER (+WER)", 1, MODELS_OCR, 15, 20),
    ("T8", "1c", "Mausul/bafco (kie: bn + en splits)", "bn, en", "value exact match / token-F1 / normalised edit sim.", 2, MODELS_VIS, 15, 20),
    ("T9", "2+4", "Badhon/BankChatIntent (test.csv)", "bn, bl (Banglish), en", "accuracy + macro-F1", 3, MODELS_TEXT, 15, 20),
    ("T10", "4", "aplycaebous/BnSentMix + khondoker/SentNoB", "bl/mixed, bn", "macro-F1", 2, MODELS_TEXT, 15, 20),
    ("T11", "3", "momahadi/bangladesh-bar-council-exam-dataset", "bn, en (MT)", "accuracy", 2, MODELS_TEXT, 15, 20),
    ("T12", "5b", "davidstap/NTREX (ben_Beng / eng_Latn)", "en->bn, bn->en", "chrF", 2, MODELS_TEXT, 15, 20),
    ("T13", "6", "CohereLabs/include-base-44 (Bengali, country=Bangladesh)", "bn", "accuracy", 1, MODELS_TEXT, 15, 20),
]
lean = sum(n[5] * n[6] * n[7] for n in NEW)
full = sum(n[5] * n[6] * n[8] for n in NEW)
think_q = sum(n[5] * 4 for n in NEW)          # qwen3p5_4b only, think_sample_size = 4 per unit
think_hi = think_q * 2                          # if lfm3_1p7b 'auto' also resolves to a thinking variant
trim_t1 = 10 * 3 * MODELS_TEXT                  # T1 30 -> 20 items for 3 variants
trim_t5 = 10 * 1 * MODELS_VIS                   # T5 30 -> 20 items
trims = trim_t1 + trim_t5
b_lo, b_hi = 2400, 2800

new_rows = []
for t in NEW:
    new_rows.append(f"| {t[0]} | {t[1]} | NEW | `{t[2]}` | {t[3]} | {t[4]} | {t[7]} / {t[8]} | {t[6]} | {t[5]*t[6]*t[7]} / {t[5]*t[6]*t[8]} |")
new_table = "\n".join(new_rows)

# ------------------------------------------------------------------ family tables
COLS = ["Dataset (config / split)", "Size (from metadata)", "Licence / commercial / gated", "Columns (dtypes)",
        "Example (truncated)", "Languages / scripts", "Gold and offline metric", "Length / 8,192 fit",
        "Bangladesh relevance", "Status, provenance, risks, verdict"]


def table_for(g):
    lines = ["| " + " | ".join(COLS) + " |", "|" + "|".join(["---"] * len(COLS)) + "|"]
    for r in ROWS:
        if r["group"] != g:
            continue
        cfg = f" (cfg `{esc(r['config'])}` / split `{esc(r['split_used'])}`)" if r["config"] not in ("-", "") else ""
        c0 = f"**{esc(r['dataset_id'])}**{cfg}"
        c2 = f"{esc(r['license_on_hub'])}; commercial: {esc(r['commercial_use'])}; gated: {esc(r['gated'])}"
        c6 = f"{esc(r['gold_format'])}; metric: {esc(r['offline_metric'])}"
        c7 = f"{esc(r['length_class'])}; fits 8k: {esc(r['fits_8192'])}"
        c9 = (f"**{esc(r['status'])}.** Provenance: {esc(r['provenance'])}. Risks: {esc(r['risks'])}. "
              f"Verdict: {esc(r['verdict'])}.")
        if r["source_url"]:
            c9 += f" <{r['source_url']}>"
        cells = [c0, esc(r["size_from_metadata"]), c2, esc(r["columns_dtypes"]), esc(r["example_summary"]),
                 esc(r["languages_scripts"]), c6, c7, esc(r["bd_relevance"]), c9]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


family_sections = []
for g in ["1a", "1b", "1c", "2", "3", "4", "5a", "5b", "5c", "6", "7", "8"]:
    family_sections.append(f"### {GROUPS[g]}\n\n{table_for(g)}\n")
families_md = "\n".join(family_sections)

# ------------------------------------------------------------------ narrative
MD = f"""# Bangladesh task taxonomy: dataset candidates for the LLM-deployment benchmark

Scouting report, 1 Nov 2026. Scope: recommendations only; the lead decides. Everything below was checked on the
Hugging Face Hub (metadata, repo file listings, parquet footers, streaming of at most 3 truncated rows per dataset).
No hosted-model API, GPU, Ollama or full download was used. Helper scripts are in
`D:\\FA_SKIB\\AI_FIN\\planning\\_scout_scripts\\`. The CSV `bd_task_taxonomy_candidates.csv` (UTF-8 with BOM) holds one row per
candidate (a few rejected near-duplicates share a row; their `dataset_id` contains ';').

## 0. Summary of the recommendation

Nine task families (cap was ten) covering requested families 1-7; family 8 (health, agriculture, code) is deferred.
Existing T1-T6 are mostly kept; MVTec is replaced by a knit-fabric fault set that appears to come from Bangladeshi mills;
seven lean new tasks (T7-T13) add handwriting, Bangladeshi forms, banking/Banglish intent, Banglish sentiment, legal MCQ,
translation and Bangladeshi public-service MCQ.

Decisions needed from the lead: (1) whether non-commercial licences (BaFCo, BankChatIntent, XL-Sum, MVTec) are acceptable;
(2) whether an HF token can be supplied (unlocks banking14, FLORES+, BN-HTRd); (3) permission to email the uploaders of
arobin79 (T4), swapnillo (T7) and fabricfaultdetection/isl (T6') about licence and provenance; (4) acceptance of synthetic
data for T9, clearly labelled.

| Family | Task | Action | Dataset |
|---|---|---|---|
| 1a OCR printed | T4 | KEEP (licence unconfirmed; fallback below) | arobin79/bangla-ocr-validation_data_printed; fallback sarvamai/indic-ocr-bench (Bengali rows, Apache-2.0) |
| 1b OCR handwritten (line) | T7 | NEW | swapnillo/BN-HTR-Handwritten-Dataset (class=='line'; licence/provenance to confirm) |
| 1c forms and receipts | T5 + T8 | KEEP T5 (CORD, trim) + NEW T8 | naver-clova-ix/cord-v2; Mausul/bafco (Bangladeshi forms, bn+en) |
| 2 finance/banking + 4 customer intent | T9 | NEW | Badhon/BankChatIntent (synthetic, bn/Banglish/en) |
| 4 customer sentiment | T10 | NEW | aplycaebous/BnSentMix + khondoker/SentNoB |
| 3 legal | T11 | NEW | momahadi/bangladesh-bar-council-exam-dataset (bn + MT en) |
| 5 corporate | T3 + T12 | KEEP T3 (fix Bangla scoring) + NEW T12 | csebuetnlp/xlsum; davidstap/NTREX (en<->bn) |
| 6 knowledge/public service | T1, T2 + T13 | KEEP T1/T2 (trim T1) + NEW T13 | belebele; Global-MMLU-Lite; CohereLabs/include-base-44 (Bengali) |
| 7 garment QC | T6 -> T6' | REPLACE | fabricfaultdetection/isl (7 knit-fabric faults; provenance to confirm); MVTec as fallback |

Estimated new queries: **{lean:,} (lean, 15 items per language/script)** or {full:,} (20 items), plus {think_q}-{think_hi}
thinking-subset queries. With the existing T1-T6 at the lead's 2,400-2,800 and the two trims in section 3, the lean plan
lands at about {b_lo + lean + think_q - trims:,} to {b_hi + lean + think_hi - trims:,} queries, under the 4,000 cap.

Families with no usable public dataset (build recipes in section 6): Bangla receipts/invoices, real Bangla or
Bangladesh-English financial text (finance), real customer complaints, customer reply drafting (no scorable reference),
Bangla legal judgment classification/summarisation within 8k tokens, Bangladesh-specific health/agriculture advisory,
handwritten Bangla forms.

## 1. Method, conventions and caveats

* **Discovery.** `HfApi.list_datasets` with `language:bn` filter and ~60 keyword searches (ocr, hand, legal, law, bank,
  finan, sentiment, intent, ner, qa, summar, trans, banglish, medical, agri, code, fabric, defect, receipt, ...);
  `author=` listings for csebuetnlp, hishab, sustcsenlp, ai4bharat, Helsinki-NLP, Mausul; web searches for papers and
  Bangladeshi sources (Mendeley, arXiv). Every ID in the CSV was returned by the Hub (exists = yes).
* **Verification.** `dataset_info` (licence, gated, card configs/splits/features), `list_repo_files`, parquet footers
  (`footer_rows.py`: row counts and Arrow schema from the file footer only), `HfFileSystem` range reads for tiny text files,
  and `datasets.load_dataset(..., streaming=True)` + `islice` (`stream_peek.py`) for column names/dtypes and at most 3 rows,
  each value cut at 200 characters.
* **No HF token** was available, so gated sets (learn-abc/banking14, openlanguagedata/flores_plus, ai4bharat/IN22-Gen,
  shaoncsecu/BN-HTRd_Splitted, meharuhanzz/OCR-Bench1000-Bengali, samanjoy2/BnMMLU) could not be streamed; this is recorded.
* **Licence reading.** "Commercial: Yes" means CC BY / Apache-2.0 / MIT / CC0 (CC BY-SA with share-alike). NC, NC-SA, ND and
  "none on Hub" are flagged. The Hub tag is the uploader's claim and is not independently audited.
* **Length classes.** short < 300 tokens, medium 300-1,500, long > 1,500. Assumed 2-3 characters per token for Bangla and
  ~4 for English in the project's tokenizers; the Layer-1 tokenizer study should replace these. "Fits 8,192" refers to a
  single prompt plus the expected output.
* **Query counting.** Text tasks run on 6 models (lfm3_1p7b, lfm3_vl_2b, qwen3p5_4b, qwen3p5_9b, gemma4_12b, gemma4_e4b);
  image tasks on the 5 vision models (config.yaml marks lfm3_1p7b as text-only); OCR tasks add glm_ocr (6). Thinking-on
  subsets (`think_sample_size` = 4 per language unit on qwen3p5_4b) are listed separately.
* **Side effects.** Three tiny README-only cache folders (about 7 KB) were created under
  `C:\\Users\\FA_SKIB\\.cache\\huggingface\\hub` (fabricfaultdetection--isl, Reza2kn--bangla-ocr-double-benchmark,
  sarvamai--indic-ocr-bench) before I redirected `HF_HOME` to `planning\\_scout_scripts\\_hf` (about 200 KB of READMEs).
  No dataset shards were cached. Nothing under `model_c_rtx3080ti_benchmark` was modified.
* **Tools already installed that unblock scoring** (checked in `.venv\\Lib\\site-packages`): `rapidfuzz` (CER/WER),
  `rouge_score` (custom `tokenizer=` argument makes Bangla ROUGE possible), `nltk` (`translate.chrf_score`), `numpy`, `pandas`,
  `scipy`. scikit-learn and sacrebleu are not installed; macro-F1 is a few lines of numpy.

## 2. (a) Candidate tables by family

Status vocabulary: existing = already in config.yaml; recommended = in the final set; alternative = viable second choice;
optional = outside the 10-family cap; reject = unusable (reason given).

{families_md}

## 3. (b) Recommended final set, mapping to T1-T6, and query budget

### 3.1 What happens to the existing tasks

| Existing | Action | Reason |
|---|---|---|
| T1 facebook/belebele (en, bn, bn_latn) | KEEP, trim 30 to 20 per variant | Reading comprehension is a core capability and the romanised variant probes Banglish. Passages are generic news text, so re-label the sector as "reading comprehension / FAQ answering", not "public-service triage". CC BY-SA 4.0. |
| T2 CohereLabs/Global-MMLU-Lite (en, bn) | KEEP at <= 60 (config `anchor_sample_size`) | Needed to anchor against published API scores. At 150 items it costs 150 x 2 x 6 = 1,800 queries; at 60 it costs 720. This is the single biggest lever on the cap. |
| T3 csebuetnlp/xlsum (en, bn) | KEEP and fix Bangla scoring | Bangla need not stay unscored: `rouge_score.RougeScorer(..., tokenizer=<whitespace tokenizer>)` and `nltk.translate.chrf_score` both run offline with installed packages. Bengali test has 1,012 rows (parquet footer). The Hub loading script is rejected by datasets 5.1 (RuntimeError), so keep reading `refs/convert/parquet` as `load_public_datasets.py` already does. CC BY-NC-SA. |
| T4 arobin79/bangla-ocr-validation_data_printed | KEEP only if licence confirmed; else swap to sarvamai/indic-ocr-bench | The repo has no licence and only 1,555 rows. sarvamai is Apache-2.0 with real printed pages (Bengali 271 blocks per README). |
| T5 naver-clova-ix/cord-v2 | KEEP, trim 30 to 20 | CC BY 4.0 receipt extraction; pair with BaFCo for Bangladeshi relevance. |
| T6 introvoyz043/mvtec-ad | REPLACE with T6' (fabricfaultdetection/isl) | Carpet/leather/grid are not apparel cloth and the licence is NC-SA. ISL carries 7 knit-fabric fault classes, consistent with the ISL-Knit benchmark from Bangladeshi knit dyeing mills (the link is inferred; the Hub README is empty). Keep MVTec as a fallback if provenance of the Hub copy cannot be confirmed. |

### 3.2 New tasks

| Task | Family | Action | Dataset (config / filter) | Languages | Metric | Items per language: lean / full | Models | Queries: lean / full |
|---|---|---|---|---|---|---|---|---|
{new_table}
| T6' | 7 | REPLACES T6 | `fabricfaultdetection/isl` (test) | en, bn prompts | accuracy / macro-F1 on a derived label | same N as T6 | 5 | net 0 |

Task notes
* **T7** filter `class=='line'` while streaming a bounded prefix of the train split; images are small crops, outputs short.
  Score CER and WER on NFC-normalised text (rapidfuzz). If the lead can log in, BN-HTRd (`shaoncsecu/BN-HTRd_Splitted`)
  is the authoritative upstream.
* **T8** flatten `annotations` (nested JSON strings: `key_text`, `key_bbox_pixel`, value) into (page image, key) -> value
  items. Downscale to the 1,600 px `max_image_side`. One page can supply several items; sample across distinct forms.
* **T9** read `test.csv` directly (the Hub ClassLabel cast fails). Keep script strata bn / bl / en; drop `mx` (code-mixed)
  or fold it into bl. Report macro-F1 as well as accuracy because `out_of_scope` is a reject class.
* **T10** BnSentMix has no splits (seeded sample; take label names from arXiv 2408.08964); SentNoB gives clean Bangla
  script. Collapse to a common polarity if label sets differ.
* **T11** 100 questions per split; use 2022+2023, skip the cancelled item(s), parse the Bangla option letter. English is
  machine-translated, so report en-vs-bn gaps with that caveat.
* **T12** NTREX: pair line i of `ben_Beng/newstest2019-ref.ben.txt` with line i of `eng_Latn/newstest2019-ref.eng.txt`.
  Score chrF; use a fixed prompt and the same 15 sentences in both directions.
* **T13** filter `country=='Bangladesh'`; parse the answer index.
* **T6'** convert each YOLO label file to a per-image label set; use images with a single class for accuracy, and report
  per-class recall for the rest. Images are 1600x1200 to 4128x3096, so downscaling to 1,600 px may erase small faults
  (Needle mark, Hole); state that as a limitation.

### 3.3 Query budget against the 4,000 cap

| Item | Queries |
|---|---|
| Existing T1-T6 as stated by the lead | {b_lo:,} to {b_hi:,} |
| New T7-T13, lean (15 items per language/script) | +{lean:,} |
| Thinking subsets for the new tasks (qwen3p5_4b only; up to double if lfm3_1p7b also thinks) | +{think_q} to +{think_hi} |
| Trim T1 30 to 20 per variant (3 x 10 x 6) | -{trim_t1} |
| Trim T5 30 to 20 (10 x 5 vision models) | -{trim_t5} |
| **Total, lean** | **{b_lo + lean + think_q - trims:,} to {b_hi + lean + think_hi - trims:,}** |
| Total, full tier (20 items) with the same trims | {b_lo + full + think_q - trims:,} to {b_hi + full + think_hi - trims:,} (exceeds 4,000 at the top of the range; use only if the existing tasks cost <= about 2,600) |

If the existing T1-T6 are actually run at the `config.yaml` values (sample 16, anchor 60) instead of 30/150, the headroom is
larger and the full tier would probably fit (re-check with the dry-run estimate). Retries (`max_retries: 1`) are not included in any figure. Statistical caution: 15 items per cell gives a
95% interval of roughly +-25 percentage points on a single accuracy; report pooled results across models and show
intervals.

## 4. (c) Risks

**Licence**
* Non-commercial or share-alike: Mausul/bafco (CC BY-NC 4.0), Badhon/BankChatIntent and BanglaEComIntent (CC BY-NC-SA 4.0),
  csebuetnlp/xlsum (CC BY-NC-SA 4.0), MVTec (CC BY-NC-SA 4.0), khondoker/SentNoB (CC BY-ND 4.0), NTREX and belebele (share-alike).
  If the study or a derived product is commercial (consultancy), NC items need a decision. Publishing only scores and
  not redistributing the data is the safer reading, but get it confirmed.
* No licence on the Hub: arobin79 (T4), swapnillo (T7), sustcsenlp SentNoB copy, several textile sets. Treat as
  all-rights-reserved until the uploader answers.
* Custom or unclear: momahadi Bar Council exam ("other"; uploader claims no copyright over the questions) and
  azminetoushikwasi/bangla-bcs-qs (third-party question banks under an Apache tag).

**Gating and access**
* No HF token was available. banking14, FLORES+, IN22-Gen, BN-HTRd_Splitted need login; OCR-Bench1000-Bengali and BnMMLU need manual approval.
* Several Hub datasets are loading-script based (xlsum, squad_bn, IndicQA, MASSIVE, financial_phrasebank). datasets 5.1
  rejects scripts; use `refs/convert/parquet` (exists for xlsum, squad_bn, IndicQA, MASSIVE; 404 for financial_phrasebank).
* Messy files: BankChatIntent CSV breaks the ClassLabel cast; National-E-Service CSVs are not UTF-8; IndicQA JSON is not
  streamable by the generic json loader; the Hub viewer fails for bar-exam, ISL and BanglishRev (read raw files).

**Label quality and provenance**
* T9 (BankChatIntent) and BanglaEComIntent are synthetic, single-annotator, template-disjoint splits; the card's own
  hand-written holdout scores 0.518 versus 0.715 on the test split. Label them synthetic and do not generalise.
* Smishing set: collection method undisclosed, placeholder numbers in samples.
* BnSentMix label names are not on the card; SentNoB agreement is moderate (Fleiss kappa 0.53 per a web snippet).
* ISL (T6') and swapnillo (T7): the uploader does not state the source. The match to ISL-Knit (7 fault classes, Bangladeshi
  knit dyeing mills, Heliyon Sept 2024) and to BN-HTRd (image ids) is inferred. Contact the uploaders or fetch the
  upstream before claiming provenance in the paper.
* Bar-exam English is machine translation; one 2022 answer is "cancelled"; option keys vary (Bangla letters or A-D).
* Reza2kn pages are augmented copies of 186 distinct source pages, so rows are not independent.
* fabricfaultdetection/label_fault includes augmented copies; use the `Real/` folder.

**Contamination**
* Belebele, Global-MMLU(-Lite), XL-Sum, NTREX/WMT newstest2019, FLORES, TyDiQA, MMLU-derived sets and CORD are public and
  likely in training data of Qwen/Gemma-class models. Bar Council exams and BCS question banks are public PDFs. Results
  measure ability plus possible memorisation; the cost-per-success metric is less sensitive than rankings.
* Bangladesh-specific sets (BaFCo, ISL, BankChatIntent, smishing) are 2024-2026 and less likely seen.

**Validity of the tasks**
* Image downscaling to 1,600 px can destroy small fabric faults and small print on forms.
* Page-level handwriting (Reza2kn) forces 1,000+ Bangla output tokens per query on a 12 GB GPU; the line-level T7 avoids that.
* SCoB judgments (4k-223k characters) cannot fit 8,192 tokens; do not truncate them and call it summarisation.
* Translation chrF is a surface metric; keep it as a relative cost-per-success signal, not as a quality claim.
* Synthetic Banglish (banglish-sentiment-2026, parts of BankChatIntent) is cleaner than real Banglish; BnSentMix is the real-text counterweight.

## 5. (d) Evidence the team should supply to justify each family's relevance

Primary publications should be cited rather than press summaries. The figures in the "seen in my searches" column were
only seen in press articles and are not verified.

| Family | Claim to support | Source to cite (primary) | Statistic to extract | Seen in my searches (press, unverified) |
|---|---|---|---|---|
| OCR / forms (1a-1c) | Paper forms and scanned documents are routine in Bangladeshi offices; digitisation demand is real | a2i / ICT Division e-service catalogue; BFIU and Bangladesh Bank e-KYC guidance; BaFCo paper (arXiv 2607.05614) for the form corpus | number of national e-services and form types; share of services still paper-based; BaFCo form counts | BaFCo: 200 forms for layout and 156 for key-value extraction |
| Finance (2) | Banks and mobile financial services handle high volumes where automated intent routing and fraud screening matter | Bangladesh Bank MFS statistics (monthly: accounts, transactions, value); Bangladesh Bank payment systems reports; World Bank Global Findex for Bangladesh | MFS accounts and monthly transactions; account ownership | MFS monthly transactions reported at 678.63 million for Oct 2025 (note: one provider's data gap) |
| Microfinance (2) | MFIs serve tens of millions of borrowers and need document and SMS workflows | MRA "Microfinance in Bangladesh (Annual Statistics)" (formerly "NGO-MFIs in Bangladesh") | number of licensed MFIs, borrowers, branches, loans disbursed | 724 licensed MFIs (June 2024); about 40.9 million beneficiaries (June 2023) |
| Customer-centric (4) | Customers write in Bangla, English and romanised Bangla; complaints are a measurable load | Bangladesh Bank Customer Interest Protection Center (CIPC) complaint reports; BTRC subscriber statistics; BnSentMix (arXiv 2408.08964) and BanglishRev (arXiv 2412.13161) for Banglish prevalence | complaints received and resolved per year; share of code-mixed/romanised text in the corpora | CIPC: 10,542 complaints, 82% resolved, FY2022-23 |
| Legal (3) | Backlog and legal-aid demand create need for retrieval/Q&A over Bangladeshi law in Bangla | Supreme Court of Bangladesh annual report / case statistics; bdlaws.minlaw.gov.bd; Bangladesh Bar Council exam notices; check the Bangla-language-in-courts statute and the paper behind momahadi's dataset (arXiv 2607.23446) | pending cases by court level; number of Acts in force; Bar exam candidates and pass rate | about 4.5 million pending cases across courts at end-2024 |
| Corporate (5) | Translation and summarisation of circulars, notices, contracts and news is daily office work in an English/Bangla environment | BBS economic census (establishment counts); BASIS / ICT Division on IT and ITES services; regulator circulars published in one language only | number of firms and SMEs; ICT-service export value | not collected |
| Knowledge / public service (6) | Citizens and officers need factual public-service answers in Bangla | Bangladesh Public Service Commission annual reports (applicants per post); a2i service catalogue; INCLUDE benchmark paper (regional exam questions) | applicants and posts; question topics in INCLUDE Bengali | not collected |
| Garment QC (7) | RMG dominates exports and fabric inspection is a manual cost centre | BGMEA / BKMEA / EPB export statistics; ISL-Knit paper (Heliyon 2024: knit dyeing industries, 7 fault types, four-point inspection system); factory audit literature on inspection cost | RMG share of exports; knit vs woven split; inspector headcount or defect-rate figures from ISL-Knit | RMG about 80% of exports (press / Statista snippets) |
| Optional (8) | Health, agriculture and IT services are plausible but unsupported by Bangladeshi datasets | DGHS and DAE publications; BASIS member statistics | n/a | n/a |

## 6. Families with no usable public dataset, and how to build one

* **Bangla receipts and invoices.** No Bangla receipt set exists on the Hub (receipt searches return Thai, Japanese, Korean,
  Czech, Russian, Malaysian, Indonesian sets). Build 100-150 anonymised Bangladeshi documents: supershop and pharmacy
  receipts, utility bills (electricity, gas, water), bKash/Nagad statement screenshots, VAT challans. Fields:
  merchant, date, total, VAT, line items. Two annotators, double-annotate 20%, report agreement; consent and PII masking
  are required. Cheaper fallback: render synthetic receipts with Bangla fonts (the Reza2kn pipeline shows the method).
* **Real Bangla / Bangladesh-English financial text.** Only synthetic intent sets (BankChatIntent) and a lexicon-labelled
  Kaggle news set (7,695 Daily Ittefaq articles, sentiment from a lexicon, not humans; not verified further) were found.
  Public sources to label: Bangladesh Bank circulars and press releases, DSE price-sensitive disclosures (dividend, AGM,
  rights, board meeting), bank product FAQs, MFI loan terms. Tasks: circular-type classification (6-10 types), key-field
  extraction (effective date, applicable institutions, rate), yes/no QA on a paragraph. Labelling: 2 annotators with a
  codebook, 300-500 items, majority vote.
* **Real customer complaints.** BanglaPSG (Mendeley Data, 2026, six public-service categories and three severity levels)
  exists but is not on the Hub; its licence was not verified. For banks, telecoms and MFS no labelled public data was found.
  Option: seed from the categories in the Bangladesh Bank CIPC reports, write realistic complaints with domain staff, and
  label them as synthetic.
* **Customer reply drafting.** No Bangladeshi dataset with a single scorable reference. csebuetnlp/dailydialogue_bn is a
  translation of English chit-chat. Overlap metrics against one reference are unreliable, so drop this task or score only
  structured properties (contains the order id, uses the requested language) with rules.
* **Legal judgment classification / summarisation.** Only the SCoB set (235 English judgments, 4k-223k characters).
  Build from public judgments (supremecourt.gov.bd, BLAST, bdlaws): classification by area of law from the first ~1,500
  tokens, or ratio extraction against official headnotes. Two lawyers label 150-200 items.
* **Bangladesh-specific health and agriculture advisory.** Existing sets are translated US medical exams (BanglaMedBench),
  Indian agriculture (AgriFair), or tiny/NC. Build from DGHS/DAE public advisory leaflets with expert-verified QA pairs.
* **Handwritten Bangla forms.** BaFCo covers printed and scanned forms only. Collect filled-in forms with consent or
  synthesise filled values in handwriting fonts; label field values.
* **Software / IT services.** MBPP-Bangla and mHumanEval-Benchmark (Bangla prompts) exist but scoring needs code
  execution in a sandbox. Defer.

## 7. Appendix: verification log of failures and quirks

| Item | Result |
|---|---|
| learn-abc/banking14-intents-en-bn-banglish | gated=auto; streaming raised DatasetNotFoundError without a token |
| csebuetnlp/xlsum via load_dataset | RuntimeError: dataset scripts are no longer supported; parquet branch works (bengali test 1,012; english test 11,535) |
| ai4bharat/IndicQA bn.json | generic json loader failed ("Expected object or value"); parquet branch works (1,763 test rows) |
| Badhon/BankChatIntent via load_dataset | ArrowInvalid (string value vs int ClassLabel); `csv:` loader works |
| Mahadih534/Bangladeshi_National_E-Services | UnicodeDecodeError (non-UTF-8 CSV) |
| takala/financial_phrasebank | script-based; refs/convert/parquet returns 404 |
| fabricfaultdetection/isl, momahadi bar exam, BanglishRev, Mausul/bafco | Hub viewer errors or no card; read raw files instead |
| radhakrishnadeshpande/BN_HTR | one retry on connection reset; row read ok |
| Scripts | hub_search.py, verify_meta.py, names.py, stream_peek.py, footer_rows.py, file_sizes.py, repo_counts.py, rows_data.py, build_deliverables.py |
"""

with open(OUT_DIR + r"\bd_task_taxonomy_candidates.md", "w", encoding="utf-8") as f:
    f.write(MD)
print("rows:", len(ROWS), "lean", lean, "full", full, "think", think_q, think_hi, "trims", trims)
print("lean total range:", b_lo + lean + think_q - trims, b_hi + lean + think_hi - trims)
print("full total range:", b_lo + full + think_q - trims, b_hi + full + think_hi - trims)

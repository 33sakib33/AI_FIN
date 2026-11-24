---
language:
- as
- bn
- brx
- doi
- en
- gu
- hi
- kn
- ks
- kok
- mai
- ml
- mni
- mr
- ne
- or
- pa
- sa
- sat
- sd
- ta
- te
- ur
license: apache-2.0
task_categories:
- image-to-text
- text-generation
tags:
- ocr
- indic
- document-understanding
- multilingual
size_categories:
- 10K<n<100K
configs:
- config_name: default
  data_files:
  - split: test
    path: test/*
  - split: small_representative
    path: small_representative/*
---

# Sarvam Indic OCR Bench

Global benchmarks focus heavily on English document parsing, and to the best of our knowledge there is no Indic OCR benchmark of comparable breadth and rigor. **Sarvam Indic OCR Bench** fills this gap with **6,909** curated text-block samples drawn from document pages spanning the **19th century to the present**, across a wide range of scan quality and content types—including textbooks, newspapers, magazines, and other published material.

The benchmark covers **23 languages**: all **22 languages listed in the Eighth Schedule of the Indian Constitution**, plus **English**. Samples are curated at the **semantic block level** so that models are evaluated on coherent units of text rather than full noisy pages. Each block includes a document image and its corresponding ground-truth transcription.

All ground-truth text has been **reviewed twice by human language experts** to ensure linguistic accuracy before inclusion in the final benchmark.

## Dataset splits

| Split | Samples | Description |
| --- | ---: | --- |
| `test` | 6,909 | Full evaluation set |
| `small_representative` | 1,173 | ~51 samples per language; stratified by word length for quick sanity checks |

Each record contains:

| Field | Type | Description |
| --- | --- | --- |
| `image` | Image | PNG crop of the text block |
| `image_name` | string | Unique sample identifier |
| `gt` | string | Ground-truth transcription |
| `language` | string | Language name (e.g. `Hindi`, `Tamil`) |

## Language distribution

Samples are balanced as evenly as possible across languages, subject to the availability of high-quality blocks in each language.

| Language | ISO 639-3 | Samples |
| --- | --- | ---: |
| Assamese | `asm` | 471 |
| Bengali | `ben` | 271 |
| Bodo | `brx` | 238 |
| Dogri | `doi` | 319 |
| English | `eng` | 300 |
| Gujarati | `guj` | 300 |
| Hindi | `hin` | 228 |
| Kannada | `kan` | 300 |
| Kashmiri | `kas` | 262 |
| Konkani | `kok` | 266 |
| Maithili | `mai` | 279 |
| Malayalam | `mal` | 300 |
| Manipuri | `mni` | 207 |
| Marathi | `mar` | 300 |
| Nepali | `nep` | 437 |
| Odia | `ori` | 300 |
| Punjabi | `pan` | 300 |
| Sanskrit | `san` | 325 |
| Santhali | `sat` | 274 |
| Sindhi | `snd` | 248 |
| Tamil | `tam` | 299 |
| Telugu | `tel` | 300 |
| Urdu | `urd` | 385 |
| **Total** | | **6,909** |

## Evaluation

We evaluate OCR quality using **Character Error Rate (CER)** and **Word Error Rate (WER)**. Predictions and ground truth are normalized before scoring (Unicode NFC, newline flattening, quote and dash unification, Indic punctuation standardization, and related formatting rules). Samples with ambiguous ground truth—such as inconsistent colon or slash spacing, ellipsis runs, or transcription artifacts—are excluded from the benchmark.

**Word accuracy** is reported as:

$$\text{Word Accuracy} = 100 \times (1 - \text{WER})$$

Predictions that exhibit runaway repetition (tail loops) are flagged separately and excluded from valid-sample metrics.

## Computing scores

A self-contained scorer, [`metrics.py`](./metrics.py), is included in this repo. It is **stdlib-only** (no third-party packages) and computes CER/WER with the benchmark's content normalization.

**1. Get the scorer:**

```bash
hf download sarvam/indic-ocr-bench metrics.py --repo-type dataset --local-dir .
```

**2. Prepare a predictions JSON** — a list of objects with `image_name`, `gt`, `pred`, and (optionally) `language` for the per-language breakdown:

```json
[
  {"image_name": "sample_id", "gt": "ground truth text", "pred": "model output", "language": "Hindi"}
]
```

**3. Run the scorer:**

```bash
python metrics.py --input predictions.json --normalize --overwrite
```

`--normalize` applies the full **content normalization** (Unicode NFC/NFKC, newline/whitespace flattening, quote/dash unification, Indic punctuation standardization, and stripping of HTML, quotes, asterisks, bullets/list markers, ZWJ/ZWNJ, and filler rules) so CER/WER reflect genuine word/character errors rather than formatting differences. CER and WER are capped at 1.0 per sample.

The scorer writes a JSON report and prints a summary. Key fields:

| Field | Meaning |
| --- | --- |
| `avg_metrics.cer` / `avg_metrics.wer` | Mean CER / WER over all scored samples |
| `word_accuracy` | `100 × (1 − WER)` |
| `valid_samples_cer` / `valid_samples_wer` | CER / WER excluding loop/catastrophic outputs |
| `valid_word_accuracy` | Word accuracy over valid samples |
| `loop_failure_count` | Predictions flagged as runaway/degenerate |
| `missing_prediction_count` | Samples with an empty prediction |
| `lang_wise_scores` | Per-language `cer` / `wer` / `sample_count` (needs the `language` field) |

Run `python metrics.py --help` for all options (e.g. `--replace-n` for newline-only normalization, `--output` for a custom path).

## Usage

```python
from datasets import load_dataset

ds = load_dataset("sarvam/indic-ocr-bench")

# Full benchmark
test = ds["test"]

# Quick per-language subset
small = ds["small_representative"]

print(test[0]["language"], test[0]["gt"][:80])
```

## Citation

If you use this benchmark, please cite:

```bibtex
@misc{sarvam-indic-ocr-bench,
  title={Sarvam Indic OCR Bench},
  author={Sarvam AI},
  year={2026},
  url={https://huggingface.co/datasets/sarvam/indic-ocr-bench}
}
```

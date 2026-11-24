---
language:
- bn
license: other
task_categories:
- image-to-text
tags:
- ocr
- htr
- handwriting
- bengali
- bangla
- handwritten-text-recognition
- document-level
pretty_name: BN_HTR - Bangla Handwritten Text Recognition (page level)
size_categories:
- n<1K
dataset_info:
  features:
  - name: image
    dtype: image
  - name: text
    dtype: string
  splits:
  - name: train
    num_bytes: 363735164
    num_examples: 768
  download_size: 362799349
  dataset_size: 363735164
configs:
- config_name: default
  data_files:
  - split: train
    path: data/train-*
---

# BN_HTR: Bangla Handwritten Text Recognition (page level)

Full-page images of handwritten Bangla text paired with line-by-line transcriptions, reformatted for image-to-text training. It contains about 768 pages.

## Source

This is a reformatted version of the **BN-HTRd** dataset:

- Dataset: *BN-HTRd: A Benchmark Dataset for Document Level Offline Bangla Handwritten Text Recognition (HTR)*, Mendeley Data, V4, DOI [10.17632/743k6dm543.4](https://doi.org/10.17632/743k6dm543.4)
- Paper: https://arxiv.org/abs/2206.08977
- Institution: University of Chittagong

According to the original dataset description, it was built from handwritten copies of texts from the BBC Bangla News corpus, with page images from 150 writers, and provides word, line and document-level annotations. This repository is **not** the original release. Please read the original page and paper for the collection protocol, writer details and the full benchmark.

## Dataset structure

```
BN_HTR/
├── images/
│   ├── 1_1.jpg
│   ├── ...
│   └── metadata.jsonl
└── labels/
    ├── 1_1.txt
    └── ...
```

- `images/<doc>_<page>.jpg`: one handwritten page image.
- `labels/<doc>_<page>.txt`: transcription with the same base name. Each line of the file is one handwritten line, with words in reading order.
- `images/metadata.jsonl`: maps each image to its text for use with `datasets`.

## Data fields

| Field | Description |
|-------|-------------|
| `image` | Page image (JPEG) |
| `text` | Transcription; lines separated by `\n`, words separated by spaces |

## How the labels were built

The original word-level annotations use IDs of the form `doc_page_line_word` (for example `1_1_3_5` is document 1, page 1, line 3, word 5). Words were sorted numerically by line and word index and joined into one text file per page. A few malformed IDs were automatically repaired or skipped, so some labels may contain small errors.

## Usage

```python
from datasets import load_dataset

ds = load_dataset("radhakrishnadeshpande/BN_HTR", split="train")
print(ds[0]["image"], ds[0]["text"])
```

## Limitations

- Labels were rebuilt from word-level annotations and may contain spelling or alignment errors.
- Punctuation such as `।` and `,` may be separated from the previous word by a space.
- Segmentation boxes and the official train/test splits of the original dataset are not included.

## License

See the license on the original Mendeley Data page. Use of this dataset must follow those terms.

## Citation

Please cite the original dataset and paper:

```bibtex
@misc{bn_htrd_mendeley,
  title  = {BN-HTRd: A Benchmark Dataset for Document Level Offline Bangla Handwritten Text Recognition (HTR)},
  year   = {2023},
  doi    = {10.17632/743k6dm543.4},
  url    = {https://data.mendeley.com/datasets/743k6dm543/4},
  note   = {Mendeley Data, V4}
}

@misc{bn_htrd_arxiv,
  title = {BN-HTRd paper},
  url   = {https://arxiv.org/abs/2206.08977},
}
```
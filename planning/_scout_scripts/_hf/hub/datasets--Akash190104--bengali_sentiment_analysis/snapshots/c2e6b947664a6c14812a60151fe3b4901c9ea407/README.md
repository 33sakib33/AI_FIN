---
language:
- bn
license: cc-by-4.0
task_categories:
- text-classification
dataset_info:
  features:
  - name: text
    dtype: string
  - name: label
    dtype: int64
  splits:
  - name: train
    num_bytes: 2265730
    num_examples: 11807
  download_size: 919451
  dataset_size: 2265730
configs:
- config_name: default
  data_files:
  - split: train
    path: data/train-*
---
# Bengali Sentiment Analysis
## Context

The dataset contains 3307 Negative reviews and 8500 Positive reviews collected and manually annotated from Youtube Bengali drama.

Positive_Label=1 and Negative_Label=0

## Acknowledgements
Sazzed, Salim (2021), “Bangla ( Bengali ) sentiment analysis classification benchmark dataset corpus”, Mendeley Data, V4, doi: 10.17632/p6zc7krs37.4
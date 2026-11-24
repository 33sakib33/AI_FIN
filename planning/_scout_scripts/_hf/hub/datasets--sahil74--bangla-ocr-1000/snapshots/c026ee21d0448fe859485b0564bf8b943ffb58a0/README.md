---
dataset_info:
  features:
  - name: line_image
    dtype: string
  - name: text
    dtype: string
  - name: image
    dtype: image
  splits:
  - name: train
    num_bytes: 24718006.59689818
    num_examples: 1200
  download_size: 233051075
  dataset_size: 24718006.59689818
configs:
- config_name: default
  data_files:
  - split: train
    path: data/train-*
---

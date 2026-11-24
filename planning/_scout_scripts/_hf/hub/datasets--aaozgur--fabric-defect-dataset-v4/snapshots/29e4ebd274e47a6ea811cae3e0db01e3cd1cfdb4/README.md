---
dataset_info:
  features:
  - name: image
    dtype: image
  - name: prompt
    dtype: string
  - name: defects
    dtype: string
  - name: defect_type
    dtype: string
  - name: descriptions
    dtype: string
  splits:
  - name: train
    num_bytes: 84290804.0
    num_examples: 422
  download_size: 84192323
  dataset_size: 84290804.0
configs:
- config_name: default
  data_files:
  - split: train
    path: data/train-*
---

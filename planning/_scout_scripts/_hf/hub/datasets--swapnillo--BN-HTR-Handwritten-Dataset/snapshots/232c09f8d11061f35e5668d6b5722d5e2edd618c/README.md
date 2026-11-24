---
dataset_info:
  features:
  - name: class
    dtype: string
  - name: image
    dtype: image
  - name: text
    dtype: string
  - name: bbox
    list: int32
  - name: image_id
    dtype: string
  - name: line_id
    dtype: string
  splits:
  - name: train
    num_bytes: 5190370531
    num_examples: 138342
  download_size: 5174522348
  dataset_size: 5190370531
configs:
- config_name: default
  data_files:
  - split: train
    path: data/train-*
---

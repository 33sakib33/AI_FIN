---
license:
- cc-by-4.0
language:
- bn
size_categories:
- n<1K
- 1K<n<10K
- 10K<n<100K
task_categories:
- image-to-text
pretty_name: Bengali OCR Synthetic Dataset
tags:
- bengali
- ocr
- deepseek
- synthetic
dataset_info:
  features:
    - name: image
      dtype: image
    - name: text
      dtype: string
  splits:
    - name: train
      num_examples: 27007
    - name: test
      num_examples: 2993
configs:
  - config_name: default
    data_files:
      - split: train
        path: data/train-*.parquet
      - split: test
        path: data/test-*.parquet
---

# Bengali OCR Synthetic Dataset

A high-quality synthetic Bengali OCR dataset for fine-tuning vision-language models like DeepSeek-OCR 2. Generated using 100+ professional Bengali Unicode fonts and 13K+ unique Bengali words with advanced text rendering via FreeType and HarfBuzz.

## Dataset Overview

- **Language**: Bengali (বাংলা)
- **Task**: Optical Character Recognition (OCR)
- **Format**: Conversation-based (vision-language)
- **Total Samples**: 30,000
- **Train**: 27,007 samples
- **Validation**: 2,993 samples

## Dataset Features

- ✨ **Professional Typography**: 100+ diverse Bengali fonts with various styles
- 🎨 **Color Variations**: 16 different text/background combinations
- 📐 **Advanced Rendering**: FreeType + HarfBuzz for proper Bengali complex script shaping
- 📝 **Rich Vocabulary**: 13,218+ unique Bengali words
- 🔤 **Typography Effects**: Optional faux bold and italic effects
- 📏 **Natural Spacing**: Random letter spacing for realism
- 🖼️ **High Quality**: 4x supersampled rendering with LANCZOS downsampling

## Dataset Statistics

| Metric | Value |
|--------|-------|
| Total Samples | 30,000 |
| Training Samples | 27,007 |
| Validation Samples | 2,993 |
| Unique Words | 13,218 |
| Font Families | 440 |
| Color Combinations | 16 |
| Vocab Size | 13234 |
| Rendering Engine | FreeType + HarfBuzz |

## Quick Start

### Load with HuggingFace Datasets

```python
from datasets import load_dataset

# Load training split
dataset = load_dataset("rifathridoy/bengali-ocr-synthetic", split="train")

# Access a sample
sample = dataset[0]
image = sample['image']  # PIL Image object
text = sample['text']    # Bengali text string
```

### Load with HuggingFace from JSON

```python
from datasets import load_dataset

dataset = load_dataset(
    "json",
    data_files={
        "train": "data/train.jsonl",
        "validation": "data/validation.jsonl"
    }
)
```

### Custom Loading

```python
import json
from PIL import Image
from pathlib import Path

def load_samples(split="train"):
    jsonl_file = Path(f"data/{split}.jsonl")
    samples = []
    with open(jsonl_file, encoding="utf-8") as f:
        for line in f:
            data = json.loads(line)
            samples.append(data)
    return samples

samples = load_samples("train")
print(f"Loaded {len(samples)} samples")
```

## Data Format

Each sample follows the conversation format for vision-language models:

```json
{
  "messages": [
    {
      "role": "<|User|>",
      "content": "<image>\nPlease read the Bengali text.",
      "images": ["data/images/000001_NotoSansBengali_Bold_word.png"]
    },
    {
      "role": "<|Assistant|>",
      "content": "Bengali text here"
    }
  ]
}
```

## File Structure

```
output/
├── data/
│   ├── train.jsonl              # Training samples (conversation format)
│   ├── validation.jsonl         # Validation samples
│   └── images/                  # All synthetic images
│       ├── 000001_Font_Style_word.png
│       ├── 000002_Font_Style_word.png
│       └── ...
├── dataset_config.yaml          # OCR model configuration
├── dataset_config.json          # Configuration (JSON format)
├── dataset_info.json            # HuggingFace dataset metadata
├── metadata.json                # Generation metadata
├── DATASET_CARD.md              # Dataset card for HF Hub
└── README.md                    # This file
```

## Generation Details

### Text Rendering

- **Engine**: FreeType 2.13 + HarfBuzz 3.0 (complex script shaping)
- **Supersampling**: 4x for high-quality glyphs
- **Downsampling**: LANCZOS for smooth reduction
- **Padding**: 10 pixels around text
- **Format**: PNG 8-bit grayscale + RGB with colors

### Font Sources

- **Source**: 100+ Bengali Unicode fonts from diverse foundries
- **Families**: Noto Sans Bengali, Kalpurush, Nikosh, and 100+ others
- **Styles**: Regular, Bold, Italic, BoldItalic variants

### Text Sources

- **Primary**: 229 Bengali words from original dataset
- **Secondary**: 12,989 Bengali words extracted from bilingual dictionaries
- **Total**: 13,218 unique words after deduplication

### Augmentations

- **Faux Bold**: Applied with 30% probability, strength 2 pixels
- **Faux Italic**: Applied with 20% probability, shear 0.1
- **Color Combinations**: 16 foreground/background pairs
- **Letter Spacing**: Random (-1 to +4 pixels)

### Train/Test Split

- **Training**: 90% (27,007 samples)
- **Validation**: 10% (2,993 samples)
- **Random Seed**: 42 (reproducible)

## Configuration

The dataset includes `dataset_config.yaml` with:

- Character-to-index mapping (`id2label`)
- Image preprocessing settings (normalization, resizing)
- OCR-specific configuration (max_length=128)
- Generation statistics and metadata

## Usage Examples

### Fine-tuning with Unsloth (Recommended)

```python
from datasets import load_dataset
from unsloth import FastLanguageModel
import torch

# Load dataset
dataset = load_dataset("rifathridoy/bengali-ocr-synthetic")

# Your fine-tuning code here
# See: https://github.com/unslothai/unsloth
```

### With DeepSeek-OCR 2

```python
from datasets import load_dataset
from transformers import AutoModelForVision2Seq, AutoProcessor

model = AutoModelForVision2Seq.from_pretrained("deepseek-ocr-2-3b")
processor = AutoProcessor.from_pretrained("deepseek-ocr-2-3b")

dataset = load_dataset("rifathridoy/bengali-ocr-synthetic", split="train[:100]")

# Fine-tuning code...
```

## License

This dataset is released under the **CC-BY-4.0 License**.

### You are free to:
- Share and distribute the dataset
- Adapt and create derivatives
- Use for commercial purposes

### You must:
- Give appropriate credit
- Link to the license
- Indicate changes made

## Citation

If you use this dataset, please cite:

```bibtex
@dataset{bengali_ocr_synthetic_2026,
  title={Bengali OCR Synthetic Dataset},
  author={Generated with dataset_generator.py},
  year={2026},
  publisher={HuggingFace Hub},
  url={https://huggingface.co/datasets/rifathridoy/bengali-ocr-synthetic},
  license={CC-BY-4.0}
}
```

## Uploading to HuggingFace Hub

```bash
# Install HuggingFace CLI
pip install huggingface-hub

# Create repository
huggingface-cli repo create bengali-ocr-synthetic --type dataset

# Clone and upload
git clone https://huggingface.co/datasets/YOUR_USERNAME/bengali-ocr-synthetic
cd bengali-ocr-synthetic
cp -r ../output/* .
git add .
git commit -m "Initial: Bengali OCR synthetic dataset"
git push

# Or use direct upload
hf upload-large-folder rifathridoy/bengali-ocr-synthetic . --repo-type=dataset
```

## Support

- 🐛 **Issues**: Open an issue on [HuggingFace Hub](https://huggingface.co/datasets/rifathridoy/bengali-ocr-synthetic)
- 💡 **Suggestions**: Contribute improvements via Pull Request
- 📧 **Contact**: See HF Hub repository

## Related Work

- [DeepSeek-OCR 2](https://github.com/deepseek-ai/DeepSeek-OCR)
- [ParsynthOCR](https://huggingface.co/datasets/hezarai/parsynth-ocr-200k) - Persian OCR dataset
- [Unsloth](https://github.com/unslothai/unsloth) - Fast fine-tuning framework

---

**Generated**: 2026-02-24  
**Format**: HuggingFace-compatible with Parquet and JSONL  
**Status**: Ready for fine-tuning

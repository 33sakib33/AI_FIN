---
language:
- en
- bn
license: mit
task_categories:
- text-classification
tags:
- intent-classification
- banking
- customer-support
- chatbot
- finance
size_categories:
- 100K<n<1M
dataset_info:
  features:
  - name: text
    dtype: string
  - name: custom_intent
    dtype: string
  - name: language
    dtype: string
  - name: label
    dtype: int64
  splits:
  - name: train
    num_bytes: 15191964
    num_examples: 114218
  - name: test
    num_bytes: 2776925
    num_examples: 20194
  download_size: 3977001
  dataset_size: 17968889
configs:
- config_name: default
  data_files:
  - split: train
    path: data/train-*
  - split: test
    path: data/test-*
---

# Multilingual Banking Intent Dataset

## Dataset Overview

This dataset is a custom-built multilingual intent classification dataset designed for banking chatbot systems. It supports English, Bangla (Bengali script), and Banglish (Romanized Bengali), with limited code-mixed examples.

The dataset was created for training production-grade multilingual banking intent classifiers with strong out-of-domain fallback detection.

---

## Dataset Size

* Total Samples: 134,412 original samples
* Additional Code-Mixed Samples: 500
* Augmented Training Samples: 114,218
* Test Samples: 20,194

---

## Supported Languages

| Language   | Count  |
| ---------- | ------ |
| English    | 33,657 |
| Bangla     | 33,657 |
| Banglish   | 33,657 |
| Code-Mixed | 500    |

The dataset maintains balanced distribution across the three primary languages.

---

## Task

- Text Classification
- Domain: Banking Intent Classification
- Number of Labels: 14

---

## Label List

```id="z9s8tm"
ACCOUNT_INFO
ATM_SUPPORT
CARD_ISSUE
CARD_MANAGEMENT
CARD_REPLACEMENT
CHECK_BALANCE
EDIT_PERSONAL_DETAILS
FAILED_TRANSFER
FALLBACK
FEES
GREETING
LOST_OR_STOLEN_CARD
MINI_STATEMENT
TRANSFER
```

---

## Dataset Structure

Each row contains:

| Column        | Type   | Description                                        |
| ------------- | ------ | -------------------------------------------------- |
| text          | string | User query                                         |
| custom_intent | string | Intent label                                       |
| language      | string | Language tag (`en`, `bn`, `bn-latn`, `code-mixed`) |

Example:

```
{
  "text": "amar account e koto taka ache",
  "custom_intent": "CHECK_BALANCE",
  "language": "bn-latn"
}
```

---

## Data Generation Methodology

The dataset was constructed using:

* Synthetic generation via large language models
* Manual intent definition and control
* Hard negative sampling
* Adversarial fallback enrichment
* Multilingual translation and normalization
* Stratified splitting
* Weighted balancing

Special attention was given to:

* Avoid keyword leakage
* Prevent cross-intent ambiguity
* Strengthen FALLBACK safety coverage
* Include conversational, short, long, formal, informal, and typo-based queries

---

## Intent Distribution

| Intent        | Distribution   |
| ------------- | ------ |
| FALLBACK                 | 10782 ( 9.44%) |
| CARD_MANAGEMENT          | 10212 ( 8.94%) |
| FAILED_TRANSFER          | 10212 ( 8.94%) |
| ATM_SUPPORT              |  9920 ( 8.69%) |
| FEES                     |  9789 ( 8.57%) |
| MINI_STATEMENT           |  9065 ( 7.94%) |
| CARD_REPLACEMENT         |  7864 ( 6.89%) |
| TRANSFER                 |  7672 ( 6.72%) |
| CARD_ISSUE               |  7402 ( 6.48%) |
| EDIT_PERSONAL_DETAILS    |  7242 ( 6.34%) |
| CHECK_BALANCE            |  6916 ( 6.06%) |
| LOST_OR_STOLEN_CARD      |  6614 ( 5.79%) |
| ACCOUNT_INFO             |  5656 ( 4.95%) |
| GREETING                 |  4872 ( 4.27%) |

The FALLBACK class intentionally has higher representation for production safety.

---

## Intended Use

* Training multilingual banking chatbots
* Intent routing systems
* Financial conversational AI
* Indic language NLP research
* Multilingual text classification benchmarking

---

## Out-of-Scope Use

* Not designed for:

  * Sentiment analysis
  * Named entity recognition
  * Fraud detection
  * General conversational AI
* Not suitable for legal or financial advisory decisions

---

## Strengths

* Balanced multilingual coverage
* Production-oriented fallback handling
* Hard-negative enriched
* Adversarial robustness
* Banking-domain specific

---

## Limitations

* Synthetic data bias may exist
* Code-mixed examples limited compared to core languages
* Does not include multi-turn conversational context
* Performance may vary for extremely short ambiguous queries

---

## Ethical Considerations

* Dataset contains no personal user data
* No real customer information
* Fully synthetic and anonymized
* Designed to minimize unsafe financial action routing

---

## Evaluation Benchmark (Using MuRIL Base)

Model trained on this dataset achieved:

* Accuracy: 99.36%
* F1 Macro: 99.21%
* Strong multilingual generalization
* Robust fallback detection

---

## Citation

If you use this dataset, please cite:

- Author: Pursuit Software - Banking NLP Research
- Year: 2026
- Domain: Multilingual Banking Intent Classification

---

## Dataset Sources

- **Original**: Banking77 dataset (PolyAI) (Some of the intents are ignored in the final dataset)
- **Synthetic + Mulitlingual**: Generated my own new examples for important intents including FALLBACK, GREETING, and underrepresented intents and added to banking77 then translated that into bangla + banglish languages

## Citation

If you use this dataset, please cite:
```bibtex
@dataset{banking_intent_2026,
  title={Banking Intent Classification Dataset},
  author={Abhishek Singh},
  year={2026},
  publisher={Hugging Face},
  url={https://huggingface.co/datasets/learn-abc/banking-intent-dataset}
}
```

## License
This dataset is licensed under the MIT License.

## Contact Me
For any inquiries or support, please reach out to:

* **Author:** [Abhishek Singh](https://github.com/SinghIsWriting/)
* **LinkedIn:** [My LinkedIn Profile](https://www.linkedin.com/in/abhishek-singh-bba2662a9)
* **Portfolio:** [Abhishek Singh Portfolio](https://me.devhome.me/)

---
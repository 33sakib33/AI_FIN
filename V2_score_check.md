# V2 score check (10 Nov 2026)

| # | Claim | Verdict | What the page shows | URL |
|---|---|---|---|---|
| 1 | Global MMLU Lite Bengali (9 models) | CONFIRMED | All nine match exactly (95.75, 95, 94.75, 91, 90.5, 86.5, 83.08, 75, 68) | benchmarklist.com/benchmarks/global_mmlu_lite/ |
| 2 | PaddleOCR-VL-1.5 OmniDocBench v1.5 + size | CONFIRMED | 94.50 / 90.67 / 88.41 / 90.33 / 85.50 / 78.83; 0.9B | arxiv.org/html/2601.21957 |
| 3 | BanSpeech CER/WER, 1,001 clips | CONFIRMED | All 7 rows match; README notes ElevenLabs scribe_v1 may have been removed so exact model unconfirmed; 77 clips x 13 domains | raw.githubusercontent.com/riverbornai/bangla-speech-to-text-benchmark/main/README.md |
| 4 | SraVaani mean WER over 6 Bengali sets | CONFIRMED | 19.8 / 22.7 / 24.7 / 25.0 | arxiv.org/pdf/2608.08235 |
| 5a | RF100-VL AP50 / AP50:95 | CONFIRMED | All 5 rows match. Page does not say "fine-tuned"; calls it fully-supervised | rfdetr.roboflow.com/develop/learn/benchmarks/ |
| 5b | Zero-shot GroundingDINO 15.7, Gemini 2.5 Pro 11.6 | CONFIRMED | 15.7 and 11.6 (Gemini "Class Names Only"; "Instructions Only" = 4.5) | arxiv.org/pdf/2505.20612 |
| 6a | YOLO26 COCO mAP, CPU ONNX, T4 TRT | CONFIRMED | 40.9/48.6/53.1/55.0/57.5; n 38.9, x 525.8 ms; T4 n 1.7, x 11.8 | docs.ultralytics.com/models/yolo26/ |
| 6b | RF-DETR COCO mAP | CONFIRMED | N 48.4, M 54.7, 2XL 60.1 | github.com/roboflow/rf-detr |
| 7 | timm eva02 etc., any >90.06? | CONFIRMED | eva02_large 448 m38m 90.056 (305.08M params); eva02_base 88.678; effnet_b0 ra4 79.364 (256px row; 224px row is 78.568). No row above 90.056 | raw.githubusercontent.com/huggingface/pytorch-image-models/main/results/results-imagenet.csv |
| 8 | LeafNet: DenseNet121 94.27; GPT-4o 85.27; Gemini 78.54 on disease classification | DIFFERENT (DenseNet part) | DenseNet121 fine-tuned: 94.27 is HDC; DC (disease classification) = 94.12. GPT-4o DC All 85.27 and Gemini 2.5 Pro DC All 78.54 are confirmed (zero-shot) | arxiv.org/pdf/2602.13662 |
| 9a | ModernBERT banking77 accuracy | CONFIRMED | 0.9399 | huggingface.co/sukhrobnurali/modernbert-base-banking77 |
| 9b | Oumi Banking77 | CONFIRMED | 88.8 / 82.5 / 81.3 / 78.0 (page says zero-shot for the LLMs) | oumi.ai/blog/building-customer-support-with-a |
| 10a | Motamot | CONFIRMED | BanglaBERT 0.8810; Gemini 1.5 Pro 15-shot 0.9633, zero-shot 0.8608; GPT-3.5 15-shot 0.9400. LLM numbers from a 300-item subset | arxiv.org/html/2407.19528v1 |
| 10b | MUBASE | CONFIRMED | BanglaBERT 69.08; GPT-4 5-shot 60.95; BLOOMZ 62.83 (7.1B zero-shot) | arxiv.org/html/2308.10783v2 |
| 11a | LayoutLMv3 | CONFIRMED | CORD 96.56/97.46; FUNSD 90.29/92.08 | arxiv.org/pdf/2204.08387 |
| 11b | ReceiptBench | CONFIRMED | 0.7950 / 0.7373 / 0.7076 (F1) | arxiv.org/html/2605.22413 |
| 12 | GraDeT-HTR | CONFIRMED | 6.19/14.20; Gemini 2.5 Flash 19.39/32.49 | arxiv.org/html/2509.18081 |
| 13a | EfficientAD | CONFIRMED | AUROC 98.8/99.1; 614 and 269 img/s (averaged over all 32 scenarios, batch 16, RTX A6000, not MVTec-only) | arxiv.org/pdf/2303.14535 |
| 13b | Dinomaly | CONFIRMED | MVTec 99.6, VisA 98.7 | arxiv.org/pdf/2405.14325 |
| 14 | Vectara HHEM hallucination rates | CONFIRMED | 3.3/4.1/4.4/4.8/5.2/7.4/10.6/12.0 | benchmarklist.com/benchmarks/vectara_hhem/ |
| 15a | SWE-bench Pro (benchlm) | CONFIRMED | 93 / 89.9 / 81.3 / 67.7 / 61.7 / 59.6 / 49.5; page says most rows self-reported, ~30% of public split broken | benchlm.ai/benchmarks/swePro |
| 15b | Terminal-Bench 4.1 | CONFIRMED | 65.76 / 63.94 / 60.91 / 41.21 / 35.45. Page says TB 4.1 shown "for reference; we do not rank on it" | benchlm.ai/benchmarks/aaTerminalBench4 |
| 15c | OSWorld-Verified | CONFIRMED | 86.1 / 84.3 / 82.6 / 66.2 (mostly self-reports) | www.benchlm.ai/benchmarks/osWorldVerified |
| 16 | SWE-bench Pro traces means | CONFIRMED with caveat | 33 calls, 2,266,055 input (2.13M cached), 17,239 output. But stats are per-trial (successful trials only), not "per task" | huggingface.co/datasets/Inferact/codex_swebenchpro_traces/blob/main/README.md |
| 17a | Gemma 4 31B RTX PRO 6000 | CONFIRMED | ~380 output tok/s (12-24 concurrency sweep, 14 active requests) | huggingface.co/blog/hexgridcloud/gemma-4-31b-vllm-on-rtx-6000-pro |
| 17b | Qwen3-8B RTX 5060 Ti c64 | CONFIRMED (workload-specific) | Short-prompt API workload: 1797.5 TPS (Table 4/16). The agentic multi-LoRA workload gives only 411 TPS at c64 | arxiv.org/html/2601.09527v1 |
| 17c | Strix Halo | CONFIRMED | Qwen3 30B-A3B Q4_K_M 86.1 t/s; Qwen2.5 32B Q4_K_M 11.3 t/s (tg128, Vulkan) | github.com/visorcraft/strix-halo-llm-perf |
| 17d | L4 ASR | CONFIRMED | Parakeet 238.9x (bf16 batch 8); Whisper large-v3-turbo 41.1x | e2enetworks.com/blog/benchmarking-asr-models-nvidia-l4-parakeet-whisper-nemotron |
| 18 | Token ratio | PARTLY DIFFERENT | 1.56 (GPT-4o, all items) and 4.50 (Qwen2.5-7B) confirmed. 2.11 is the clean-only Tier 1 value only (Tier 2 and 3 are 1.79 each); no overall clean-subset figure exists | arxiv.org/pdf/2608.09046 |

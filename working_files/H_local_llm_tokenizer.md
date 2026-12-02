# H: Local LLM, speed, small models, Bangla token multiplier (collected 10 Nov 2026)

Tags: [fetched] = opened page and saw the number; [snippet] = search snippet only. Nothing estimated. "NF" = NOT FOUND.
WebFetch returns a model-summarised view of each page, so figures are as reported by that summary.

## PART 1 - Open-weight models by memory budget

### 1a. Model facts
| Model | Params (total/active) | Dense/MoE | Context | Modalities in | Licence | Release | AA Index | Headline benchmark | Source | Tag |
|---|---|---|---|---|---|---|---|---|---|---|
| Gemma 4 E2B | 2.3B eff / 5.1B w/ emb | Dense (PLE) | 128k | text, image, video, audio | Apache 2.0 | 2 Apr 2026 | NF | MMLU-Pro 60.0% | https://huggingface.co/blog/gemma4 | fetched |
| Gemma 4 E4B | 4.5B eff / 8B w/ emb | Dense (PLE) | 128k | text, image, video, audio | Apache 2.0 | 2 Apr 2026 | NF | MMLU-Pro 69.4% | same | fetched |
| Gemma 4 12B Unified | 11.95B | Dense | 256K | text, image, audio | Apache 2.0 | NF (post says Apr 2026 family) | NF | MMLU-Pro 77.2% | same | fetched |
| Gemma 4 26B A4B | 26B / 4B | MoE | 256K | text, image, video | Apache 2.0 | 2 Apr 2026 | 31 (reasoning, Apr 2026) | MMLU-Pro 82.6, GPQA-D 82.3, LCB v6 77.1 | HF blog; https://artificialanalysis.ai/articles/sub-32b-open-weights | fetched |
| Gemma 4 31B | 31B | Dense | 256K | text, image, video | Apache 2.0 | 2 Apr 2026 | 39 reasoning / 32 non-reasoning (Apr 2026) | MMLU-Pro 85.2, GPQA-D 84.3, LCB v6 80.0 | same two | fetched |
| Qwen3.5 27B | 27B | Dense | NF | NF | NF | Feb 2026 family (per Unsloth card) | 42 reasoning / 37 non-reasoning (Apr 2026) | NF | AA sub-32B article | fetched |
| Qwen3.5 35B A3B | 35B / 3B | MoE | NF | NF | NF | NF | 37 (Apr 2026) | NF | AA sub-32B article | fetched |
| Qwen3.6 35B A3B | 35B / 3B | MoE | 262,144 native (ext. to 1.01M) | text + image | Apache-2.0 | April 2026 (citation line) | NF | NF | https://huggingface.co/unsloth/Qwen3.6-35B-A3B-GGUF | fetched |
| Qwen3.6 27B | 27B | Dense | NF | NF | NF | NF | NF | NF | (only seen in search results) | snippet |
| Qwen3.8 27B (Xhigh) | 27B | Dense | 256k | NF | NF | NF | 20 (current AA open-weights page, Nov 2026 scale) | NF | https://artificialanalysis.ai/models/open-source | fetched |
| Qwen3.5 397B A17B | 397B / 17B | MoE | NF | NF | NF | NF | 45 (Apr 2026) | NF | AA sub-32B article | fetched |
| Qwen3.5 122B A10B | 122B / 10B | MoE | NF | NF | NF | NF | NF | NF | AA sub-32B article | fetched |
| GLM-4.7-Flash | NF | NF | NF | NF | NF | NF | 30 (Apr 2026) | NF | AA sub-32B article | fetched |
| GLM-5.1 | NF | NF | NF | NF | NF | NF | 51 (Apr 2026) | NF | AA sub-32B article | fetched |
| GLM-5.3 (Max) | 753B / 40B | MoE | 1M | NF | NF | NF | 32 (Nov 2026 scale) | NF | AA open-source page | fetched |
| Kimi K2.5 | NF | NF | NF | NF | NF | NF | 47 (Apr 2026) | NF | AA sub-32B article | fetched |
| Kimi K3.1 Pro | 2.8T / 104B | MoE | 1M | NF | NF | NF | 46 (Nov 2026 scale) | NF | AA open-source page | fetched |
| DeepSeek V4.1 Flash 1017 (Max) | 552B / 16B | MoE | 1M | NF | NF | NF | 33 | NF | AA open-source page | fetched |
| Mistral Large 4 (High) | 1.1T / 52B | MoE | 1M | NF | NF | NF | 26 | NF | AA open-source page | fetched |
| MiMo-V2.6-Pro (Xiaomi) | 1T / 42B | MoE | 1M | NF | NF | NF | 30 | NF | AA open-source page | fetched |
| Nemotron 3.5 Super VL | 120B / 12B | MoE | 1M | vision-language | NF | NF | 14 | NF | AA open-source page | fetched |
| Nemotron Cascade 2 30B A3B | 30B / 3B | MoE | NF | NF | NF | NF | 28 (Apr 2026) | NF | AA sub-32B article | fetched |
| gpt-oss-20B (high) | ~20B | MoE | NF | text | Apache 2.0 | Aug 2025 | ~24 (Apr 2026) | NF | AA sub-32B; HF card | fetched |
| gpt-oss-120B | 117B / 5.1B | MoE | NF on card | text only | Apache 2.0 | paper dated 8 Aug 2025 | NF | NF | https://huggingface.co/openai/gpt-oss-120b | fetched |
| Llama, Phi, Granite, MiniMax M2.x (AA/card data) | NF | | | | | | NF | NF | no card/AA row fetched (MiniMax M2.5 and Llama 3.3 70B appear only in speed tables below) | - |

WARNING: AA Intelligence Index scale appears to have changed between the April 2026 article (GLM-5.1=51) and the Nov 2026 page (GLM-5.3=32, Qwen3.8 27B=20). Do not compare scores across the two dates. The Nov page showed only 10 of 389 open-weights models and no release dates.

### 1b. Memory needed
| Model | Quant | Memory | Source | Tag |
|---|---|---|---|---|
| gpt-oss-20b | MXFP4 | fits 16 GB | https://huggingface.co/openai/gpt-oss-120b | fetched |
| gpt-oss-120b | MXFP4 | fits one 80 GB GPU; 59.02 GiB file | HF card; llama.cpp discussion 16578 | fetched |
| Qwen3.6-35B-A3B | UD-Q4_K_M 22.1 GB; Q8_0 36.9 GB; BF16 69.4 GB; UD-IQ3_S 13.7 GB; UD-Q2_K_XL 12.3 GB | file sizes (weights only, no KV cache) | https://huggingface.co/unsloth/Qwen3.6-35B-A3B-GGUF | fetched |
| Qwen3.5 27B, Gemma 4 31B | BF16 | fit one H100 80 GB | AA sub-32B article | fetched |
| Qwen3 8B | Q4_K_M | 5.2 GB Ollama download; 6.8 GB incl. overhead (page formula) | https://llmhardware.io/guides/best-llms-to-run-locally (updated 3 Nov 2026) | fetched |
| Qwen3 14B / 32B | Q4_K_M | 10.4 / 21.2 GB (page formula params*0.6+2) | same | fetched |
| Llama 3.3 70B | Q4_K_M | 44 GB (page formula) | same | fetched |
| Holo4-27B / Holo4-35B-A3B | Q4_K_M | 16.88 GB file / 21.30 GB file | same | fetched |

### 1c. Tier table (what I could support; blanks = NF)
| Budget | Candidates with supporting evidence | Evidence |
|---|---|---|
| 8 GB | Qwen3 8B Q4_K_M (5.2 GB); Gemma 4 E4B (size NF) | llmhardware page; HF Gemma 4 blog |
| 16 GB | gpt-oss-20B MXFP4 (fits 16 GB); Qwen3 14B | HF card; llmhardware |
| 24 GB | Qwen3.6-35B-A3B UD-Q4_K_M 22.1 GB (tight with KV cache); Qwen3 32B Q4 ~21 GB | Unsloth card; llmhardware |
| 32 GB | Qwen3.6-35B-A3B Q5/Q6 (26.5/29.3 GB); Gemma 4 31B quantised (size NF) | Unsloth card |
| 48 GB | Llama 3.3 70B Q4_K_M ~44 GB (older model). Newer 70B-class: NF | llmhardware |
| 96 GB | gpt-oss-120b MXFP4 (59 GiB); Qwen3.6-35B BF16 (69.4 GB); Gemma 4 31B / Qwen3.5 27B BF16 (fit 80 GB) | cards above |
| 128 GB | NF for a verified sized list. Seen running: GLM-4.5-Air 106B Q4_K (DGX Spark), MiniMax M2.5 Q3_K_M (Strix Halo) | speed tables below |
| 192 GB | NF (2x RTX PRO 6000 runs Qwen3.6 27B BF16, see Part 2) | bittide link |

## PART 2 - Local speed

### 2a. Single-stream (llama.cpp unless noted). pp = prompt processing t/s, tg = generation t/s
| Hardware | Model | Quant | Software | pp | tg | Source (date) | Tag |
|---|---|---|---|---|---|---|---|
| RTX 5060 Ti 16GB | Qwen3 8B | Q4_K | llama.cpp (not stated on page) | 2,965 @4k; 1,448 @16k; 915 @32k | 69.2 @4k; 51.4 @16k; 38.9 @32k | https://www.hardware-corner.net/gpu-llm-benchmarks/rtx-5060-ti-16gb/ (Mar 2026) | fetched |
| RTX 5060 Ti 16GB | Qwen3 14B | Q4_K | same | 1,743 @4k; 943 @16k | 41.1 @4k; 32.9 @16k | same | fetched |
| RTX 5060 Ti 16GB | gpt-oss 20B | MXFP4 | same | 3,585 @4k; 2,753 @16k; 685 @128k | 92.1 @4k; 82.4 @16k; 43.8 @128k | same | fetched |
| RTX 5070 Ti | Qwen3 8B / 14B / gpt-oss 20B | Q4_K_XL | llama-bench CUDA 12.8 | pp NF in my fetch | 87.5 / 58.0 / 133.1 @16K ctx | https://www.hardware-corner.net/gpu-ranking-local-llm/ (Nov-Dec 2025) | fetched |
| RTX 5080 | Qwen3 8B / 14B / gpt-oss 20B | Q4_K_XL | same | NF | 94.1 / 64.0 / 140.5 @16K | same | fetched |
| RTX 5090 32GB | Qwen3 8B / 14B / 30B / 32B / gpt-oss 20B | Q4_K_XL | same | NF | 145.3 / 102.7 / 141.6 / 50.9 / 249.2 @16K | same | fetched |
| RTX PRO 6000 (1 card) | Qwen3 8B / 14B / 30B / 32B / gpt-oss 20B | Q4_K_XL | same | NF | 140.6 / 96.9 / 139.8 / 45.7 / 237.9 @16K | same | fetched |
| RTX PRO 6000 (1 card) | Llama 70B / gpt-oss 120B / GLM 4.5 Air 106B / Mistral Large 123B | Q4_K_XL | same | NF | 28.2 / 182.2 / 82.9 / 17.7 @16K; gpt-oss 120B 99.8 @131K | same | fetched |
| RTX 5090 | Llama 3.1 8B | NF | Ollama | NF | ~264 | https://vrlatech.com/gpu-benchmark-ai-llm-2026/ | fetched |
| RTX PRO 6000 | Llama 3.1 8B | NF | Ollama | NF | ~227 | same | fetched |
| DGX Spark | gpt-oss 120B | MXFP4 | llama.cpp b6922, Nov 2025 | 1,956 (pp2048, d0); 1,027 @d32k | 60.6 (d0); 40.6 @d32k | https://github.com/ggml-org/llama.cpp/discussions/16578 | fetched |
| DGX Spark | gpt-oss 20B | MXFP4 | llama.cpp | 3,622 | 58.97 | https://www.hardware-corner.net/first-dgx-spark-llm-benchmarks/ (Oct 2025) | fetched |
| DGX Spark | gpt-oss 120B | MXFP4 | llama.cpp | 1,723 | 38.55 | same | fetched |
| DGX Spark | Qwen3 30B-A3B | Q8_0 | llama.cpp | 2,916 | 47.08 | same | fetched |
| DGX Spark | GLM-4.5 Air 106B-A12B | Q4_K | llama.cpp | 817 | 18.45 | same | fetched |
| DGX Spark | gpt-oss-120B | Ollama Q4 / vLLM 4-bit | Ollama / vLLM | prefill ~6,000 flat to ~27k (all stacks, not per stack) | 42.1 / 60.7 | https://forums.developer.nvidia.com/t/measured-inference-benchmarks-on-a-single-dgx-spark-same-harness-across-ollama-llama-cpp-and-vllm-notes-data-published/379766 (10 Aug 2026) | fetched |
| DGX Spark | Gemma-4-26B-A4B | Ollama Q4_K_M / vLLM NVFP4 (+MTP) | same | - | 49.6 / 54.9 (30.3 vLLM no MTP) | same | fetched |
| DGX Spark | Qwen3-30B-A3B | Ollama Q4 / vLLM 4-bit | same | - | 85.2 / 77.1 | same | fetched |
| Ryzen AI Max+ 395 | Qwen3 30B-A3B | Q4_K_M | llama.cpp Vulkan | 1,142 (pp512) | 86.1 (tg128) | https://github.com/visorcraft/strix-halo-llm-perf (undated) | fetched |
| Ryzen AI Max+ 395 | Llama 3.2 3B / Qwen2.5 14B / Qwen2.5 32B / Llama 3.1 70B | Q8_0 / Q4_K_M | llama.cpp | 2,248 / 600 / 242 / 81.6 | 60.9 / 24.5 / 11.3 / 5.1 | same | fetched |
| Ryzen AI Max+ 395 | GPT-OSS 120B (llama-server) | Q4_K_M (as listed) | llama.cpp | 120 | 53.4 | same (conflicts with next row's pp) | fetched |
| Strix Halo | gpt-oss 120B | MXFP4 | NF | 339.9 | 34.1 | hardware-corner first-dgx-spark article | fetched |
| Ryzen AI Max+ 395 | MiniMax M2.5 | Q3_K_M | Vulkan | 156 | 32.8 | visorcraft | fetched |
| Ryzen AI Max+ 395 | Qwen3-235B-A22B | Q3_K_M | llama.cpp | 101 | 17.2 | visorcraft | fetched |
| Mac mini M4 (10-core GPU; page does not say "mini") | Llama 7B | Q4_0 / F16 | llama.cpp Metal | 221 / 230 | 24.1 / 7.43 | https://github.com/ggml-org/llama.cpp/discussions/4167 | fetched |
| M4 Max 32 / 40-core GPU | Llama 7B | Q4_0 | llama.cpp Metal | 714 / 886 | 70.0 / 83.1 | same | fetched |
| M3 Ultra 60 / 80-core | Llama 7B | Q4_0 | llama.cpp Metal | 1,073 / 1,471 | 88.4 / 92.1 | same | fetched |
| M4 Max Mac Studio 64GB | Llama 3.2 8B / Qwen3 14B / Qwen3 32B / Llama 3.3 70B | Q4 | MLX | NF | ~90-100 / 55-65 / 30-40 / 15-18 (community-reported ranges, not measured by the site) | https://insiderllm.com/guides/m4-max-ultra-local-llms-apple-silicon/ | fetched |
| M3 Ultra 96GB | Llama 3.3 70B / Qwen3.6-35B-A3B | Q4 | MLX | NF | ~25-30 / ~40-55 (community-reported) | same | fetched |
| M4 Max vs GB10 vs Strix Halo | Qwen3.6-35B-A3B, Gemma 4 12B, gpt-oss-120b | Unsloth 4-bit | llama.cpp Metal (llama-benchy), 30 Jul 2026 | relative only | M4 Max: +25% (Qwen3.6-35B), 1.8x GB10 / 2.26x Strix (Gemma 4 12B), ~1.5x GB10 / ~1.6x Strix (gpt-oss-120b). Absolute numbers are in charts, NF | https://www.tomshardware.com/desktops/exploring-apple-silicons-local-ai-performance-with-the-mac-studio-and-m4-max-m4-max-beats-gb10-and-strix-halo-in-decode-throughput-but-memory-bandwidth-isnt-everything/2 | fetched |

### 2b. Batched / concurrent throughput (vLLM unless noted). Output tok/s unless noted
| Hardware | Model | Quant | Concurrency / setup | Throughput | Source (date) | Tag |
|---|---|---|---|---|---|---|
| RTX 5090 x1 | Qwen3-Coder-30B-A3B | AWQ 4-bit | 400 conc, 1k in/1k out, 1200 req | 4,570 | https://www.cloudrift.ai/blog/benchmarking-rtx-gpus-for-llm-inference (9 Oct 2025) | fetched |
| RTX 5090 x4 | Qwen3-Coder-30B-A3B | AWQ | same | 12,744 | same | fetched |
| RTX 5090 x2 | Llama 3.3 70B | AWQ-INT4 | same | 1,230 | same | fetched |
| RTX 5090 x4 | GLM-4.5-Air | AWQ | same | 4,622 | same | fetched |
| RTX PRO 6000 x1 | Qwen3-Coder-30B-A3B | AWQ | same | 8,425 | same | fetched |
| RTX PRO 6000 x1 | Llama 3.3 70B | AWQ-INT4 | same | 1,031 | same | fetched |
| RTX PRO 6000 x1 | GLM-4.5-Air | AWQ | same | 3,169 | same | fetched |
| RTX PRO 6000 x1 | Gemma-4 31B | FP8 | conc 12-24, ShareGPT, vLLM 0.20 | total avg 823 / max 1,168; output avg 380 / max 548; prompt avg 444 / max 708 | https://huggingface.co/blog/hexgridcloud/gemma-4-31b-vllm-on-rtx-6000-pro (29 Jun 2026) | fetched |
| RTX PRO 6000 x2 | Qwen 3.6 27B | BF16 | conc 64, no MTP / MTP=2 | 1,600 / 1,800 gen tok/s | https://bittide.aicompass.dev/article/49db488a-d566-4b94-864c-b6ee39e2b076?locale=en (2026, date NF; TP NF) | fetched |
| RTX PRO 6000 x2 | Qwen 3.6 35B | BF16 | conc 64 / 128 | 2,700 / 3,500 gen; ~30,000 prompt tok/s at conc 128 | same | fetched |
| RTX 5060 Ti 16GB | Qwen3-8B | NVFP4 | conc 8 / 64 (peak) | 115 (RAG-8k) / 1,798 (API c64) / 2,114 peak | https://arxiv.org/html/2601.09527v1 (vLLM 0.12) | fetched |
| RTX 5070 Ti | Qwen3-8B | NVFP4 | same | 211 / 2,899 / 3,554 | same | fetched |
| RTX 5090 x1 | Qwen3-8B | NVFP4 | same (BF16 260, W4A16 314, NVFP4 411 at c8) | 411 / 4,678 / 6,894 | same | fetched |
| RTX 5090 x2 | Qwen3-8B | NVFP4 | same | 530 / 4,466 / 7,438 | same | fetched |
| RTX 5090 x1 | GPT-OSS-20B | MXFP4 | 8k / 16k / 32k prompts | 319-424 / 203 / 100 | same | fetched |
| RTX 5060 Ti | GPT-OSS-20B | MXFP4 | 256-token API prompts | 488 | same | fetched |
| DGX Spark | qwen3-coder-next / Gemma-4-26B-A4B / GPT-OSS-120B / Qwen3-30B-A3B | vLLM 4-bit/NVFP4 | 8 concurrent (aggregate; run-to-run +/-30%) | 289.0 / 303.6 / 116-153 / 313.4 | NVIDIA forum post above (10 Aug 2026) | fetched |
| DGX Spark | same, Ollama | Q4 | 8 concurrent | 60.4 / 51.9 / 42.5 / 87.5 (Ollama does not batch) | same | fetched |

Prefill derived by me (not in the source): the arXiv paper reports TTFT only; 8k prompt at c8 implies roughly 850 (5060 Ti), 1,570 (5070 Ti), 18,200 (5090) tok/s. Treat as rough, queueing included.

Part 2 gaps: NF for 5070 Ti/5080 prompt-processing numbers, 5090 32B+ and 70B llama.cpp, 2x PRO 6000 with 70B or 100B+ MoE, Mac mini M4 with 4B/8B models in a current model family, M3 Ultra / M4 Max absolute numbers for 100B+ MoE, any LocalScore/Puget data (not reached).

## PART 3 - Small non-LLM models
| Model | Task | Hardware | Software/precision | Throughput | Source | Tag |
|---|---|---|---|---|---|---|
| BERT-base seq128 | batch inference | RTX 3090 | TensorRT FP16, bs=32 | 1,749 samples/s (bs1: 476; seq32 bs32: 3,404; seq512 bs32: 249) | https://arxiv.org/pdf/2603.28708 | fetched |
| BERT-base seq128 bs16 | | RTX 3090 | ONNX Runtime GPU FP32 | ~584 samples/s (derived by tool from 27.4 ms) | same | fetched |
| BERT-base seq128 | | A100 | TensorRT FP16 | ~4,863 at bs32 (derived from 6.58 ms) | same | fetched |
| ModernBERT-base vs DeBERTa-v3-base | inference | RTX 4090 | NF | "twice as fast" (up to 4x on mixed lengths); absolute tok/s only in an image: NF | https://huggingface.co/blog/modernbert | fetched |
| bge-m3 512-token passages | embedding | RTX A5000 / A6000 / 6000 Ada / L40S / H100 SXM / H200 | TEI 1.9 | ~190 / 265 / 275 / 277 / 1,240 / 1,345 texts/s | https://www.runpod.io/blog/gpu-embedding-workloads-benchmark (updated 14 Sep 2026) | fetched |
| MiniLM-L6-v2 | embedding | RTX 2000 Ada | TEI | ~650,000 tokens/s | same | fetched |
| bge-m3 bulk | embedding | Ada-tier serverless | NF | 33,000-42,000 input tok/s | same | fetched |
| OPUS-MT / WMT14 Transformer (NOT NLLB) | translation en-de | A10G GPU | CTranslate2 3.6.0 float16 | 9,297 / 10,991 tokens/s; int8 7,522 / 8,567 | https://github.com/OpenNMT/CTranslate2/ | fetched |
| same | | 4-thread Xeon 8275CL (c5.2xlarge) | CTranslate2 int8 | 696 (OPUS-MT) / 860 (WMT14) tokens/s | same | fetched |
| NLLB-200 600M / 3.3B | translation | any | CTranslate2 | NF (HF conversions exist, no benchmark found) | search results only | - |
| bge-small, DeBERTa, ModernBERT absolute, CPU ONNX sentences/s | | | | NF | | - |

## PART 4 - Bengali token multiplier
### 4a. Verified: arXiv 2608.09046 (https://arxiv.org/pdf/2608.09046, fetched)
| Tokenizer | Bengali token fertility ratio vs English = 1.00 | Notes |
|---|---|---|
| GPT-4o (o200k_base) | 1.56 +/- 0.41 (all 120 items) | Matches the reported 1.56x |
| GPT-4o, clean-Bengali subset (n=62, >=75% Bengali script) | 2.11 +/- 0.57 (Tier 1), 1.79 (Tier 2), 1.79 (Tier 3) | Reported "1.8-2.1x" confirmed. All-item tiers: 1.65 / 1.55 / 1.50 |
| Qwen2.5-7B | 4.50 +/- 1.46 | Confirmed |
| Mistral-7B-v0.1 | 4.44 +/- 1.45 | Confirmed. This is the OLD Mistral tokenizer, not Tekken. |
Paper has NO Llama, Gemma, Claude, DeepSeek figures. Only GPT-4o has the clean/mixed sensitivity analysis. The sample is mixed code-switched text, so 1.56x is biased low versus pure Bengali.

### 4b. Other sources
| Source | Finding | Tag |
|---|---|---|
| TituLLMs, arXiv 2502.11187 (https://arxiv.org/html/2502.11187v1) | Bangla tokens per word on Llama-3.2 tokenizer: 7.84; extended +32K vocab 2.13; +48K 1.90; +64K 1.79; +80K 1.74; +96K 1.70. No English baseline, no GPT/Gemma | fetched |
| Script Fragmentation, arXiv 2507.23248 | Bengali 2-7 tokens per word, English lowest; exact per-tokenizer values only in figures | fetched |
| Petrov et al. 2305.15425 | up to 15x length difference across languages; no Bengali number on abstract page | fetched |
| Ahia et al. 2023 (via liner.com review) | non-Latin Indic languages up to ~5x cost vs English; no Bengali-specific number | fetched (secondary summary) |
| arXiv 2607.24276 "Tokenizer Tax" Indian languages (https://tldr.takara.ai/p/2607.24276) | cl100k_base average 8.0x vs English across 14 Indian languages (Malayalam 13.0x); XLM-R and o200k_base cut it 73%. Bengali figure not in abstract view | fetched |
| Token Tax arXiv 2509.05486 | no Bengali | fetched |
| Claude Opus 4.7 tokenizer (https://simonwillison.net/2026/Apr/20/claude-token-counts/) | Anthropic: new tokenizer, "same input can map to more tokens, roughly 1.0-1.35x depending on content type". Willison measured 1.46x on an English system prompt (7,335 vs 5,039). Bengali-specific Claude figure: NF | fetched |
| Gemini/Gemma SentencePiece, Llama 3/4, Tekken, DeepSeek, GPT-5 tokenizers: Bengali multiplier | NF | - |
| English tokens per word baseline | NF in any fetched source (not stated) | - |

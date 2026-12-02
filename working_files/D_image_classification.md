# D. Image classification: local models vs API (data collected 10 Nov 2026)

Tags: [fetched] = number seen on an opened page (WebFetch returns a model-summarised view of the page, so treat as "seen via fetch tool"); [snippet] = only in a search snippet. NOT FOUND = not obtained. Nothing estimated from memory.

CAVEAT on speeds: the timm benchmark CSV below was fetched from a URL I constructed (filename `benchmark-infer-amp-nhwc-pt240-cu124-rtx4090.csv`). The tool returned data but did NOT confirm the GPU or precision, so the "RTX 4090, AMP, channels-last" label is inferred from the filename and is unverified. Verify before citing.

## Part 1. ImageNet-1k, local trained models (timm)

Accuracy source: https://raw.githubusercontent.com/huggingface/pytorch-image-models/main/results/results-imagenet.csv [fetched; first 100k of 123k chars read; no date in file]
Speed/GMACs source: https://raw.githubusercontent.com/huggingface/pytorch-image-models/main/results/benchmark-infer-amp-nhwc-pt240-cu124-rtx4090.csv [fetched; GPU unverified, see caveat]. Throughput is img/s at the stated inference size, batch size not stated. GMACs = multiply-accumulates (GFLOPs ~ 2x).

| Model (timm weights tag) | Top-1 % | Input px | Params M | GMACs | img/s (GPU, unverified) | >=90%? |
|---|---|---|---|---|---|---|
| mobilenetv3_large_100 (accuracy row not in visible part of CSV) | NOT FOUND | 224 | 5.48 | 0.23 | 16,892 | no data |
| mobilenetv4_conv_large.e500_r256_in1k | 81.864 | 256 | 32.59 | 2.86 | 6,068 | no |
| mobilenetv4_conv_large.e600_r384_in1k | 83.418 | 384 (CSV lists acc under size 448) | 32.59 | 6.43 (384) | 2,634 (384) | no |
| efficientnet_b0.ra4_e3600_r224_in1k | 79.364 | 256 | 5.29 | 0.52 | 7,334 | no |
| tf_efficientnet_b7.ns_jft_in1k | 86.850 | 600 | 66.35 | 38.33 | 189 | no |
| tf_efficientnetv2_s.in21k_ft_in1k | 84.332 | 384 | 21.46 | 8.44 | 1,652 | no |
| resnet50.a1_in1k (modern timm recipe) | 80.382 (224) / 81.240 (288) | 224 / 288 | 25.56 | 4.11 / 6.80 | 5,088 / 3,002 | no |
| convnext_tiny.fb_in1k | 82.066 | 224 | 28.59 | 4.47 | 4,845 | no |
| convnext_tiny.in12k_ft_in1k_384 | 85.154 | 384 | 28.59 | 13.14 | 1,663 | no |
| convnext_base.fb_in22k_ft_in1k_384 | 86.826 | 384 | 88.59 | 45.21 | 720 | no |
| convnext_base.fb_in1k | 83.838 | 224 | 88.59 | 15.38 | 2,096 | no |
| convnextv2_huge.fcmae_ft_in22k_in1k_512 | 88.860 | 512 | 660.29 | not seen (115 at 224, 338 at 384) | 275 (224), 94 (384) | no |
| convnextv2_large.fcmae_ft_in22k_in1k_384 | 88.180 | 384 | 197.96 | n/a | n/a | no |
| vit_base_patch16_224.augreg2_in21k_ft_in1k | 85.108 | 224 | 86.57 | 17.58 | 2,843 | no |
| deit3_base_patch16_384.fb_in22k_ft_in1k | 86.742 | 384 | 86.88 | n/a | n/a | no |
| deit3_base_patch16_224.fb_in22k_ft_in1k | 85.728 | 224 | 86.59 | 17.58 | 2,617 | no |
| vit_large_patch16_224 (speed only) | n/a | 224 | 304.33 | 61.60 | 904 | n/a |
| eva02_small_patch14_336.mim_in22k_ft_in1k | 85.770 | 336 | 22.13 | 15.48 | 1,427 | no |
| eva02_base_patch14_448.mim_in22k_ft_in22k_in1k | 88.678 | 448 | 87.12 | 107.11 | 314 | no |
| eva02_large_patch14_448.mim_in22k_ft_in1k | 89.634 | 448 | 305.08 | 362.33 | 103 | no |
| eva02_large_patch14_448.mim_in22k_ft_in22k_in1k | 89.956 | 448 | 305.08 | 362.33 | 103 | no (89.96) |
| **eva02_large_patch14_448.mim_m38m_ft_in22k_in1k** | **90.056** | 448 | 305.08 | 362.33 | 103 | **YES (only one in top 40)** |
| eva_giant_patch14_560.m30m_ft_in22k_in1k | 89.790 | 560 | 1014.45 | n/a | n/a | no |
| vit_so400m_patch14_siglip_378.webli_ft_in1k (SigLIP v1) | 89.410 | 378 | 429.38 | n/a | n/a | no |
| tf_efficientnet_l2.ns_jft_in1k | 88.360 | 800 | 480.31 | n/a | n/a | no |
| maxvit_xlarge_tf_512.in21k_ft_in1k | 88.540 | 512 | 475.77 | n/a | n/a | no |

Findings, Part 1:
- In the timm results top 40, exactly one entry passes 90% top-1 on ImageNet-1k val: EVA02-L/14 448 (m38m pretraining), 90.056%, 305M params, ~362 GMACs, ~103 img/s (inference size 448). Next best 89.956% (same arch). The 90% club is a 300M-param, 448px model: roughly 360 GMACs per image.
- Sub-100M models top out around 88.7% (EVA02-B 448, 87M params, 107 GMACs). Under 30M params: EVA02-S 85.8%, EfficientNetV2-S 84.3%, ConvNeXt-T (in12k) 85.2%.
- timm rows for SigLIP 2 fine-tuned-on-IN1k, DINOv2, DINOv3: not present in the visible 100k chars; NOT FOUND in this file. Rows 100k-123k chars were not read. CPU latency CSVs not read (NOT FOUND).
- Caveat: "ImageNet-1k val" top-1 from timm includes models pretrained on IN-22k/12k/JFT/LAION/WebLI, not IN-1k-only training.

### DINOv2 / DINOv3 (frozen backbone + linear probe)
| Model | IN-1k linear top-1 % | Params | Source |
|---|---|---|---|
| DINOv2 ViT-S/14 | 81.1 | ~21M (not in source; not stated) | https://arxiv.org/pdf/2304.07193 [fetched] |
| DINOv2 ViT-B/14 | 84.5 | not stated | same |
| DINOv2 ViT-L/14 | 86.3 | not stated | same |
| DINOv2 ViT-g/14 | 86.5 | 1.1B (per DINOv3 paper Table 2) | same; https://arxiv.org/html/2508.10104v1 [fetched] |
| OpenCLIP ViT-G/14 (for reference) | 86.2 | not stated | DINOv2 paper |
| DINOv3 ViT-7B teacher | final IN-1k linear top-1 NOT FOUND (only ablation-run numbers 87.2-88.2 seen in paper, at 200k-iteration, not final) | 6.7B (6,716M) | arXiv 2508.10104 [fetched]; HF card [fetched] |
| DINOv3 distilled ViT-S/S+/B/L/H+ | IN-ReaL (different metric, ReaL relabelled): 87.0 / 88.0 / 89.3 / 90.2 / 90.3; 7B: 90.4 | 21M / 29M / 86M / 300M / 840M / 6,716M | https://huggingface.co/facebook/dinov3-vitl16-pretrain-lvd1689m [fetched] |
| DINOv3 ConvNeXt T/S/B/L (IN-ReaL, 256px / 512px) | T 86.6/87.7, S 87.9/88.7, B 88.5/89.2, L 88.9/89.4 | 29M / 50M / 89M / 198M | same HF card [fetched] |

- IN-ReaL >= 90%: DINOv3 ViT-L/16 (90.2), H+ (90.3), 7B (90.4). Not the same as standard top-1; do not mix into top-1 tables.
- SigLIP 2 fine-tuned-on-IN1k top-1: NOT FOUND (SigLIP 2 paper reports zero-shot and transfer; see Part 3).

## Part 2. Fine-tuned / probed on narrow datasets

### 2a. Standard transfer benchmarks
| Dataset | Model | Method | Acc % | Source |
|---|---|---|---|---|
| CIFAR-10 | DINOv2 ViT-S/B/L/g | frozen linear | 97.7 / 98.7 / 99.3 / 99.5 | https://arxiv.org/pdf/2304.07193 [fetched] |
| CIFAR-100 | DINOv2 ViT-S/B/L/g | frozen linear | 87.5 / 91.3 / 93.4 / 94.4 | same |
| Oxford Pets | DINOv2 ViT-S/B/L/g | frozen linear | 95.1 / 96.2 / 96.6 / 96.7 | same |
| Flowers-102 | DINOv2 ViT-S/B/L/g | frozen linear | 99.6 / 99.6 / 99.7 / 99.7 | same |
| Food-101 | DINOv2 ViT-S/B/L/g | frozen linear | 89.1 / 92.8 / 94.3 / 94.7 | same |
| Stanford Cars | DINOv2 ViT-S/B/L/g | frozen linear | 81.6 / 88.2 / 90.1 / 91.4 | same |
| CIFAR-10 / 100 / Pets / Food / Flowers | OpenCLIP ViT-G/14 | frozen linear | 98.7 / 91.0 / 95.7 / 94.5 / 99.5 | same |
| CIFAR-10 / 100 / Pets / Food / Flowers | ViT-B/16 (adapter paper) head-only | linear probe | 94.8 / 81.5 / 93.3 / 84.3 / 98.71 | https://arxiv.org/pdf/2603.14706 [fetched] (low-confidence 2026 paper; its full-fine-tune numbers look weak, e.g. Pets 86.6, so I do not rely on them) |
| same | ViT-B/16 AdapterTune | adapters | 98.9 / 91.2 / 94.3 / 90.9 / 99.43 | same |
| same | ViT-S/16 (21-22M class) AdapterTune | adapters | 97.5 / 84.9 / 93.5 / 85.0 / 94.43 | same |
| EuroSAT | any | any | NOT FOUND (search results listed EuroSAT papers but I did not open a page with a number) | |

Reach >=90%: CIFAR-10 (all sizes incl. DINOv2-S 21M-class at 97.7), CIFAR-100 (DINOv2 B and up at 91.3+; ViT-B adapter 91.2), Pets (all), Flowers-102 (all), Food-101 (DINOv2 B and up, 92.8+; ViT-B adapter 90.9). Stanford Cars: DINOv2-L/g (90.1, 91.4).

### 2b. Bangladesh-relevant
| Task / dataset | Model | Size | Acc % | Source / note |
|---|---|---|---|---|
| Rice leaf disease, RiceLeafBD (1,555 field images, 4 classes) | EfficientNet-V2 | params not reported | 91.5 (text) / "90%" (conclusion) | https://arxiv.org/html/2501.08912v1 [fetched] |
| same | MobileNet-V2 | not reported | 89.75 | same |
| same | InceptionNet-V2 | n/r | 85 | same |
| Rice leaf, MobileNetV3-L vs EfficientNet-B0 comparison | | | NOT FOUND (title seen only, https://jurnal.polibatam.ac.id/index.php/JAIC/article/view/12033 [snippet]) | |
| PlantVillage (apple, corn leaves) | fine-tuned ResNet-50 | 25.6M | 96.88 | https://arxiv.org/abs/2504.20419 [fetched] |
| same | fine-tuned GPT-4o | API | 98.12 (apple) | same; zero-shot GPT-4o "significantly worse", number not in abstract |
| LeafNet (186k imgs, 22 crops, 62 diseases) | DenseNet121 fine-tuned | ~8M (not in source) | 94.27 (best vision-only) | https://arxiv.org/pdf/2602.13662.pdf [fetched] |
| Bangla handwritten, BanglaLekha-Isolated (84 classes) | AKHCRNet custom CNN (32x32 gray) | params not reported | 96.80 val | https://arxiv.org/pdf/2008.12995v3 [fetched] |
| same | Ensemble CNN (Saha & Saha) | n/r | 97.21 | same, as cited |
| same | ResNet-50 transfer (Chatterjee et al.) | 25.6M | 96.12 | same, as cited |
| same | Modified ResNet-18 (Alif et al.) | ~11M (not in source) | 95.10 | same, as cited |
| Bangla digits, NumtaDB | EfficientNetB0 | ~11M trainable | 96 test | https://arxiv.org/pdf/2209.13005 [fetched]; paper's dataset size is inconsistent (17k vs 85k) |
| same | ResNet-50 | >23M | 94 | same |
| same | InceptionV3 | n/s | 88 | same |
| Bangla digits (numerals) | custom CNN (Chowdhury et al.) | n/s | 98.42 numerals; 91.13 chars | cited inside AKHCRNet paper |
| Ekush, CMATERdb | | | NOT FOUND | |
| Fabric defect | Light-FDD (YOLOv8n-based) | 5.5 MB, 6.1 GFLOPs, 139.5 FPS | mAP50 0.848 (detection, not classification) | https://peerj.com/articles/cs-3136 [fetched]; classification-only fabric/garment accuracy: NOT FOUND |
| Chest X-ray pneumonia (Kermany, 5,856 images) | LightPneumoNet | 388k params, 1.48 MB | acc 94.2, recall 99 | https://arxiv.org/pdf/2510.11232 [fetched] |
| same | ResNet152V2 etc. (cited) | 84M | recall 99.43 | same, as cited |
| Diabetic retinopathy, skin lesion (ISIC) | | | NOT FOUND (search results only, not opened) | |

Reach >=90%: rice leaf (EfficientNet-V2 91.5, 4 classes), PlantVillage, LeafNet 94.3, BanglaLekha 84-class (96-97), NumtaDB (96), chest X-ray pneumonia (94.2 acc). Note: small, single-split, often within-dataset results; rice-in-the-field dataset sits at about 90%, not the 99% typical of lab-image PlantVillage.

## Part 3. Zero-shot open models (ImageNet-1k val top-1)

| Model | Res | Zero-shot top-1 % | Params | Source |
|---|---|---|---|---|
| OpenAI CLIP ViT-L/14 | 224 | 75.5 (codesota aggregator) | ~304M vision tower (not in source) | https://www.codesota.com/benchmark/imagenet-zero-shot [fetched; aggregator, API snapshot 2026-04-20] |
| OpenAI CLIP ViT-B/32 | | NOT FOUND | | |
| OpenCLIP B/16 | 224 | 70.2 | n/s | https://arxiv.org/html/2502.14786v1 [fetched] |
| OpenCLIP L/14 | 224 | 74.0 | n/s | same |
| OpenCLIP ViT-G/14 | | 80.1 | n/s | codesota [fetched] |
| EVA-CLIP B/16 / L/14 | 224 | 74.7 / 79.8 | n/s | SigLIP 2 paper [fetched] |
| EVA-CLIP-18B | | 83.8 | 18B (name only) | codesota [fetched] |
| DFN B/16 / L/14 / H/14 | 224 | 76.2 / 82.2 / 83.4 | n/s | SigLIP 2 paper [fetched] |
| SigLIP B/16 | 224 / 512 | 76.2 / 79.2 | | SigLIP 2 paper [fetched] |
| SigLIP L/16 | 256 / 384 | 80.5 / 82.1 | | same |
| SigLIP So400m/14 | 224 / 384 | 82.2 / 83.2 | | same |
| SigLIP 2 B/16 | 224 / 256 / 384 / 512 | 78.2 / 79.1 / 80.6 / 81.2 | 86M | same |
| SigLIP 2 L/16 | 256 / 384 / 512 | 82.5 / 83.1 / 83.5 | 303M | same |
| SigLIP 2 So400m/14 | 224 / 384 | 83.2 / 84.1 | 400M | same |
| SigLIP 2 g/16 | 256 / 384 | 84.5 / 85.0 | 1B | same |
| PE-Core B/16 | 224 | 78.4 | vision 0.09B, text 0.31B | https://huggingface.co/timm/PE-Core-B-16 [fetched] |
| PE-Core L/14 | 336 | 83.5 | vision 0.32B, text 0.31B | https://huggingface.co/facebook/PE-Core-L14-336 [fetched] |
| PE-Core bigG/14 | 448 | 85.4 | vision 1.88B, text 0.47B | same |
| PE-Core S/16-384, T/16-384 | 384 | 72.7, 62.1 | n/s | timm HF card [fetched] |

No zero-shot open model reaches 90% on ImageNet-1k; best seen is 85.4 (PE-Core G, ~2.35B total with text tower) and 85.0 (SigLIP 2 g/16, 1B). Zero-shot trails a fine-tuned EVA02-L (90.06) by ~5 points.

## Part 4. API route

### 4a. Multimodal LLMs as zero-shot classifiers (accuracy)
Source: Zhang et al. 2024, https://arxiv.org/html/2405.18415v2 [fetched; first 100k of 160k chars]. These are OLD models (GPT-4-Turbo, Claude 3, Gemini Pro), not current ones.

| Model | ImageNet open-world | ImageNet closed-world | Flowers102 (closed) | Stanford Cars (closed) |
|---|---|---|---|---|
| GPT-4 (Turbo) | 48.5 | 60.6 | 79.9 | 58.2 |
| Claude 3 | 53.6 | 51.1 | 58.3 | 45.1 |
| Gemini Pro | 39.2 | 56.0 | 62.0 | 66.6 |
| LLaVA-1.5 7B / 13B | 22.8 / 24.3 | n/a | | |
| CLIP-L (reference) | n/a | 74.8 | 76.0 | 77.5 |
| EVA-G (reference) | n/a | 79.2 | 81.0 | 90.2 |

Current-model (2025-2026) ImageNet / Cars / CUB accuracy for GPT-5.x, Gemini 3.x, Claude 5.x, Qwen-VL: NOT FOUND (one extended search returned no relevant benchmark; nothing opened).

Domain evidence:
| Task | Model | Result | Source |
|---|---|---|---|
| LeafBench zero-shot VQA, 6 sub-tasks (abbrev. HDC, DC, CSI, SNC, PC, SI; meanings not verified), "All" split | GPT-4o | 92.48 / 85.27 / 85.58 / 65.27 / 56.47 / 51.64 | https://arxiv.org/pdf/2602.13662.pdf [fetched] |
| same | Gemini 2.5 Pro | 88.25 / 78.54 / 83.21 / 64.89 / 51.23 / 48.99 | same |
| same | Qwen 2.5 VL | 81.05 / 52.60 / 63.06 / 41.50 / 60.92 / 43.14 | same |
| same | fine-tuned DenseNet121 vision-only | 94.27 | same (different protocol: classification, not VQA) |
| PlantVillage apple/corn | zero-shot GPT-4o | "significantly worse" than fine-tuned; no number | https://arxiv.org/abs/2504.20419 [fetched] |

LLMs reach >=90% only on the easy sub-task (healthy/diseased-type, 92.5 GPT-4o). Disease-specific accuracy 51-85%. Fine-grained LLM zero-shot (Flowers 80, Cars 58-67) is below 90% everywhere.

### 4b. Dedicated vision APIs (price)
| Service | Price | Note | Source |
|---|---|---|---|
| Google Cloud Vision, Label Detection | first 1,000 units/mo free; $1.50 per 1,000 (1,001-5M); $1.00 per 1,000 (>5M) | generic labels, not your classes; no custom-model price on page | https://cloud.google.com/vision/pricing [fetched] |
| AWS Rekognition DetectLabels | $1.00 per 1,000 first 1M; $0.80 next 4M; $0.60 next 30M | tiers inferred by the tool from worked examples (page tables did not load): moderate confidence | https://aws.amazon.com/rekognition/pricing/ [fetched] |
| AWS Rekognition Custom Labels | training $1/hour; inference $4/hour | always-on endpoint = $4 x 730 = $2,920/mo if running continuously (my arithmetic) | same |
| Azure AI Vision | 5,000 free tx/month (F0); paid prices shown as "$-" | NOT FOUND (page placeholders); Custom Vision price NOT FOUND | https://azure.microsoft.com/en-us/pricing/details/cognitive-services/computer-vision/ [fetched] |
| Roboflow hosted (serverless v2) | classification (ViT, ResNet, DINOv3 probe): 0.0625 credits per 1,000 images; VLMs billed by runtime, 1 credit = 500 s | USD per credit NOT FOUND (page does not state it) | https://docs.roboflow.com/deploy/serverless-hosted-api-v2/pricing [fetched]; https://roboflow.com/credits [fetched] |
| Clarifai | pre-trained classification $0.0012/request (~$1.20 per 1,000); custom classification $0.0032/request (~$3.20 per 1,000); plans: Essential $30/mo (30K calls), Professional $300/mo (100K calls) | | https://www.clarifai.com/pricing [fetched] |
| Hugging Face Inference Endpoints (dedicated, AWS) | T4 $0.50/h; L4 $0.80/h; A10G $1.00/h; A100 80GB $2.50/h; CPU intel-spr x1 $0.033/h, x2 $0.067/h, x4 $0.134/h | billed per minute; e.g. T4 24/7 ~ $365/mo (my arithmetic from $0.50 x 730) | https://huggingface.co/docs/inference-endpoints/pricing [fetched] |

Published accuracy for any of these dedicated APIs on ImageNet or other benchmark: NOT FOUND.

### 4c. Image input tokens (official docs)
| Provider | Formula | Source |
|---|---|---|
| Anthropic | tokens = ceil(w/28) x ceil(h/28). Standard tier: long edge cap 1,568 px, cap 1,568 tokens. High-res tier (Claude 4.7 and later): long edge 2,576 px, cap 4,784 tokens. Examples: 200x200 = 64; 1000x1000 = 1,296; 1920x1080 = 1,560 (standard), 2,691 (high-res). | https://platform.claude.com/docs/en/build-with-claude/vision [fetched] |
| OpenAI, patch models (gpt-5.5, gpt-5.4, gpt-5.2, gpt-5-mini, "gpt-6-astra"/gpt-5.6 family per docs) | patches = ceil(w/32) x ceil(h/32); tokens = ceil(patches x multiplier). Multipliers: 1.2 (gpt-5.x, gpt-5-mini, gpt-6-astra), 1.5 gpt-5-nano, 1.62 gpt-4.1-mini, 2.46 gpt-4.1-nano, 1.72 o4-mini. `high` detail e.g. gpt-5.5: up to 2,500 patches, 2,048 px max. `low` for gpt-6-astra fits image in 512x512 (then 16x16=256 patches x1.2 = ~308 tokens, my arithmetic). Images over 30,000 patches rejected. | https://developers.openai.com/api/docs/guides/images-vision [fetched, two partial reads] |
| OpenAI, tile models (gpt-4o, gpt-4.1) | scale to fit 2048x2048, shortest side to 768; 85 base + 170 per 512 px tile; `low` detail = 85 flat. 1024x1024 = 765. | same [fetched] |
| OpenAI gpt-5 / gpt-5.1 tile | 70 base + 140/tile (1024x1024 = 630) | https://www.digitalapplied.com/blog/multimodal-input-billing-reference [fetched; third-party, 26 Aug 2026] |
| Gemini | both sides <= 384 px: 258 tokens; otherwise tiles of 768x768 at 258 tokens each; Gemini 3 has `media_resolution` cap | https://ai.google.dev/gemini-api/docs/image-understanding [fetched] |
| 1024x1024 comparison (third-party) | gpt-5.4 patch 1,229; gpt-4o 765; Anthropic 1,369; Gemini 1,032 | digitalapplied [fetched] |

Note: Anthropic 1000x1000 = 1,296 official; third-party 1024x1024 = 1,369 = 37x37 patches, consistent.

### 4d. Token prices (to turn tokens into cost per image)
| Model | Input $/1M | Output $/1M | Batch input $/1M | Source |
|---|---|---|---|---|
| Claude Opus 5.5 | 4 | 20 | 2 | https://platform.claude.com/docs/en/about-claude/pricing [fetched] |
| Claude Sonnet 5.5 | 2 | 10 | 1 | same |
| Claude Haiku 5.5 (<=100K prompt) | 0.10 | 0.50 | 0.05 | same |
| Claude "Fable 5.2" (top tier) | 8 | 40 | 4 | same |
| OpenAI gpt-6-astra | 10.00 | 50.00 | 5.00 | https://developers.openai.com/api/docs/pricing [fetched; second table assumed batch/flex, label unclear] |
| OpenAI gpt-6.1-sol | 2.00 | 10.00 | 1.00 | same |
| OpenAI gpt-6.1-terra | 1.00 | 5.00 | 0.50 | same |
| OpenAI gpt-6-luna | 0.10 | 0.50 | 0.05 | same |
| Gemini 3.1 Pro Preview | 2.00 (<=200k) | not captured | 1.00 | https://ai.google.dev/gemini-api/docs/pricing [fetched] |
| Gemini 3 Flash (preview) | 0.50 | not captured | 0.25 | same |
| Gemini 3.1 Flash-Lite | 0.25 | not captured | 0.125 | same |
| Gemini 3.5 Flash | 1.50 | not captured | 0.75 | same |
| Gemini 2.5 Flash / Flash-Lite | 0.30 / 0.10 | not captured | 0.15 / 0.05 | same |

Worked examples (my arithmetic from the above, input tokens only, 1000x1000 image, excluding output tokens and prompt text):
- Claude Haiku 5.5: 1,296 tokens x $0.10/M = $0.00013 per image = ~$0.13 per 1,000 images (Anthropic page itself gives about $1.30 per 1,000 for Haiku 4.5 at $1/M).
- Claude Sonnet 5.5: 1,296 x $2/M = ~$2.59 per 1,000.
- Gemini 3.1 Flash-Lite: 1000x1000 -> 4 tiles x 258 = 1,032 tokens x $0.25/M = ~$0.26 per 1,000. (Gemini 2.5 Flash-Lite at $0.10/M: ~$0.10 per 1,000.)
- OpenAI gpt-6-luna: 1000x1000 -> 32x32 = 1,024 patches x 1.2 = 1,229 tokens x $0.10/M = ~$0.12 per 1,000 (multiplier for gpt-6-luna not confirmed; docs list 1.2 for gpt-6-astra and the 5.x families).
- A cheap local alternative for comparison: HF T4 endpoint at $0.50/h; at a throughput of even 100 img/s that is under $0.002 per 1,000 images (my arithmetic; throughput on T4 not measured here).

## Surprises / flags
- Model names in the fetched pricing pages (Claude Opus/Sonnet/Haiku 5.5, Fable 5.2, OpenAI gpt-6.x "astra/sol/terra/luna", Gemini 3.5 Flash) are as returned by the fetch tool; I did not cross-check them against a second source.
- Only the EVA02-L/14 448 (305M params, ~362 GMACs, ~103 img/s) crosses 90% top-1 in the timm table; no API or zero-shot model does.
- A fine-tuned ResNet-50 (25.6M) and a fine-tuned GPT-4o are within ~1.3 points on PlantVillage apple (96.88 vs 98.12), while zero-shot GPT-4o is much worse.
- Missing: DINOv3 final IN-1k linear numbers, SigLIP 2 / DINOv2 timm rows, EuroSAT, DR, skin lesion, Ekush/CMATERdb, garment-defect classification, current-generation API ImageNet accuracy, Azure prices, Roboflow USD per credit, GPU model confirmation for speed table, CPU latency.

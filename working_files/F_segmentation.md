# F. Image segmentation: quality and cost basis (data collected 2026-11-10)

Tags: [fetched] = number seen on opened page; [snippet] = only in a search snippet (none used below). Anything not listed = NOT FOUND.
Marker: **>=90** flags a score at or above 90 on the stated metric and dataset.

## Part 1a. Semantic segmentation, local trained models

| Model | Dataset | Metric | Score | Params | Speed | Source | Tag |
|---|---|---|---|---|---|---|---|
| SegFormer-B0 | ADE20K | mIoU SS/MS | 37.4 / 38.0 | 3.8M | 50.5 FPS (ADE, paper's GPU, no TensorRT) | https://arxiv.org/pdf/2105.15203 | fetched |
| SegFormer-B0 | Cityscapes | mIoU SS/MS | 76.2 / 78.1 | 3.8M | 15.2 FPS | same | fetched |
| SegFormer-B1 | ADE20K / Cityscapes | mIoU SS | 42.2 / 78.5 | 13.7M | FPS NOT REPORTED | same | fetched |
| SegFormer-B2 | ADE20K / Cityscapes | mIoU SS | 46.5 / 81.0 | 27.5M | NOT REPORTED | same | fetched |
| SegFormer-B3 | ADE20K / Cityscapes | mIoU SS | 49.4 / 81.7 | 47.3M | NOT REPORTED | same | fetched |
| SegFormer-B4 | ADE20K / Cityscapes | mIoU SS | 50.3 / 82.3 | 64.1M | 15.4 / 3.0 FPS | same | fetched |
| SegFormer-B5 | ADE20K / Cityscapes | mIoU SS (MS) | 51.0 (51.8) / 82.4 (84.0) | 84.7M | 9.8 / 2.5 FPS | same | fetched |
| Mask2Former Swin-T | ADE20K / Cityscapes | mIoU SS | 47.7 / 82.1 | NOT in fetch | - | https://arxiv.org/pdf/2112.01527 | fetched |
| Mask2Former Swin-B (IN22K for Cityscapes) | ADE20K / Cityscapes | mIoU SS | 52.4 / 83.3 | - | - | same | fetched |
| Mask2Former Swin-L (IN22K) | ADE20K / Cityscapes | mIoU SS (MS) | 56.1 (57.3) / 83.3 (84.3) | 216M | 4.0 FPS (paper); 33 FPS in EoMT paper's H100 table, different protocol | same; https://arxiv.org/pdf/2503.19108 | fetched |
| Mask2Former Swin-L-FaPN | ADE20K | mIoU MS | 57.7 | - | - | same | fetched |
| PIDNet-S | Cityscapes val/test | mIoU | 78.8 / 78.6 | 7.6M | 93.2 FPS RTX 3090, 2048x1024 | https://arxiv.org/pdf/2206.02066 | fetched |
| PIDNet-M | Cityscapes | mIoU | 80.1 / 80.1 | 34.4M | 39.8 FPS | same | fetched |
| PIDNet-L | Cityscapes | mIoU | 80.9 / 80.6 | 36.9M | 31.1 FPS | same | fetched |
| DDRNet-23-slim | Cityscapes | mIoU | 77.8 / 77.4 | 5.7M | 108.1 FPS (authors' platform, RTX 3090 per table) | same | fetched |
| DDRNet-23 | Cityscapes | mIoU | 79.5 / 79.4 | 20.1M | 51.4 FPS | same | fetched |
| EoMT ViT-L (DINOv2) | ADE20K 512x512 | mIoU | 58.4 | ~316M (COCO table) | 92 FPS H100 | https://arxiv.org/pdf/2503.19108 | fetched |
| ViT-Adapter + Mask2Former ViT-L (DINOv2) | ADE20K | mIoU | 58.9 | 349M | 21 FPS H100 | same | fetched |
| EoMT ViT-L | Cityscapes | mIoU | 84.2 | - | 25 FPS H100 | same | fetched |
| ViT-Adapter + M2F ViT-L | Cityscapes | mIoU | 84.5 | - | 7 FPS H100 | same | fetched |
| EoMT-L (DINOv3 backbone) | ADE20K 512x512 | mIoU | up to 59.5 | - | "up to 4x faster" claim, no FPS | https://github.com/tue-mps/eomt | fetched |
| DINOv3 (frozen 7B backbone, head not stated in excerpt) | ADE20K | mIoU | 63.0 | ViT-7B = 6.7B | - | https://arxiv.org/html/2508.10104v1 | fetched |
| Mask DINO (SwinL) | ADE20K | mIoU | 60.8 | <1B | - | https://arxiv.org/abs/2206.02777 | fetched |
| InternImage-H | ADE20K | mIoU | 62.9 (listed SOTA on aggregator, 2023) | 1.08B | - | https://www.codesota.com/benchmark/ade20k | fetched |
| BEiT-3 (ViT-g) | ADE20K | mIoU | 62.8 | 1.9B | - | same | fetched |
| DINOv2-g + Mask2Former | ADE20K | mIoU | 61.4 | 1.1B | - | same | fetched |
| OneFormer (InternImage-H) | ADE20K | mIoU | 60.8 | 1.1B | - | same | fetched |
| SegNeXt, OneFormer smaller sizes, DINOv3 distilled-model heads | - | - | NOT FOUND | | | | |

Reading: no general-benchmark semantic model reaches 90 mIoU. Best ADE20K is about 63 (150 classes); best Cityscapes in table is about 84.5 mIoU. Aggregator leaderboard may be stale (entries date to 2023); I did not find a verified 2026 ADE20K leaderboard.

## Part 1b. Instance segmentation, local trained models (COCO val mask AP)

| Model | Metric | Score | Params | Latency | Source | Tag |
|---|---|---|---|---|---|---|
| YOLO26n-seg | mask mAP50-95 | 33.9 | 2.7M | 2.1 ms T4 TRT10; 53.3 ms CPU ONNX | https://docs.ultralytics.com/tasks/segment/ | fetched |
| YOLO26s-seg | same | 40.0 | 10.4M | 3.3 ms T4; 118.4 ms CPU | same | fetched |
| YOLO26m-seg | same | 44.1 | 23.6M | 6.7 ms T4; 328.2 ms CPU | same | fetched |
| YOLO26l-seg | same | 45.5 | 28.0M | 8.0 ms T4; 387.0 ms CPU | same | fetched |
| YOLO26x-seg | same | 47.0 | 62.8M | 16.4 ms T4; 787.0 ms CPU | same | fetched |
| YOLO11n-seg (vendor-reported, via Roboflow) | mask mAP | 32.0 (Roboflow measured 30.0) | NOT FOUND on Ultralytics page | 1.8 ms reported (3.6 measured), T4 | https://roboflow.com/blog/rf-detr-segmentation-preview | fetched |
| YOLO11s-seg | mask mAP | 37.8 (35.0 measured) | - | 2.9 (4.6 measured) | same | fetched |
| YOLO11m-seg | mask mAP | 41.5 (38.5) | - | 6.3 (6.9) | same | fetched |
| YOLO11l-seg | mask mAP | 42.9 (39.5) | - | 7.8 (8.3) | same | fetched |
| YOLO11x-seg | mask mAP | 43.8 (40.1) | - | 15.8 (13.7) | same | fetched |
| RF-DETR Seg-Preview @312 | mask mAP50:95 | 39.3 | NOT FOUND | 3.3 ms T4 fp16 | same | fetched |
| RF-DETR Seg-Preview @384 | same | 42.7 | NOT FOUND | 4.5 ms | same | fetched |
| RF-DETR Seg-Preview @432 | same | 44.3 | NOT FOUND | 5.6 ms | same | fetched |
| Mask2Former Swin-T / B / L(22K) | mask AP | 45.0 / 46.7 (48.1 with 22K) / 50.1 | 47M / 107M / 216M | Swin-L 4.0 FPS | https://arxiv.org/pdf/2112.01527 | fetched |
| Mask DINO (SwinL) | mask AP | 54.5 | <1B | - | https://arxiv.org/abs/2206.02777 | fetched |
| EoMT-L (DINOv3) 1280x1280 | mask AP | up to 49.9 (PQ 58.9) | - | - | https://github.com/tue-mps/eomt | fetched |
| EoMT ViT-L (DINOv2), COCO panoptic 640 | PQ | 56.0 | 316M | 128 FPS H100 | https://arxiv.org/pdf/2503.19108 | fetched |
| EoMT ViT-S / B / g (panoptic) | PQ | 44.7 / 50.6 / 57.0 | 24M / 93M / 1164M | 330 / 261 / 55 FPS H100 | same | fetched |
| RF-DETR Seg final sizes (N/S/M/L) | | NOT FOUND (blog only covered the preview) | | | | |

Reading: no instance model reaches 90 mask AP; COCO tops out around 55 mask AP.

## Part 2. Promptable / open-vocabulary

| Model | Metric and dataset | Score | Params | Speed | Source | Tag |
|---|---|---|---|---|---|---|
| SAM ViT-H | 23-dataset zero-shot mIoU, 1 click / 5 click | 58.1 / 81.3 | 641.1M (EdgeSAM paper) | 21.7 FPS A100 | https://arxiv.org/pdf/2408.00714 ; https://arxiv.org/html/2312.06660v3 | fetched |
| SAM 2 Hiera-B+ (data mix) | same | 61.9 / 83.5 | NOT in paper text | 130.1 FPS A100 | arxiv 2408.00714 | fetched |
| SAM 2 Hiera-L (data mix) | same | 63.6 / 83.5 | - | 61.4 FPS A100 | same | fetched |
| SAM 2 Hiera-B+ / L | SA-V val J&F (mask on frame 1) | 76.8 / 77.9 (test 77.0 / 78.4) | - | - | same | fetched |
| SAM 2.1 Tiny | SA-V test J&F; MOSE; LVOS v2 | 76.5; 71.8; 77.3 | 38.9M | 91.2 FPS A100 | https://github.com/facebookresearch/sam2 | fetched |
| SAM 2.1 Small | same | 76.6; 73.5; 78.3 | 46M | 84.8 FPS | same | fetched |
| SAM 2.1 Base+ | same | 78.2; 73.7; 78.2 | 80.8M | 64.1 FPS | same | fetched |
| SAM 2.1 Large | same | 79.5; 74.6; 80.6 | 224.4M | 39.5 FPS | same | fetched |
| SAM 3 | SA-Co/Gold image cgF1 (instance seg) | 54.1 (human 72.8; best baseline OWLv2 24.6) | 848M | ~30 ms/image on H200 (100+ objects) | https://arxiv.org/html/2511.16719v2 ; https://github.com/facebookresearch/sam3 | fetched |
| SAM 3 | LVIS mask AP / cgF1 | 48.5 (intro says 48.8) / 37.2 | - | - | same | fetched |
| SAM 3 | COCO box AP | 56.4 | - | - | arxiv 2511.16719v2 | fetched |
| SAM 3 | Semantic mIoU: ADE-847 / PascalConcept-59 / Cityscapes | 13.8 / 60.8 / 65.2 | - | - | same | fetched |
| SAM 3 | SA-Co/VEval SA-V cgF1/pHOTA | 30.3 / 58.0 (human 53.1 / 70.5) | - | near real-time at ~5 objects | same | fetched |
| SAM 3 | Interactive click mIoU, SA-37 avg: 1 / 3 / 5 clicks | 66.1 / 81.3 / 85.1 | - | 43.5 FPS | same | fetched |
| SAM 3.1 (Object Multiplex, 2026-03-27) | faster multi-object tracking; no numbers published on repo page | NOT FOUND | NOT FOUND | NOT FOUND | https://github.com/facebookresearch/sam3 | fetched |
| MobileSAM | COCO box prompt mIoU / LVIS box / SA-1K box | 74.4 / 73.1 / 82.0 | 9.8M | 103.5 FPS 2080 Ti; 4.9 FPS iPhone 14 | https://arxiv.org/html/2312.06660v3 | fetched |
| EfficientSAM-Ti | COCO box / LVIS box | 75.2 / 74.6 | 9.8M | 103.5 FPS 2080 Ti (as listed in that paper) | same | fetched |
| FastSAM | accuracy not in that table | NOT FOUND | 68.2M | 25.0 FPS RTX 3090 (cited) | same | fetched |
| EdgeSAM | COCO box / LVIS box / SA-1K box | 76.7 / 76.2 / 83.0 | 9.6M | 164.3 FPS 2080 Ti; 38.7 FPS iPhone 14 | same | fetched |
| SAM (ViT-H, reference) | COCO box / LVIS box / SA-1K box | 77.3 / 77.8 / 86.7 | 641.1M | 4.3 FPS 2080 Ti | same | fetched |
| EdgeTAM | SA-V val / test J&F; DAVIS17; MOSE | 72.3 / 71.7; 87.7; 70.0 | NOT FOUND | ~16 FPS iPhone 15 Pro Max (15.7 in overview) | https://alphaxiv.org/abs/2501.07256 | fetched |

>=90 in Part 2: none on click/open-vocab benchmarks (best 5-click mIoU ~85). Box-prompted SAM on easy sets approaches mid-80s only.

## Part 3. Narrow tasks

| Task | Model | Dataset | Metric | Score | Source | Tag | >=90? |
|---|---|---|---|---|---|---|---|
| Polyp | EffiSegNet-B5 | Kvasir-SEG | mDice / mIoU | 0.9488 / 0.9065 | https://arxiv.org/pdf/2407.16298 | fetched | YES Dice |
| Polyp | EffiSegNet-B4 from scratch | Kvasir-SEG | mDice | 0.9207 | same | fetched | YES |
| Polyp | ColonFormer | Kvasir-SEG | mDice | 0.927 | same | fetched | YES |
| Polyp | MedSAM2 | SUN easy / hard polyps | median Dice | 92.24 / 92.22 | https://arxiv.org/pdf/2504.03600 | fetched | YES |
| Echo | MedSAM2 | CAMUS LV / LV epi / LA | median Dice | 96.13 / 93.10 / 95.79 | same | fetched | YES |
| CT organs (mixed) | MedSAM2 | 3D test set | median Dice | 88.84 | same | fetched | no |
| CT / MRI / PET lesions | MedSAM2 | 3D test | median Dice | 86.68 / 88.37 (MRI lesions) / 87.22 (PET) | same | fetched | no |
| MRI organs | MedSAM2 | 3D test | median Dice | 87.06 | same | fetched | no |
| Cardiac MRI | nnU-Net | ACDC | Dice | 91.54 | https://arxiv.org/html/2404.09556v1 | fetched | YES |
| Brain tumour | nnU-Net | BraTS2021 | Dice (avg) | 91.24 | same | fetched | YES |
| Multi-organ CT | nnU-Net | AMOS2022 / BTCV | Dice | 88.64 / 83.08 | same | fetched | no |
| Kidney tumour | nnU-Net | KiTS2023 | Dice | 86.04 | same | fetched | no |
| Liver tumour | nnU-Net | LiTS | Dice | 80.09 | same | fetched | no |
| Whole-body CT, 104 structures | TotalSegmentator v1 | test set | Dice | 0.943 (1.5 mm model) | https://arxiv.org/pdf/2208.05868 | fetched | YES (v2 / 117 classes NOT FOUND) |
| Retina vessels | | DRIVE etc. | NOT FOUND (search gave no usable score) | | | | |
| Salient / background | BiRefNet (Swin-L, 215 as listed in paper's table) | DIS5K DIS-VD / TE1 / TE2 / TE3 / TE4 | maxF | .891 / .860 / .894 / .925 / .904 | https://arxiv.org/html/2401.03407 | fetched | TE3 and TE4: 92.5 / 90.4 YES; others no |
| Salient | BiRefNet | DIS5K | S-measure | .898 / .885 / .900 / .919 / .900 | same | fetched | VD no; TE3 YES (.919) ; TE2 and TE4 .900 (borderline) |
| Salient / HR | BiRefNet | DAVIS-S, HRSOD-TE, UHRSD-TE, DUTS-TE | maxF | .979 / .961 / .963 / .943 | same | fetched | YES |
| Salient | BiRefNet | DUT-OMRON | maxF | .839 | same | fetched | no |
| Background removal | BRIA RMBG-2.0 (0.2B params, CC BY-NC 4.0; commercial needs BRIA agreement) | no numeric benchmark on model card | NOT FOUND | | https://huggingface.co/briaai/RMBG-2.0 | fetched | - |
| Buildings | SCANet | WHU / Massachusetts | IoU (F1) | 91.61 (95.79) / 75.49 (86.29) | https://arxiv.org/pdf/2507.20809v1 | fetched | WHU IoU YES; MASS no |
| Plants (not crop vs weed) | DinoV2-Plantnet + SAM zero-shot | Phenobench / AppleTree / PlantGrowth / CVPPP | IoU | 0.672 / 0.754 / 0.715 / 0.598 | https://arxiv.org/html/2510.12579v1 | fetched | no |
| Plants | U-Net trained in-domain | same four | IoU | 0.805 / 0.779 / 0.925 / 0.835 | same | fetched | PlantGrowth (indoor) YES |
| Road / lane, portrait, garment parsing, fabric defect | | | NOT FOUND (searches returned no verified scores) | | | | |

## Part 4a. Multimodal LLM APIs producing masks

| Model | Benchmark | Metric | Score | Source | Tag |
|---|---|---|---|---|---|
| Gemini 2.5 Flash ("Gemini Seg") | ReasonSeg val / test | gIoU | 28.3 / 30.6 | https://arxiv.org/pdf/2602.13195 | fetched |
| RSVP pipeline, GPT-4o backbone | ReasonSeg val / test | gIoU | 64.7 / 60.3 (pipeline, not bare API) | same | fetched |
| RSVP, Gemini 1.5 Flash | ReasonSeg val / test | gIoU | 56.9 / 57.1 | same | fetched |
| Qwen2.5-VL-7B + SAM2-L (open weights) | RefCOCO testA / RefCOCO+ / RefCOCOg test | cIoU | 77.8 / 73.5 / 71.2 | https://arxiv.org/pdf/2605.12953 | fetched |
| Qwen2.5-VL-7B + SAM2-L | ReasonSeg val / test | gIoU | 57.6 / 50.1 | same | fetched |
| Qwen3-VL (2B to 235B) | RefCOCO-avg, boxes only (grounding, not masks) | box acc | 84.8 (2B) to 92.1 (235B Thinking) | https://arxiv.org/pdf/2511.21631 | fetched |
| Gemini 3.x, GPT-5.x mask cIoU/gIoU on RefCOCO | | NOT FOUND | | | |

Gemini mask output: JSON with box_2d, label, polygon mask; no benchmark numbers on the docs page (https://ai.google.dev/gemini-api/docs/image-understanding, fetched). No API-model mask metric reaches 90.

## Part 4b. Hosted segmentation APIs and prices

| Service | Product | Price | Source | Tag |
|---|---|---|---|---|
| fal.ai | SAM 3 image | $0.005 per request | https://fal.ai/models/fal-ai/sam-3/image/llms.txt | fetched |
| fal.ai | SAM 3.1 image-rle | $0.01 per request | https://fal.ai/models/fal-ai/sam-3-1/image-rle/llms.txt | fetched |
| fal.ai | self-host GPU | H100 $4.50/h list (as low as $2.49/h) | same SAM 3 page | fetched |
| WaveSpeed | SAM3 image | $0.005 per image, fixed | https://www.wavespeed.ai/models/wavespeed-ai/sam3-image | fetched |
| Replicate | meta/sam-2 | about $0.028 per run (L40S, typically <29 s) | https://replicate.com/meta/sam-2 | fetched |
| Photoroom | Remove Background API, Basic plan | $0.02 per image ($20 / 1,000 images monthly, no rollover) | https://www.photoroom.com/api/pricing | fetched |
| remove.bg | API | price figures not shown; standalone site closing 1 Dec 2026, moving to Canva | https://www.remove.bg/pricing | fetched |
| Gemini 2.5 Flash (Vertex) | token pricing | $0.30 / 1M input, $2.50 / 1M output; 1024x1024 image = 1,290 tokens (~$0.00039) | https://cloud.google.com/vertex-ai/generative-ai/pricing | fetched |
| Gemini 3.5 Flash / 3.5 Flash-Lite / 3.1 Flash-Lite | per 1M tokens in/out | 1.50/9.00; 0.30/2.50; 0.25/1.50 | same | fetched |
| Vertex | dedicated segmentation product price | none listed | same | fetched |
| BRIA API | commercial license included, no price on HF page | NOT FOUND | RMBG-2.0 page | fetched |
| Clipdrop, Roboflow hosted, Segmind, Together, AWS Rekognition/SageMaker, Azure | | NOT FOUND (not searched or no result) | | |

Date of data: pages viewed 2026-11-10. Gemini cost per mask request is not a published figure; only token rates are, output tokens (polygon JSON) will dominate.

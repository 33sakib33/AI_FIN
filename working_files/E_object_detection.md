# Object detection: local vs API (data collected 10 Nov 2026)

Tags: [fetched] = number seen on opened page; [snippet] = search snippet only (none used below). Metric names are explicit in every table. "mAP50-95" = COCO AP. Latency GPU is named per row; T4 TRT = TensorRT FP16 batch 1 unless noted. Latency numbers from different sources are NOT strictly comparable (different TensorRT versions, with/without NMS).

## 90%+ flag summary
- No general-benchmark option reaches 90% on mAP50-95. Best COCO mAP50-95 seen: Co-DETR ViT-L 66.0 (test-dev), DEIMv2-X 57.8, RF-DETR-2XL 60.1 (COCO val, in-house).
- RF100-VL (100 domain datasets, fine-tuned): best average AP50 = 89.0 (RF-DETR-2XL); average AP50:95 max 63.2. No average reaches 90 on either.
- 90%+ is reached only on narrow single-domain datasets, and mostly on mAP50 (not mAP50-95): Poribohon-BD vehicles YOLOv9-C mAP50 93.4 (mAP50-95 73.2); PPE-EYE helmet/PPE YOLO11x mAP50 96.9 (mAP50-95 70.9); Bangla plate detection precision 99.44 / recall 96.31 (YOLOv8m, internal test; mAP not reported; recall 89.14 on external CCTV set); WIDER FACE Easy AP 93-96 (Hard 80-85).
- Zero-shot / API: nothing reaches 90 on any AP metric. Best zero-shot: DINO-X Pro COCO AP 56.0; SAM 3 COCO box AP 56.4; Grounding DINO 1.5 Pro ODinW13 58.7 (SAM 3 ODinW13 61.0).

## Part 1: Local trained detectors, COCO val2017

### Ultralytics family (docs.ultralytics.com, fetched 10 Nov 2026; CPU = ONNX; T4 = TensorRT10 FP16)
Note: Ultralytics pages do not print AP50. AP50 for YOLOv13/12/11-N,S,L,X taken from the YOLOv13 paper table below.

| Model | Size | mAP50-95 | Params M | CPU ONNX ms | T4 TRT ms | Source |
|---|---|---|---|---|---|---|
| YOLOv8 | n | 37.3 | 3.2 | 80.4 | 0.99 (A100, not T4) | https://docs.ultralytics.com/models/yolov8/ [fetched] |
| YOLOv8 | s | 44.9 | 11.2 | 128.4 | 1.20 (A100) | same |
| YOLOv8 | m | 50.2 | 25.9 | 234.7 | 1.83 (A100) | same |
| YOLOv8 | l | 52.9 | 43.7 | 375.2 | 2.39 (A100) | same |
| YOLOv8 | x | 53.9 | 68.2 | 479.1 | 3.53 (A100) | same |
| YOLO11 | n | 39.5 | 2.6 | 56.1 | 1.5 | https://docs.ultralytics.com/models/yolo11/ [fetched] |
| YOLO11 | s | 47.0 | 9.4 | 90.0 | 2.5 | same |
| YOLO11 | m | 51.5 | 20.1 | 183.2 | 4.7 | same |
| YOLO11 | l | 53.4 | 25.3 | 238.6 | 6.2 | same |
| YOLO11 | x | 54.7 | 56.9 | 462.8 | 11.3 | same |
| YOLO26 | n | 40.9 (e2e 40.1) | 2.4 | 38.9 | 1.7 | https://docs.ultralytics.com/models/yolo26/ [fetched] |
| YOLO26 | s | 48.6 (e2e 47.8) | 9.5 | 87.2 | 2.5 | same |
| YOLO26 | m | 53.1 (e2e 52.5) | 20.4 | 220.0 | 4.7 | same |
| YOLO26 | l | 55.0 (e2e 54.4) | 24.8 | 286.2 | 6.2 | same |
| YOLO26 | x | 57.5 (e2e 56.9) | 55.7 | 525.8 | 11.8 | same |

YOLOv12 Ultralytics docs page failed to fetch. Use the paper-based rows below.

### YOLOv13 paper (arXiv 2506.17733, COCO val2017, T4 TensorRT FP16) [fetched] https://arxiv.org/pdf/2506.17733
| Model | mAP50-95 | mAP50 | Params M | FLOPs G | T4 ms |
|---|---|---|---|---|---|
| YOLOv13-N | 41.6 | 57.8 | 2.5 | 6.4 | 1.97 |
| YOLOv13-S | 48.0 | 65.2 | 9.0 | 20.8 | 2.98 |
| YOLOv13-L | 53.4 | 70.9 | 27.6 | 88.4 | 8.63 |
| YOLOv13-X | 54.8 | 72.0 | 64.0 | 199.2 | 14.67 |
| YOLOv12-N | 40.1 | 56.0 | 2.6 | 6.5 | 1.83 |
| YOLOv12-S | 47.1 | 64.2 | 9.3 | 21.4 | 2.82 |
| YOLOv12-L | 53.0 | 70.0 | 26.4 | 88.9 | 7.10 |
| YOLOv12-X | 54.4 | 71.1 | 59.1 | 199.0 | 12.46 |
| YOLO11-N | 38.6 | 54.2 | 2.6 | 6.5 | 1.53 |
| YOLO11-S | 45.8 | 62.6 | 9.4 | 21.5 | 2.56 |
| YOLO11-L | 52.3 | 69.2 | 25.3 | 86.9 | 6.23 |
| YOLO11-X | 54.2 | 71.0 | 56.9 | 194.9 | 11.35 |
(YOLOv12/YOLOv13 M sizes not in the table fetched. The paper's YOLO11 numbers are its own re-runs and differ slightly from Ultralytics docs.)

### DETR-family and others
| Model | Size | mAP50-95 | mAP50 | Params M | Latency | Source |
|---|---|---|---|---|---|---|
| RF-DETR-N | | 48.4 | 67.6 | 30.5 | 2.3 ms T4 TRT | https://github.com/roboflow/rf-detr [fetched] |
| RF-DETR-S | | 53.0 | 72.1 | 32.1 | 3.5 ms | same |
| RF-DETR-M | | 54.7 | 73.6 | 33.7 | 4.4 ms | same |
| RF-DETR-L | | 56.5 | 75.1 | 33.9 | 6.8 ms | same |
| RF-DETR-XL (PML license) | | 58.6 | 77.4 | 126.4 | 11.5 ms | same |
| RF-DETR-2XL (PML license) | | 60.1 | 78.5 | 126.9 | 17.2 ms | same |
| RF-DETR-A / F / P (PML license, small) | | 30.5 / 37.8 / 41.6 | 49.4 / 55.9 / 60.2 | 7.4 / 7.9 / 8.4 | 1.0 / 1.4 / 1.7 ms | same |
| D-FINE-N | | 42.8 | not listed | 4 | 2.12 ms T4 TRT FP16 (TRT 10.4) | https://github.com/Peterande/D-FINE [fetched] |
| D-FINE-S | | 48.5 | n/l | 10 | 3.49 | same |
| D-FINE-M | | 52.3 | n/l | 19 | 5.62 | same |
| D-FINE-L | | 54.0 | n/l | 31 | 8.07 | same |
| D-FINE-X | | 55.8 | n/l | 62 | 12.89 | same |
| DEIMv2 Atto/Femto/Pico | | 23.8 / 31.0 / 38.5 | n/l | 0.5 / 1.0 / 1.5 | 1.10 / 1.45 / 2.13 ms (GPU not named) | https://github.com/Intellindust-AI-Lab/DEIMv2 [fetched] |
| DEIMv2-N | | 43.0 | n/l | 3.6 | 2.32 ms (GPU n/s) | same |
| DEIMv2-S | | 50.9 | n/l | 9.7 | 5.78 | same |
| DEIMv2-M | | 53.0 | n/l | 18.1 | 8.80 | same |
| DEIMv2-L | | 56.0 | n/l | 32.2 | 10.47 | same |
| DEIMv2-X | | 57.8 | n/l | 50.3 | 13.75 | same |
| RT-DETRv2-S | | 48.1 | 65.1 | 20 | 217 FPS T4 TRT FP16 (~4.6 ms) | https://github.com/lyuwenyu/RT-DETR [fetched] |
| RT-DETRv2-M* / M | | 49.9 / 51.9 | 67.5 / 69.9 | 31 / 36 | 161 / 145 FPS | same |
| RT-DETRv2-L | | 53.4 | 71.6 | 42 | 108 FPS | same |
| RT-DETRv2-X | | 54.3 | 72.8 | 76 | 74 FPS | same |
| RT-DETR-L / X (v1, Ultralytics doc) | | 53.0 / 54.8 | n/l | n/l | 114 / 74 FPS T4 | https://docs.ultralytics.com/models/rtdetr/ [fetched] |
| RT-DETRv4-S | | 49.8 | 67.1 | n/l | 3.66 ms T4 | https://github.com/RT-DETRs/RT-DETRv4 [fetched] |
| RT-DETRv4-M | | 53.7 | 71.0 | n/l | 5.91 ms | same |
| RT-DETRv4-L | | 55.4 | 73.0 | n/l | 8.07 ms | same |
| RT-DETRv4-X | | 57.0 | 74.6 | n/l | 12.90 ms | same |
| LW-DETR tiny | | 42.6 | n/l | 12.1 | 2.0 ms (GPU not stated on page) | https://github.com/Atten4Vis/LW-DETR [fetched] |
| LW-DETR small | | 48.0 | n/l | 14.6 | 2.9 | same |
| LW-DETR medium | | 52.5 | n/l | 28.2 | 5.6 | same |
| LW-DETR large | | 56.1 | n/l | 46.8 | 8.8 | same |
| LW-DETR xlarge | | 58.3 | n/l | 118.0 | 19.1 | same |
| Co-DETR (Swin-L) | | 59.5 (COCO val) | n/l | n/l | n/l | https://arxiv.org/abs/2211.12860 [fetched, abstract] |
| Co-DETR (ViT-L) | | 66.0 (COCO test-dev) | n/l | n/l (large) | n/l | same |

NOT FOUND: a current COCO leaderboard (codesota page was down; I did not open paperswithcode-type sources). Co-DETR 66.0 is from the 2022-23 abstract; a newer SOTA may exist but I did not find one. Params for Co-DETR ViT-L: NOT FOUND. YOLOv12 official Ultralytics table and DINO-X/other SOTA not checked. YOLO-NAS not requested.
Note for the paper: Roboflow's page quotes YOLO26-X at 9.6 ms (T4 TRT FP16) vs 11.8 ms on Ultralytics docs; speeds depend on measurer.

## Part 2: Narrow fine-tuned detection (domain datasets)

### RF100-VL (100 datasets, averaged) [fetched] https://rfdetr.roboflow.com/develop/learn/benchmarks/ and paper https://arxiv.org/pdf/2505.20612
Fully fine-tuned (Roboflow benchmark page, AP50 / AP50:95 average over 100 datasets):
| Model | AP50 | AP50:95 |
|---|---|---|
| RF-DETR-2XL | 89.0 | 63.2 |
| RF-DETR-XL | 88.5 | 62.9 |
| RF-DETR-L | 88.2 | 62.2 |
| RF-DETR-M | 87.4 | 61.2 |
| RF-DETR-S | 86.7 | 60.2 |
| RF-DETR-N | 85.0 | 57.7 |
| LW-DETR-X / L / M / S / T | 87.9 / 87.4 / 86.8 / 85.0 / 84.7 | 62.1 / 61.5 / 59.8 / 57.4 / 57.1 |
| D-FINE-X / L / M / S / N | 86.9 / 86.4 / 85.5 / 85.3 / 84.4 | 62.2 / 61.6 / 60.6 / 60.3 / 58.2 |
| YOLO26-X / L / M / S / N | 85.6 / 85.0 / 84.4 / 82.7 / 76.7 | 60.0 / 59.3 / 58.7 / 57.0 / 52.0 |
| YOLO11-N / S / M / L / X | 81.4 / 82.3 / 82.5 / 82.2 / 81.7 | 55.3 / 56.2 / 56.5 / 56.5 / 56.2 |
| SAM 3 fine-tuned on full RF100-VL train set (~850M params) | n/l | 61.6 |
Paper (v-latest, fully supervised, mAP = AP50:95 style, maxDets 500): LW-DETR-m 59.8, LW-DETR-s 57.4, YOLO11s/m 57.0, YOLOv8m 56.9, YOLOv8s 56.5, YOLOv8n 55.4.
Zero-shot (paper Table 2, avg mAP over 100 datasets): Grounding DINO 15.7; OWLv2 13.6; MQ-GLIP-Text 12.2; Gemini 2.5 Pro (class names) 11.6; Detic 9.5; Qwen2.5-VL 72B (instructions) 7.6 / (class names) 5.6; Gemini 2.5 Pro (instructions) 4.5. SAM 3 zero-shot 15.2 and 10-shot 36.5 (quoted on Roboflow page from SAM 3 paper). 10-shot: Grounding DINO fine-tuned 33.6; YOLOv8s 20.7; Gemini 2.5 Pro 9.8.
Key takeaway: fine-tuned small detectors average ~55-63 mAP50-95 on RF100-VL; zero-shot VLMs and open-vocab models 5-16. Order-of-magnitude gap.

### Single-domain results
| Domain | Model | Dataset | Metric | Score | Source |
|---|---|---|---|---|---|
| Helmet/PPE | YOLO11x (PPE-EYE) | CHVG, ~1,699 imgs, 8 classes (+aug, Roboflow) | mAP50 / mAP50-95 / P / R | 96.9 / 70.9 / 90.89 / 90.75 | https://www.mdpi.com/2073-431X/15/1/45 [fetched] (augmentation may inflate) |
| Helmet/PPE | YOLO11 (Rahman et al., cited) | CHVG | mAP50 / P / R | 95.2 / 92.3 / 92.1 | same [fetched, cited by paper] |
| Helmet/PPE | YOLOX-m (cited) | CHVG | mAP50 / P / R | 89.84 / 90.4 / 90.3 | same |
| Helmet/PPE | YOLOv10s / v10n | same | mAP50 | 87.3 / 77.0 | same |
| Bangla licence plate (detection) | YOLOv8m + 2-stage training | Bangladeshi LPR dataset, 6,517 imgs (553 test) | Precision / Recall / F1 (IoU>0.7 "accuracy" 97.83); mAP not reported | 99.44 / 96.31 / 98.37 | https://arxiv.org/pdf/2603.10267 [fetched] |
| Same, external CCTV low light (276 imgs) | same | | P / R / F1 | 99.92 / 89.14 / 92.10 | same |
| Bangla plate OCR (not detection) | ViT+BanglaBERT | MMHQ 13,629 crops | CER 0.1323 (WER 0.1068) | | same |
| Bangladeshi native vehicles | YOLOv9-C fine-tuned (25.3M params) | Poribohon-BD, 9,058 imgs, 15 classes, test 908 | mAP50 / mAP50-95 / P / R | 93.4 / 73.2 / 92.1 / 86.2 | https://arxiv.org/pdf/2410.08230 [fetched]; authors warn augmented copies may leak across splits |
| Bangladesh road objects | RT-DETR-X | BadODD, 13 classes, 5,896 train / 1,964 test | mAP50 competition public / private | 41.5 / 28.2 (abstract) ; table "all" 86.1 mAP50, 65.2 mAP50-95 but likely training split; 22.4 ms/img | https://arxiv.org/html/2411.15110v1 [fetched] |
| Bangladesh urban vehicle (YOLO comparison) | YOLOv11x | paper's dataset (see source) | mAP50 / mAP50-95 / P / R | 63.7 / 43.8 / 61.9 / 61.4; 45.83 ms/img | https://arxiv.org/pdf/2509.05652v2 [fetched] |
| same | YOLOv8m | same | mAP50 / mAP50-95 / P / R | 62.5 / 43.1 / 68.5 / 53.4; 14.29 ms | same |
| same | YOLOv11n / YOLOv8n | same | mAP50 | 52.8 / 47.6 | same |
| Face (WIDER FACE val, Easy / Med / Hard AP) | YOLOv5n-Face (1.7M) | WIDER FACE | AP | 93.61 / 91.54 / 80.53 | https://arxiv.org/pdf/2105.12931 [fetched] |
| | YOLOv5s-Face (7.1M) | | | 94.33 / 92.61 / 83.15 | same |
| | YOLOv5m-Face (21.1M) | | | 95.30 / 93.76 / 85.28 | same |
| | YOLOv5l-Face (46.6M) | | | 95.90 / 94.40 / 84.50 | same |
| Retail shelf SKU-110K | NOT FOUND (Ultralytics page has dataset only: 11,743 imgs, 1.7M boxes; no scores) | | | | https://docs.ultralytics.com/datasets/detect/sku-110k/ |
| Garment / fabric defect | NOT FOUND (search returned papers; none opened) | | | | |
| Plant disease / pest | NOT FOUND (not searched) | | | | |
| DhakaAI dataset specifically | NOT FOUND (only Poribohon-BD and BadODD found) | | | | |

Observation: single-domain mAP50 above 90 is common; same models score 57-73 on mAP50-95, and 43-64 mAP50 on harder Bangladeshi multi-class sets. The 90% claim depends heavily on metric and dataset difficulty.

## Part 3: Zero-shot / open-vocabulary local models

| Model | Zero-shot COCO AP (mAP50-95) | LVIS AP (minival / val) | ODinW | Size | Source |
|---|---|---|---|---|---|
| Grounding DINO 1.0 Swin-T (O365+GoldG) | 48.1 (48.4 with Cap4M) | 25.6 minival (27.4 w/ Cap4M) | ODinW35 20.0 (22.3 w/ Cap4M) | 172M | https://arxiv.org/pdf/2303.05499 [fetched] |
| Grounding DINO 1.0 Swin-L | 52.5 | 33.9 minival (training includes COCO/RefCOCO) | ODinW35 26.1 | 341M | same |
| MM-Grounding-DINO Tiny (Swin-T) | 50.4 (c3) / 50.6 (c2) | 41.4 minival / 31.9 val | ODinW13 53.3 / ODinW35 28.4 | Swin-T | https://arxiv.org/pdf/2401.02361 [fetched] |
| MM-Grounding-DINO Base / Large (as reported in LLMDet paper) | n/l | Base 44.5 / 34.9; Large 36.8 / 29.1 | | Swin-B / Swin-L | https://arxiv.org/pdf/2501.18954 [fetched] |
| LLMDet Tiny / Base / Large | COCO 55.6 for Tiny but COCO is in training data, NOT zero-shot | 44.7 / 34.9 ; 48.3 / 38.5 ; 51.1 / 42.0 | Tiny: ODinW13 52.1, ODinW35 23.8 | Swin-T/B/L | same |
| OWLv2 B/16 self-trained | no zero-shot COCO reported | 31.8 minival (rare 35.4) | ODinW13 48.8 | n/l | https://arxiv.org/html/2306.09683v3 [fetched] |
| OWLv2 L/14 | no zero-shot COCO | 38.1 (rare 39.0) | ODinW13 53.0 | n/l | same |
| OWLv2 G/14 | no zero-shot COCO | 37.8 (rare 40.9) | ODinW13 49.9 | ~5.2x L/14 params | same |
| Grounding DINO 1.5 Pro | 54.3 | 55.7 minival / 47.6 val | ODinW35 30.2; ODinW13 58.7 | n/l | https://arxiv.org/html/2405.10300v2 [fetched] (API-only) |
| Grounding DINO 1.5 Edge | 45.0 (800x1333); 42.9 (640) | 36.2 / 29.3 ; 33.5 / 27.3 (640) | n/l | n/l; 75.2 FPS A100 TRT FP32; 10.7 FPS Orin NX | same |
| DINO-X Pro (API) | 56.0 | 59.7 minival / 52.4 val (rare 63.3 / 56.5) | n/l | n/l | https://github.com/idea-research/dino-x-api [fetched] |
| SAM 3 | COCO box AP 56.4 | LVIS box AP 53.6 / mask AP 48.5 (cgF1 box 40.6) | ODinW13 61.0 | ~850M (Roboflow page; SAM 3 paper page did not state) ; 30 ms/image on H200 | https://arxiv.org/html/2511.16719v2 [fetched]; params https://rfdetr.roboflow.com/develop/learn/benchmarks/ |
| YOLO-World-V2.1 S/M/L/X (640) | COCO AP 36.6 / 43.0 / 44.9 / 46.7 | LVIS 18.5 / 24.1 / 26.8 / 28.6 (mini: 23.6/30.6/33.8/35.8) | n/l | params and ms NOT on page | https://github.com/AILab-CVC/YOLO-World [fetched] |
| YOLOE-26 n/s/m/l/x (text prompt, LVIS minival mAP50-95) | n/l | 24.7 / 30.8 / 35.4 / 37.8 / 40.6 | n/l | 3.9 / 10.7 / 21.3 / 25.5 / 55.2 M | https://docs.ultralytics.com/models/yoloe/ [fetched] |
| YOLOE-11s/m/l ; YOLOE-v8s/m/l | n/l | 27.5/33.0/35.2 ; 27.9/32.6/35.9 | | 10.7/21.0/26.0 ; 12.3/26.4/43.5 M | same |
| YOLOE-26 prompt-free n..x | n/l | 16.6 / 21.4 / 25.7 / 27.2 / 29.9 (e2e) | | 2.3 / 9.0 / 19.4 / 23.6 / 53.1 M | same |
| Florence-2 base / large | COCO val2017 mAP 34.7 / 37.5 zero-shot (fine-tuned variants 41.4 / 43.4) | n/l | n/l | 0.23B / 0.77B | https://huggingface.co/microsoft/Florence-2-large [fetched] |

Zero-shot on SA-Co/Gold (box cgF1, from SAM 3 paper): SAM 3 55.7; DINO-X 22.5; OWLv2 16.9 (24.5 partly trained on LVIS); Gemini 2.5 14.4.
Nothing in Part 3 is near 90 on any AP metric. For real business classes, RF100-VL zero-shot averages are 12-16 (Grounding DINO 15.7, SAM 3 15.2).

## Part 4: API route

### (a) Multimodal LLM APIs doing detection
| Model | Benchmark | Metric | Score | Source |
|---|---|---|---|---|
| Gemini 2.5 Pro | RF100-VL zero-shot (100 datasets) | mAP | 11.6 (class names) / 4.5 (instructions); 10-shot images 9.8 | https://arxiv.org/pdf/2505.20612 [fetched] |
| Qwen2.5-VL 72B | RF100-VL zero-shot | mAP | 5.6 (class names) / 7.6 (instructions) | same |
| Gemini 2.5 | SA-Co/Gold | box cgF1 | 14.4 | SAM 3 paper, https://arxiv.org/html/2511.16719v2 [fetched] |
| GPT-6 Astra, Gemini 3.8 Flash, Qwen3.8-Max, Claude Fable 5.1 (names as printed on Roboflow article dated 4 Aug 2026, modified 6 Oct 2026) | RF20-VL-FSOD (20 datasets) | mAP50-95 and Rex F1@mIoU | NUMBERS NOT PUBLISHED on the page; ranking only: GPT-6 Astra > Gemini 3.8 Flash > Qwen3.8-Max > Claude Fable 5.1 (Claude evaluated on 19 of 20 datasets) | https://roboflow.com/blog/vision-language-model-benchmarks [fetched] |
| Newer Gemini 3.x / GPT / Claude on COCO or LVIS | | | NOT FOUND (Roboflow playground comparison pages appeared in search; not opened) | |

Cost basis for LLM APIs: no per-image detection price. Gemini token prices (https://ai.google.dev/gemini-api/docs/pricing [fetched], no date on page), USD per 1M tokens input/output: 3.5 Flash 1.50/9.00; 3.1 Pro Preview 2.00/12.00 (<=200k); 3.1 Flash-Lite 0.25/1.50; 3 Flash Preview 0.50/3.00; 2.5 Pro 1.25/10.00; 2.5 Flash 0.30/2.50; 2.5 Flash-Lite 0.10/0.40. Image input token count for detection not found on the page (only for image-generation models: Gemini 3 Pro Image input 560 tokens = $0.0011/image), so per-image detection cost NOT computed. Moondream Cloud: $0.30 in / $1.00 out per 1M tokens (3.1 9B A2B real-time), batch $0.15/$0.50; $5/month credit; per-image price and detect-skill price not listed (https://moondream.ai/pricing [fetched]).

### (b) Dedicated detection APIs: price
| Service | Price | Accuracy published | Source |
|---|---|---|---|
| Google Cloud Vision, Object Localization | $2.25 per 1,000 (1,001 to 5M/month); $1.50 per 1,000 above 5M; first 1,000/month free. Label Detection $1.50 / $1.00 | none (general model, no published mAP) | https://cloud.google.com/vision/pricing [fetched] (page undated) |
| AWS Rekognition image analysis | Group 1: $1.00 per 1,000 first 1M; $0.80 next tier (to 4M total); $0.60; $0.40. DetectLabels listed under Group 2: $1.00 / $0.80 / $0.60 per 1,000, $0.25 at highest tier | none | https://aws.amazon.com/rekognition/pricing/ [fetched] |
| AWS Rekognition Custom Labels | Training $1/hour; inference $4/hour (always-on while running); free tier 2 training hrs + 1 inference hr/month for 12 months | none | same |
| Azure AI Vision Image Analysis | Dollar amount blank on the fetched page (Standard S1 Group 1, tiered per 1,000 transactions); free tier 5,000/month, 20 TPM | none | https://azure.microsoft.com/en-us/pricing/details/cognitive-services/computer-vision/ : NOT FOUND (price) |
| Roboflow hosted serverless API | credits per image: RF-DETR Nano / YOLO26 Nano / YOLOv8 Nano 0.000125 (8,000 imgs/credit); RF-DETR Medium ~0.000188; SAM 3 0.0005. Credit $4 prepaid (starting) to $6 on-demand. Derived per 1,000 images: Nano ~$0.50-0.75; RF-DETR-M ~$0.75-1.13; SAM 3 ~$2.00-3.00 (derived by me from credit rates). Plans: Free $0 (10 credits/mo), Core $39/mo (20 credits). Self-hosted Roboflow Inference free | accuracy = the underlying model (see Part 1/2) | https://roboflow.com/pricing [fetched] |
| Replicate adirik/grounding-dino | ~$0.00098 per run (~$0.98 per 1,000), L40S, usually <1 s | Part 3 numbers for Grounding DINO | https://replicate.com/adirik/grounding-dino [fetched] |
| DINO-X / Grounding DINO 1.5/1.6 Pro API (DeepDataSpace) | NOT FOUND (GitHub README gives no price; quota via token application and purchase on platform) | COCO 56.0 / LVIS-minival 59.7 (DINO-X Pro), GD 1.5 Pro COCO 54.3 | https://github.com/idea-research/dino-x-api [fetched] |
| Landing AI | NOT FOUND (not searched) | | |
| fal.ai hosted detectors | NOT FOUND (search returned Replicate only) | | |
| Moondream Cloud | token-based only, see above | NOT FOUND | |

## What is missing
Garment/fabric defect numbers, plant disease numbers, SKU-110K scores, DhakaAI dataset, Landing AI and fal.ai prices, Azure price figure, DINO-X API price, per-image token counts for Gemini/GPT/Claude/Qwen detection, numeric scores for the Aug 2026 Roboflow VLM benchmark, a verified current COCO leaderboard, official YOLOv12 page, CPU latency for non-Ultralytics models.

## Caveats for the paper
- YOLO26 README table labels "mAPval50-95" without naming val2017 explicitly; others similar.
- Some Bangladeshi papers use augmented images across splits (Poribohon-BD paper warns of overestimate) and inconsistent tables (BadODD).
- Roboflow params for RF-DETR are deployment (fused) counts.
- Model names for the Aug 2026 Roboflow VLM article (GPT-6 Astra, Gemini 3.8 Flash, Qwen3.8-Max, Claude Fable 5.1) are copied as printed on that page; I did not verify them independently.

"""Task options. q = quality score on the task's metric (0-100). ev = evidence grade:
A = this exact model, independent paper or official benchmark page
B = this exact model, vendor self-report or aggregator page
C = proxy: an older model of the same family was tested; current model has no published score
"""
from data import P, PROF, api, api_agent_code, llm_cands, agent_code_cands

T = []  # list of task dicts


def task(id, title, unit, metric, bar, options, note=""):
    T.append(dict(id=id, title=title, unit=unit, metric=metric, bar=bar, options=options, note=note))


def A(name, q, ev, usd, refs, note=""):
    return dict(name=name, route="API", q=q, ev=ev, cost=("api", usd), refs=refs, note=note)


def L(name, q, ev, cands, refs, note=""):
    return dict(name=name, route="Local", q=q, ev=ev, cost=("local", cands), refs=refs, note=note)


def per1k(x):
    return x / 1000.0


# ------------------------------------------------------------------ SPEECH TO TEXT, ENGLISH
# unit = one minute of audio. q = 100 - AA-WER (Artificial Analysis word error rate, English).
STT_EN_API = [
    ("StepFun StepAudio 2.5 ASR", 0.37, 4.7), ("Modulate STT Batch (English)", 0.42, 4.2),
    ("fal.ai Wizper (Whisper large-v3)", 0.50, 4.7), ("Groq Whisper large-v3-turbo", 0.67, 4.6),
    ("DeepInfra Voxtral Mini", 1.00, 3.8), ("Gemini 3.1 Flash-Lite (audio in)", 1.10, 3.4),
    ("Microsoft MAI-Transcribe-2", 1.67, 2.0), ("xAI Grok Voice Transcribe 2.0", 1.67, 2.3),
    ("Alibaba Fun-Realtime-ASR (preview)", 2.82, 1.7), ("AssemblyAI Universal-3.5 Pro", 3.50, 3.0),
    ("ElevenLabs Scribe v2", 3.67, 2.2), ("Deepgram Nova-3", 4.30, 5.2),
    ("OpenAI GPT Transcribe", 4.50, 3.3), ("AWS Transcribe", 6.00, 4.1), ("Google Chirp 3", 16.00, 4.3),
]
STT_SPEED = {}  # filled in build.py from the follow-up research (seconds of box time per audio minute)

def stt_en_options(sp):
    o = [A(n, round(100 - w, 1), "A", per1k(p), ["aa_stt"]) for n, p, w in STT_EN_API]
    o += [
        L("Parakeet TDT 0.6B v3", 95.5, "A", [("T1", sp["parakeet_cpu"]), ("T2", sp["parakeet_gpu"])], ["aa_stt", "parakeet"],
          "AA-WER 4.5 measured on a hosted copy; Open ASR mean WER 6.3"),
        L("Whisper large-v3-turbo (0.8B)", 95.4, "A", [("T2", sp["turbo_gpu"])], ["aa_stt", "whisper_turbo"],
          "AA-WER 4.6 on Groq's copy; Open ASR mean WER 7.8"),
        L("Whisper large-v3 (1.55B)", 95.5, "A", [("T2", sp["large_gpu"])], ["aa_stt", "whisper_v3"],
          "AA-WER 4.1-4.7 on fal and Together copies; Open ASR mean WER 7.4"),
        L("Canary-Qwen 2.5B", 95.7, "A", [("T2", sp["canary_gpu"])], ["aa_stt", "canary"],
          "AA-WER 4.3 on a hosted copy; Open ASR mean WER 5.6"),
    ]
    return o


# ------------------------------------------------------------------ IMAGE CLASSIFICATION
def build_static():
    # General: ImageNet-1k, 1,000 classes, top-1 accuracy
    task("cls_general", "Image classification, general (ImageNet-1k, 1,000 classes)", "image", "top-1 accuracy, %", True, [
        L("EfficientNet-B0 (5M)", 79.4, "A", [("T1", 0.03), ("T2", 0.0006)], ["timm"]),
        L("ResNet-50, modern recipe (26M)", 80.4, "A", [("T1", 0.08), ("T2", 0.0008)], ["timm"]),
        L("EfficientNetV2-S (21M, 384 px)", 84.3, "A", [("T1", 0.2), ("T2", 0.0024)], ["timm"]),
        L("ConvNeXt-Tiny (29M, 384 px)", 85.2, "A", [("T1", 0.3), ("T2", 0.0024)], ["timm"]),
        L("EVA02-Small (22M, 336 px)", 85.8, "A", [("T2", 0.0028)], ["timm"]),
        L("EVA02-Base (87M, 448 px)", 88.7, "A", [("T2", 0.013)], ["timm"]),
        L("EVA02-Large (305M, 448 px)", 90.1, "A", [("T2", 0.04)], ["timm"], "exact score 90.06; the only model above 90 in the timm table"),
        L("SigLIP 2 So400m, zero-shot, no training (400M)", 84.1, "A", [("T2", 0.03)], ["siglip2"]),
        L("PE-Core bigG, zero-shot (2.3B)", 85.4, "A", [("T2", 0.15)], ["pecore"]),
        A("GPT-6.1 Sol, zero-shot (proxy: GPT-4 Turbo scored 60.6 in 2024)", 60.6, "C", api("sol", "img_label"), ["zhang24", "openai_price"]),
        A("Claude Opus 5.5, zero-shot (proxy: Claude 3 scored 51.1 in 2024)", 51.1, "C", api("opus55", "img_label"), ["zhang24", "anth_price"]),
        A("Google Cloud Vision label detection (generic labels, no published accuracy)", None, "-", per1k(1.50), ["gvision"]),
        A("AWS Rekognition DetectLabels (generic labels, no published accuracy)", None, "-", per1k(1.00), ["rekog"]),
    ], note="No current API model has a published ImageNet score. The two API rows use 2024 scores as stand-ins.")

    # Narrow: crop-leaf disease, 62 diseases (LeafNet / LeafBench). Different protocols, flagged.
    task("cls_narrow", "Image classification, narrow and fine-tuned (crop-leaf disease, 62 classes)", "image", "accuracy, %", True, [
        L("DenseNet121 fine-tuned (8M)", 94.1, "A", [("T1", 0.06), ("T2", 0.001)], ["leafnet"]),
        A("GPT-6.1 Sol, zero-shot (proxy: GPT-4o scored 85.3)", 85.3, "C", api("sol", "img_label"), ["leafnet", "openai_price"]),
        A("Gemini 3.1 Pro, zero-shot (proxy: Gemini 2.5 Pro scored 78.5)", 78.5, "C", api("g31pro", "img_label"), ["leafnet", "gemini_price"]),
        A("Claude Haiku 5.5 or GPT-6 Luna, zero-shot (no published score)", None, "-", api("luna", "img_label"), ["anth_price", "openai_price"]),
    ], note="The local model is scored as a classifier and the API models as question-answering on the same images, so the gap is indicative.")

    # ------------------------------------------------------------------ OBJECT DETECTION
    # General: COCO val2017 mAP50-95
    task("det_general", "Object detection, general (COCO, 80 classes)", "image", "mAP50-95", False, [
        L("YOLO26-n (2.4M)", 40.9, "A", [("T1", 0.039), ("T2", 0.0017)], ["yolo26"]),
        L("YOLO26-s (9.5M)", 48.6, "A", [("T1", 0.087), ("T2", 0.0025)], ["yolo26"]),
        L("RF-DETR-N (31M)", 48.4, "A", [("T2", 0.0023)], ["rfdetr"]),
        L("YOLO26-m (20M)", 53.1, "A", [("T1", 0.22), ("T2", 0.0047)], ["yolo26"]),
        L("RF-DETR-M (34M)", 54.7, "A", [("T2", 0.0044)], ["rfdetr"]),
        L("YOLO26-x (56M)", 57.5, "A", [("T1", 0.526), ("T2", 0.0118)], ["yolo26"]),
        L("RF-DETR-2XL (127M, non-commercial licence)", 60.1, "A", [("T2", 0.0172)], ["rfdetr"]),
        L("Co-DETR ViT-L (test-dev score)", 66.0, "A", [("T2", 0.5)], ["codetr"], "speed assumed"),
        L("SAM 3, zero-shot from a text prompt (850M)", 56.4, "A", [("T2", 0.3)], ["sam3"], "speed assumed"),
        L("Florence-2-large, zero-shot (0.8B)", 37.5, "A", [("T2", 0.2)], ["florence2"], "speed assumed"),
        A("Roboflow hosted RF-DETR-N", 48.4, "A", per1k(0.625), ["roboflow_price", "rfdetr"]),
        A("Roboflow hosted RF-DETR-M", 54.7, "A", per1k(0.94), ["roboflow_price", "rfdetr"]),
        A("DINO-X Pro API, zero-shot (price not published)", 56.0, "B", None, ["dinox"]),
        A("Google Cloud Vision object localisation (no published mAP)", None, "-", per1k(2.25), ["gvision"]),
        A("AWS Rekognition (no published mAP)", None, "-", per1k(1.00), ["rekog"]),
    ], note="mAP50-95 is not an accuracy. Nothing reaches 90 on it; the best published score is 66.")

    # Narrow: RF100-VL average over 100 domain datasets, fine-tuned. Frontier on AP50:95; AP50 in name.
    task("det_narrow", "Object detection, narrow and fine-tuned (RF100-VL, average of 100 domain datasets)", "image", "mAP50-95 (mAP50 shown in each row)", False, [
        L("YOLO26-n fine-tuned (mAP50 76.7)", 52.0, "A", [("T1", 0.039), ("T2", 0.0017)], ["rf100"]),
        L("YOLO26-s fine-tuned (mAP50 82.7)", 57.0, "A", [("T1", 0.087), ("T2", 0.0025)], ["rf100"]),
        L("RF-DETR-N fine-tuned (mAP50 85.0)", 57.7, "A", [("T2", 0.0023)], ["rf100"]),
        L("YOLO26-m fine-tuned (mAP50 84.4)", 58.7, "A", [("T1", 0.22), ("T2", 0.0047)], ["rf100"]),
        L("RF-DETR-S fine-tuned (mAP50 86.7)", 60.2, "A", [("T2", 0.0035)], ["rf100"]),
        L("RF-DETR-M fine-tuned (mAP50 87.4)", 61.2, "A", [("T2", 0.0044)], ["rf100"]),
        L("RF-DETR-L fine-tuned (mAP50 88.2)", 62.2, "A", [("T2", 0.0068)], ["rf100"]),
        L("RF-DETR-2XL fine-tuned (mAP50 89.0) (non-commercial licence)", 63.2, "A", [("T2", 0.0172)], ["rf100"]),
        L("Grounding DINO, zero-shot, no training", 15.7, "A", [("T2", 0.2)], ["rf100p"], "speed assumed"),
        L("SAM 3, zero-shot, no training", 15.2, "A", [("T2", 0.3)], ["rf100"], "speed assumed"),
        A("Roboflow hosted, your fine-tuned RF-DETR-N (mAP50 85.0)", 57.7, "A", per1k(0.625), ["roboflow_price", "rf100"]),
        A("Roboflow hosted, your fine-tuned RF-DETR-M (mAP50 87.4)", 61.2, "A", per1k(0.94), ["roboflow_price", "rf100"]),
        A("Gemini 4 Argon, zero-shot (proxy: Gemini 2.5 Pro scored 11.6)", 11.6, "C", api("argon", "img_boxes"), ["rf100p", "vertex_price"]),
    ], note="On single easy domains small detectors pass 90 on mAP50 (see the evidence table); the 100-dataset average tops out at 89.0.")

    # ------------------------------------------------------------------ SEGMENTATION
    task("seg_general", "Segmentation, general (COCO instance masks)", "image", "mask AP", False, [
        L("YOLO26n-seg (2.7M)", 33.9, "A", [("T1", 0.053), ("T2", 0.0021)], ["yoloseg"]),
        L("YOLO26s-seg (10M)", 40.0, "A", [("T1", 0.118), ("T2", 0.0033)], ["yoloseg"]),
        L("YOLO26m-seg (24M)", 44.1, "A", [("T1", 0.328), ("T2", 0.0067)], ["yoloseg"]),
        L("RF-DETR Seg (preview, 432 px)", 44.3, "A", [("T2", 0.0056)], ["rfdetrseg"]),
        L("YOLO26x-seg (63M)", 47.0, "A", [("T1", 0.787), ("T2", 0.0164)], ["yoloseg"]),
        L("Mask2Former Swin-L (216M)", 50.1, "A", [("T2", 0.5)], ["m2f"], "speed assumed"),
        L("Mask DINO Swin-L", 54.5, "A", [("T2", 0.7)], ["maskdino"], "speed assumed"),
        A("fal.ai hosted SAM 3 (zero-shot; LVIS mask AP 48.5, a different test set)", None, "-", 0.005, ["fal_sam3", "sam3"]),
        A("Roboflow hosted SAM 3", None, "-", per1k(2.5), ["roboflow_price"]),
    ], note="Mask AP is not an accuracy. Nothing reaches 90; the best published score is about 55. Semantic segmentation tops out at 84.5 mIoU on Cityscapes and 63 on ADE20K.")

    task("seg_narrow", "Segmentation, narrow and fine-tuned (single object type)", "image", "Dice or F-measure, %", True, [
        L("EffiSegNet-B5, polyps (Kvasir-SEG)", 94.9, "A", [("T2", 0.02)], ["effiseg"], "speed assumed"),
        L("nnU-Net, brain tumour MRI (BraTS 2021)", 91.2, "A", [("T2", 5.0)], ["nnunet"], "one 3D scan; speed assumed"),
        L("BiRefNet, background removal (DIS-TE3; 96-98 on high-res salient sets)", 92.5, "A", [("T2", 0.2)], ["birefnet"], "speed assumed"),
        L("MedSAM2, polyp video frames (SUN)", 92.2, "A", [("T2", 0.1)], ["medsam2"], "speed assumed"),
        L("SAM 3 with 5 clicks, any object (SA-37 mIoU)", 85.1, "A", [("T2", 0.3)], ["sam3"], "speed assumed"),
        A("Gemini 2.5 Flash mask output (ReasonSeg gIoU, a different and harder test)", 30.6, "A", api("g25flash", "img_boxes"), ["reasonseg", "gemini_price"]),
        A("Photoroom background-removal API (no published score)", None, "-", 0.02, ["photoroom"]),
        A("fal.ai hosted SAM 3 (same model as the local SAM 3 row)", 85.1, "A", 0.005, ["fal_sam3", "sam3"]),
    ], note="Each row is a different dataset, so read the rows one at a time; the frontier flags are only indicative here.")

    # ------------------------------------------------------------------ INTENT
    task("intent", "Bank chat intent, 77 classes (Banking77)", "message", "accuracy, %", True, [
        L("ModernBERT-base fine-tuned (150M)", 94.0, "B", [("T1", 0.05), ("T2", 0.003)], ["modernbert77"], "third-party model card"),
        L("Qwen3.5-0.8B fine-tuned", 88.8, "B", [("T2", 0.05)], ["oumi"], "vendor blog"),
        L("Best of 41 open 7-9B LLMs, zero-shot", 70.8, "A", llm_cands("llm8", ["T2"], "classify"), ["llm41"]),
        A("GPT-6.1 Sol, zero-shot (proxy: GPT-5.4 scored 82.5)", 82.5, "C", api("sol", "classify"), ["oumi", "openai_price"]),
        A("Claude Opus 5.5, zero-shot (proxy: Opus 4.6 scored 81.3)", 81.3, "C", api("opus55", "classify"), ["oumi", "anth_price"]),
        A("GPT-6.1 Terra, zero-shot (proxy: GPT-5.4-mini scored 78.0)", 78.0, "C", api("terra", "classify"), ["oumi", "openai_price"]),
        A("GPT-6.1 Sol with 20 retrieved examples (proxy: GPT-4 scored 87.7 in 2023)", 87.7, "C", api("sol", "fewshot"), ["loukas", "openai_price"]),
        A("Claude Haiku 5.5 or GPT-6 Luna, zero-shot (no published score)", None, "-", api("luna", "classify"), ["anth_price", "openai_price"]),
    ])

    # ------------------------------------------------------------------ BANGLA SENTIMENT
    task("bn_sent2", "Bangla sentiment, clean 2-class (Motamot political)", "text", "accuracy, %", True, [
        L("BanglaBERT fine-tuned (110M)", 88.1, "A", [("T1", 0.05), ("T2", 0.003)], ["motamot"]),
        A("GPT-6 Luna or Claude Haiku 5.5, 15 examples (proxy: GPT-3.5 Turbo scored 94.0)", 94.0, "C", api("luna", "fewshot", bn_in=True), ["motamot", "openai_price"]),
        A("Gemini 3.8 Flash, 15 examples (proxy: Gemini 1.5 Pro scored 96.3)", 96.3, "C", api("g38flash", "fewshot", bn_in=True), ["motamot", "vertex_price"]),
        A("Gemini 3.8 Flash, no examples (proxy: Gemini 1.5 Pro scored 86.1)", 86.1, "C", api("g38flash", "classify", bn_in=True), ["motamot", "vertex_price"]),
    ], note="The API scores come from 2024 models tested on a few hundred items.")

    task("bn_sent3", "Bangla sentiment, noisy 3-class social media (MUBASE)", "text", "accuracy, %", True, [
        L("BanglaBERT fine-tuned (110M)", 69.1, "A", [("T1", 0.05), ("T2", 0.003)], ["mubase"]),
        L("BLOOMZ 7.1B, zero-shot", 62.8, "A", llm_cands("llm8", ["T2"], "classify", 2.0), ["mubase"]),
        A("GPT-6.1 Sol, 5 examples (proxy: GPT-4 scored 61.0)", 61.0, "C", api("sol", "classify", bn_in=True), ["mubase", "openai_price"]),
    ])

    # ------------------------------------------------------------------ BANGLA KNOWLEDGE
    bn = dict(bn_in=True)
    task("bn_know", "Bangla knowledge questions (Global-MMLU-Lite, Bengali)", "question", "accuracy, %", True, [
        A("Claude Opus 5", 95.0, "B", api("opus5", "mcq", **bn), ["gmmlu", "anth_price"]),
        A("Claude Opus 5.5 (proxy: Opus 4.8 scored 95.8, Opus 5 scored 95.0)", 95.0, "C", api("opus55", "mcq", **bn), ["gmmlu", "anth_price"]),
        A("Gemini 3.5 Flash", 94.8, "B", api("g35flash", "mcq", **bn), ["gmmlu", "vertex_price"]),
        A("Gemini 2.5 Flash", 91.0, "B", api("g25flash", "mcq", **bn), ["gmmlu", "gemini_price"]),
        A("Gemma 4 31B, hosted on OpenRouter", 90.5, "B", api("gemma31", "mcq", **bn), ["gmmlu", "openrouter"]),
        A("Gemini 3.5 Flash-Lite", 86.5, "B", api("g35lite", "mcq", **bn), ["gmmlu", "vertex_price"]),
        A("Gemma 4 26B-A4B, hosted on OpenRouter", 83.1, "B", api("gemma26", "mcq", **bn), ["gmmlu", "openrouter"]),
        A("Gemma 3 27B, hosted on OpenRouter", 75.0, "B", api("gemma3_27", "mcq", **bn), ["gmmlu", "openrouter"]),
        L("Gemma 4 31B on your own box", 90.5, "B", llm_cands("dense30", ["T4", "T3", "T5"], "mcq", 2.0), ["gmmlu", "gemma4"]),
        L("Gemma 4 26B-A4B on your own box", 83.1, "B", llm_cands("moe30", ["T4", "T3"], "mcq", 2.0), ["gmmlu", "gemma4"]),
        L("Gemma 3 4B on your own box", 68.0, "B", llm_cands("llm8", ["T2"], "mcq", 2.0), ["gmmlu"]),
    ], note="All scores come from an aggregator page. About 400 questions, so each score is plus or minus 2 to 3 points.")

    # ------------------------------------------------------------------ RECEIPTS, FORMS, PARSING
    task("receipt_clean", "Receipts, clean scans, all fields (CORD F1; SROIE field accuracy)", "receipt", "F1 or field accuracy, %", True, [
        L("LayoutLMv3-base fine-tuned (133M) + OCR step", 96.6, "A", [("T1", 1.5), ("T2", 0.3)], ["layoutlmv3"], "CORD F1; speed assumed"),
        L("LayoutLMv3-large fine-tuned (368M) + OCR step", 97.5, "A", [("T2", 0.4)], ["layoutlmv3"], "CORD F1; speed assumed"),
        A("Qwen3.8-Max (proxy: Qwen3-VL-235B scored 93.0 on SROIE, vendor test)", 93.0, "C", api("qwenmax", "img_fields"), ["imagetotable", "openrouter"]),
        A("GPT-6.1 Terra (proxy: GPT-5-mini scored 87.7 on SROIE)", 87.7, "C", api("terra", "img_fields"), ["imagetotable", "openai_price"]),
        A("General LLM with 3 examples (2025 study: 80.9 CORD)", 80.9, "C", api("sol", "img_fields"), ["imagetotable"]),
        A("Claude Haiku 5.5 or GPT-6 Luna (no published score)", None, "-", api("luna", "img_fields"), ["anth_price", "openai_price"]),
    ], note="CORD F1 and SROIE field accuracy are different measures on different receipts.")

    task("receipt_hard", "Receipts, hard real-world photos with reasoning (ReceiptBench)", "receipt", "F1 x 100", True, [
        L("Qwen3-VL-8B fine-tuned", 79.5, "A", [("T2", 2.0)], ["receiptbench"], "speed assumed"),
        L("Qwen3-VL-4B fine-tuned", 77.9, "A", [("T2", 1.2)], ["receiptbench"], "speed assumed"),
        L("PaddleOCR-VL (0.9B), no fine-tune", 63.4, "A", [("T2", 1.0)], ["receiptbench"], "speed assumed"),
        A("Gemini 3.1 Pro (proxy: Gemini-3-Pro scored 73.7)", 73.7, "C", api("g31pro", "img_fields"), ["receiptbench", "gemini_price"]),
        A("GPT-6.1 Sol (proxy: GPT-5 scored 70.8)", 70.8, "C", api("sol", "img_fields"), ["receiptbench", "openai_price"]),
    ])

    task("forms", "Forms, printed (FormNLU printed set; FUNSD)", "form", "F1, %", True, [
        L("LXMERT fine-tuned (FormNLU printed 94.2; handwritten 82.8)", 94.2, "A", [("T2", 0.4)], ["david"], "speed assumed"),
        L("LayoutLMv3-large fine-tuned (FUNSD 92.1)", 92.1, "A", [("T2", 0.4)], ["layoutlmv3"], "speed assumed"),
        L("LayoutLMv3-base fine-tuned (FUNSD 90.3)", 90.3, "A", [("T1", 1.5), ("T2", 0.3)], ["layoutlmv3"], "speed assumed"),
        A("GPT-6.1 Sol, zero-shot (proxy: GPT-4o scored 59.9 printed, 49.2 handwritten)", 59.9, "C", api("sol", "img_fields"), ["david", "openai_price"]),
    ], note="No form with handwriting reaches 90 (best 88.8).")

    task("parse", "Document parsing, page to text and tables (OmniDocBench v1.5)", "page", "overall score, 0-100", True, [
        L("PaddleOCR-VL-1.5 (0.9B)", 94.5, "A", [("T2", 1.0)], ["paddle15"], "speed assumed"),
        L("MinerU 2.5 (1.2B)", 90.7, "A", [("T2", 1.2)], ["paddle15"], "speed assumed"),
        L("dots.ocr (3B)", 88.4, "A", [("T2", 2.0)], ["paddle15"], "speed assumed"),
        L("Qwen3.8-27B on your own box", 91.1, "B", llm_cands("dense30", ["T4", "T3", "T5"], "page"), ["qwen27card"]),
        A("Qwen3.8-27B, hosted on OpenRouter", 91.1, "B", api("qwen27", "page"), ["qwen27card", "openrouter"]),
        A("Qwen3.8-Max", 92.1, "B", api("qwenmax", "page"), ["benchlm_omni", "openrouter"]),
        A("Gemini 3.1 Pro (proxy: Gemini-3 Pro scored 90.3)", 90.3, "C", api("g31pro", "page"), ["paddle15", "gemini_price"]),
        A("Claude Opus 5.5 (proxy: Opus 4.5 scored 87.7)", 87.7, "C", api("opus55", "page"), ["benchlm_omni", "anth_price"]),
        A("GPT-6.1 Sol (proxy: GPT-5.2 scored 85.5)", 85.5, "C", api("sol", "page"), ["paddle15", "openai_price"]),
        A("Mistral OCR 3 (an earlier Mistral OCR scored 78.8)", 78.8, "C", per1k(2.0), ["paddle15", "mistralocr"]),
        A("Google Document AI OCR (no published score)", None, "-", per1k(1.5), ["docai"]),
        A("AWS Textract text detection (no published score)", None, "-", per1k(1.5), ["textract"]),
    ], note="English and Chinese pages. No Bangla.")

    task("bn_htr", "Bangla handwriting OCR (BN-HTRd)", "page line set", "characters right, % (100 minus CER)", True, [
        L("GraDeT-HTR (87M)", 93.8, "A", [("T1", 2.0), ("T2", 0.3)], ["gradet"], "speed assumed; word accuracy 85.8"),
        A("Gemini 2.5 Flash", 80.6, "A", api("g25flash", "page", bn_out=True), ["gradet", "gemini_price"], "word accuracy 67.5"),
    ], note="Printed Bangla: BornoDrishti (86M) reads 94.7% of printed words right; Tesseract 73.5%.")

    # ------------------------------------------------------------------ DEFECT QC
    task("defect", "Surface defect check (MVTec AD)", "image", "image AUROC, % (not an accuracy)", False, [
        L("EfficientAD-S", 98.8, "A", [("T2", 0.0022)], ["efficientad"]),
        L("EfficientAD-M", 99.1, "A", [("T2", 0.0045)], ["efficientad"]),
        L("PatchCore", 99.1, "A", [("T2", 0.032)], ["dinomaly", "efficientad"]),
        L("Dinomaly", 99.6, "A", [("T2", 0.03)], ["dinomaly"], "speed assumed"),
        L("AnomalyGPT, 7B vision-language model (accuracy 93.3)", 97.4, "A", llm_cands("llm8", ["T2"], "img_label"), ["anomalygpt"]),
        A("GPT-6.1 Sol (proxy: GPT-4o answered 74.9% of MMAD questions right)", 74.9, "C", api("sol", "img_label"), ["mmad", "openai_price"]),
    ], note="AUROC measures ranking, not right-or-wrong. On real Bangladeshi fabric photos the best published F1 is 0.83.")

    # ------------------------------------------------------------------ RAG
    task("rag", "Grounded answers from retrieved text, English (Vectara HHEM)", "question", "answers that stay faithful to the source, %", True, [
        A("Gemini 2.5 Flash-Lite", 96.7, "B", api("g25lite", "rag"), ["hhem", "gemini_price"]),
        A("Gemma 3 12B, hosted on OpenRouter", 95.6, "B", api("gemma3_12", "rag"), ["hhem", "openrouter"]),
        A("Llama 3.3 70B, hosted on OpenRouter", 95.9, "B", api("llama70", "rag"), ["hhem", "openrouter"]),
        A("Gemma 4 26B-A4B, hosted on OpenRouter", 94.8, "B", api("gemma26", "rag"), ["hhem", "openrouter"]),
        A("Gemma 4 31B, hosted on OpenRouter", 92.6, "B", api("gemma31", "rag"), ["hhem", "openrouter"]),
        A("Gemini 3.1 Pro (preview)", 89.6, "B", api("g31pro", "rag"), ["hhem", "gemini_price"]),
        A("Claude Sonnet 5.5 (proxy: Sonnet 4.6 scored 89.4)", 89.4, "C", api("sonnet55", "rag"), ["hhem", "anth_price"]),
        A("Claude Opus 5.5 (proxy: Opus 4.7 scored 88.0)", 88.0, "C", api("opus55", "rag"), ["hhem", "anth_price"]),
        L("Qwen3 8B on your own box", 95.2, "B", llm_cands("llm8", ["T2"], "rag"), ["hhem"]),
        L("Gemma 3 12B on your own box", 95.6, "B", llm_cands("llm12", ["T2"], "rag"), ["hhem"]),
        L("Gemma 4 26B-A4B on your own box", 94.8, "B", llm_cands("moe30", ["T4", "T3"], "rag"), ["hhem"]),
        L("Gemma 4 31B on your own box", 92.6, "B", llm_cands("dense30", ["T4", "T3", "T5"], "rag"), ["hhem"]),
    ], note="This measures whether the answer sticks to the retrieved text, not whether retrieval found the right text. No Bangla score at this level exists.")

    # ------------------------------------------------------------------ AGENTS
    task("code_agent", "Coding agent (SWE-bench Pro)", "task", "tasks solved, %", True, [
        A("Claude Fable 5.2", 93.0, "B", api_agent_code("fable52"), ["swepro", "anth_price"]),
        A("Claude Opus 5.5", 89.9, "B", api_agent_code("opus55"), ["swepro", "anth_price"]),
        A("Claude Sonnet 5.5", 81.3, "B", api_agent_code("sonnet55"), ["swepro", "anth_price"]),
        A("Qwen3.8-Max", 67.7, "B", api_agent_code("qwenmax"), ["swepro", "openrouter"]),
        A("Qwen3.8-27B, hosted on OpenRouter", 61.7, "B", api_agent_code("qwen27"), ["swepro", "openrouter"]),
        L("Qwen3.8-27B on your own box", 61.7, "B", agent_code_cands("dense30", ["T4", "T3", "T5"]), ["swepro"]),
        L("Ornith-1.5-35B-A3B on your own box", 59.6, "B", agent_code_cands("moe30", ["T4", "T3"]), ["swepro"]),
        L("Qwen3.6-35B-A3B on your own box", 49.5, "B", agent_code_cands("moe30", ["T4", "T3"]), ["swepro"]),
    ], note="Scores are mostly vendor self-reports. One task here is 33 model calls and 2.3M tokens, 94% of them cached.")

    task("term_agent", "Terminal agent (Terminal-Bench 4.1, official board)", "task", "tasks solved, %", True, [
        A("Claude Opus 5.5 (max effort)", 65.8, "A", api_agent_code("opus55"), ["tbench", "anth_price"]),
        A("Claude Sonnet 5.5 (max effort)", 63.9, "A", api_agent_code("sonnet55"), ["tbench", "anth_price"]),
        A("GPT-6.1 Sol (max effort)", 60.9, "A", api_agent_code("sol"), ["tbench", "openai_price"]),
        A("GLM-5.3 (max effort)", 41.2, "A", api_agent_code("glm53"), ["tbench", "zai_price"]),
        A("GLM-5.3-Flash (no reasoning)", 35.5, "A", api_agent_code("glmflash"), ["tbench", "zai_price"]),
        A("Qwen3.8-Max (max effort)", 27.0, "A", api_agent_code("qwenmax"), ["tbench", "openrouter"]),
        A("Gemini 3.8 Flash (high effort)", 18.2, "A", api_agent_code("g38flash"), ["tbench", "vertex_price"]),
    ], note="Costs use the coding-agent token profile, with no extra reasoning tokens; max effort can cost about 10 times more. No open model small enough for the six machine tiers has a score on this board.")

    task("cua", "Computer-use agent (OSWorld-Verified)", "task", "tasks solved, %", True, [
        A("Qwen3.8-Max", 86.1, "B", api_agent_code("qwenmax"), ["osworld", "openrouter"]),
        A("Claude Fable 5.2 (proxy: Fable 5 scored 85)", 85.0, "C", api_agent_code("fable52"), ["osworld", "anth_price"]),
        A("Qwen3.8-27B, hosted on OpenRouter", 84.3, "B", api_agent_code("qwen27"), ["osworld", "openrouter"]),
        L("Qwen3.8-27B on your own box", 84.3, "B", agent_code_cands("dense30", ["T4", "T3", "T5"]), ["osworld"]),
        L("Holo3-35B-A3B on your own box", 82.6, "B", agent_code_cands("moe30", ["T4", "T3"]), ["osworld"]),
        L("UI-Mate-9B on your own box", 66.2, "B", agent_code_cands("llm12", ["T2"]), ["osworld"]),
    ], note="Scores are vendor self-reports under different test set-ups. Costs use the coding-agent token profile because no token count is published for this benchmark.")


def stt_bn_options(sp, rows):
    """rows supplied by build.py after the follow-up research."""
    return rows

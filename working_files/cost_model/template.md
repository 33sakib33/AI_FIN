# Lowest-cost model above a quality bar: API or your own machine?

Bangladesh context. Prices in US dollars ($1 = Tk 123.75). Data collected 10 November 2026. This file extends the 9 November draft "Local box or API? Feasibility per task and overall". It is written so that someone else can lift its tables, numbers and references into a paper. The companion file `options_costs.csv` holds every option at every volume, with its monthly bill and frontier flag.

---

## 0. The answer in brief

For each task we ask one question: **which model gives at least 90% quality for the least money, and does the answer change with the number of tasks a month?** Where nothing reaches 90, we show the cost-quality frontier instead, so the reader can see the best trade on offer.

1. **Narrow tasks with a fixed set of answers are won by small trained models on cheap machines.** This covers intent labels, crop-disease and digit classes, printed forms, Bangla handwriting, single-object segmentation and general image classification. A small open model clears 90 and no API has a published score at 90 on these. The models run on a $929 mini PC (about $27 a month all-in) or a $2,283 desktop with a 16 GB graphics card (about $73 a month). The bill stays flat at that level up to roughly a million tasks a month.
2. **Where a cheap API also passes, the API wins at low volume and the box wins at high volume.** The box becomes cheaper above about 4,000 clean receipts, 46,000 document pages, 142,000 minutes of English audio, 290,000 grounded questions, or 9.5 million Bangla knowledge questions a month.
3. **The cheapest passing API is usually an open model hosted by a third party, not a frontier model.** Gemma 4 31B on OpenRouter answers Bangla knowledge questions at 90.5% for $0.10 per 1,000 questions. Claude Opus 5.5 costs $4.40 for about 95%. Whisper large-v3-turbo on DeepInfra transcribes English at $0.20 per 1,000 minutes.
4. **Nothing reaches 90 on these tasks:** Bangla speech-to-text (best independent result 82% of words right), noisy Bangla sentiment (69%), hard receipt photos (79.5), terminal agents (66%) and computer-use agents (86%). General object detection and segmentation are scored on metrics that top out at 55 to 66 for any model. Fine-tuned detectors average 89.0 on the more lenient mAP50 across 100 domains, and pass 90 on single easy domains.
5. **Coding agents:** only Claude Fable 5.2 has a score above 90 (93%, a vendor self-report), at about $2.17 a task. An open 27B model on your own box solves 62% for about $0.03 to $0.04 a task. Both sit on the frontier.
6. **Hardware has become much dearer.** On Amazon an RTX 5090 averages $8,390 (launch price $1,999), an RTX 5060 Ti 16 GB $896 (launch $429), and 32 GB of DDR5 memory about $494 (about $90 in mid-2025). This is why the cheapest machine that holds each model matters.
7. **Three multipliers move the API bill but hardly move the box bill:** Bangla text (about 2 times the tokens), RAG (3.5 to 11 times the tokens of a chat turn) and agent loops (4 times for a light agent, about 1,400 times for a coding agent, which is about 100 times in dollars after caching).

### Master table: lowest-cost option at or above 90

Costs are USD per 1,000 tasks (per 1,000 minutes for speech). "T1" to "T6" are the machine tiers in Section 3.2. The last column is the monthly volume above which your own box is cheaper than the cheapest API that also passes.

{{frag:master}}

How to read it: a local cost of "$2.67 (T1)" at 10k a month means one T1 machine costs about $26.70 a month and handles 10,000 tasks, so each 1,000 tasks cost $2.67. The same machine at 100k a month gives $0.267. An API cost does not change with volume.

---

## 1. What changed against the 9 November draft

- **One bar of 90% for every task** (the draft used 95% and 97%).
- **Dollars, and a simpler local cost:** hardware price spread over 36 months plus electricity. The draft also counted loan interest, repairs and a share of a sysadmin. Section 3.3 shows how to add them back.
- **Six machine tiers with November 2026 prices**, each the cheapest machine found that holds a class of model. The draft's three boxes were priced before the latest rises.
- **New tasks:** speech-to-text (English and Bangla), image classification, object detection, segmentation, grounded answers (RAG) and computer-use agents.
- **Every number in the draft was checked again against its source.** Section 8 lists the ones that did not hold.
- **Token sizes now depend on the kind of task** (a classification is 600 tokens in and 20 out, not a full chat turn). Agent tasks use a measured profile.
- **A cost-quality frontier for every task.**

## 2. Words used

- **Local route (own box).** You buy a machine and run an open model on it. You pay for hardware and electricity. Tokens are free.
- **API route.** You send each task to a hosted model and pay per token, per image, per page or per minute.
- **Hosted open model.** An open model (Gemma, Qwen, Whisper) that a third party runs for you and sells per token. It is an API route with the same quality as running the model yourself.
- **Fine-tuned.** The model was trained further on solved examples of the task. **Zero-shot** means it got instructions only. **Few-shot** means it also got a handful of solved examples in the prompt.
- **Token.** The unit that models read and bill. English is about 1.2 tokens per word.
- **Bangla token multiplier.** How many tokens Bangla needs compared with the same content in English. We use 2.0 for API tokenizers {{ref:tokprem}}.
- **Quality bar.** 90 on the task's own percentage measure.
- **Usage tier.** Tasks per month: 1k, 10k, 100k, 1M, 10M.
- **Pareto frontier.** The set of options where you cannot get more quality without paying more. An option is off the frontier when another option is at least as good and at least as cheap. The frontier changes with volume, because the box gets cheaper per task as volume grows and the API does not.
- **Break-even.** The monthly volume at which the box's bill equals the API's bill.
- **Metrics.** *Accuracy*: share of answers right. *WER*: word error rate in speech; 10% WER is 90% of words right. *CER*: the same for characters. *F1* and *Dice*: 0 to 100 scores that balance misses and false alarms. *mAP50-95* and *mask AP*: strict detection and segmentation scores; they are not accuracies and the best models score 55 to 66. *mAP50*: a more lenient detection score. *AUROC*: how well a detector ranks bad items above good ones; not an accuracy.
- **Evidence grades** (column "Evidence" in every task table):
  - **A** = this exact model, tested in an independent paper or on an official benchmark page.
  - **B** = this exact model, but the score is a vendor's own report or comes from an aggregator page.
  - **C** = stand-in. The current API model has no published score on this test. The score shown is from an older model of the same family, named in the row. Treat it as a rough guide.

## 3. Method

### 3.1 Picking the options

For each task we list the smallest local models with the best published scores, the hosted versions of open models, and the current API models. Only models on sale in November 2026 are priced. Retired or retiring models are not priced (for example Claude Sonnet 4.5 retires on 30 November 2026, Gemini 2.0 Flash was shut down in June 2026, gpt-4o-transcribe is marked deprecated, Kimi K2 retires in December 2026) {{ref:anth_dep,gemini_price}}. Where only an old model was tested, the row is graded C.

### 3.2 The six machine tiers

Each tier is the cheapest machine we found that holds a class of model.

{{frag:tiers}}

Parts behind each total:

{{frag:tierparts}}

Where the prices come from:

- **Graphics cards:** Amazon listings, read through two listing trackers because Amazon pages cannot be read directly by our tools {{ref:gpuprix,vcp}}. RTX 5060 Ti 16 GB: 4 listings, $800 to $1,033, average $896. RTX 5090: 5 listings, $7,550 to $8,800, average $8,390. RTX PRO 4500 32 GB and RTX PRO 6000 96 GB: one Amazon listing each ($4,650 and $17,690). Another tracker puts the PRO 6000 at $16,343 on average {{ref:gpupoet}}.
- **Mini PC (T1):** 5 Amazon prices from $829 to $1,099 {{ref:minipc}}. **Ryzen AI Max+ 395 machine (T4):** 4 listings from $3,449 to $3,919, one of them on Amazon {{ref:strix}}.
- **Other parts:** Best Buy, Newegg and B&H pages, not Amazon {{ref:parts}}. Listings per part: 32 GB memory 4 ($380 to $570), 64 GB memory 3, 128 GB memory 1, 1 TB SSD 2, 2 TB SSD 3, B650 board 5, X870E board 4, TRX50 board 1, 750 W supply 5, 1000 W supply 4, 1600 W supply 2, case 5, cooler 2 to 3, each CPU 1.
- **The target of 4 to 5 Amazon listings per item was met for the RTX 5060 Ti, the RTX 5090 and the mini PC.** It was not met for the two PRO cards (one listing each) or for the non-GPU parts (other retailers). T3, T5 and T6 totals could be off by 10% or more.
- **Power:** T2 is a measured whole-system figure {{ref:club386}}. T5 is a measured figure on a larger test rig {{ref:storagereview}}. T4 is a reported figure {{ref:strixpower}}. T3 is the T2 idle figure plus the card's rated power. T1 and T6 are assumed.

Prices have risen sharply. Against launch prices: RTX 5060 Ti 16 GB $896 against $429, RTX 5070 Ti $1,765 against $749, RTX 5080 $2,415 against $999, RTX 5090 $8,390 against $1,999. A 32 GB DDR5 kit is about $494 against about $90 in mid-2025 {{ref:ramtrend}}. Prices also differ a lot between shops: the cheapest US listing for an RTX 5090 is $6,919 on one index and $3,340 at Walmart {{ref:toms_gpu,techinsider}}.

Bangladesh shop prices on the same day: RTX 5060 Ti 16 GB Tk 122,000 ($986), RTX 5080 Tk 265,900 ($2,149), RTX 5090 Tk 699,900 ($5,656, out of stock) {{ref:startech}}. So Dhaka prices are within about 10% of Amazon for the small card and below Amazon for the large ones.

Other machines priced but not used as tiers:

| Machine | Memory | Price (USD) | Why not a tier |
|---|---|---|---|
| RTX 5070 Ti | 16 GB | 1,765 (7 Amazon listings) | Same memory as the 5060 Ti at twice the price |
| RTX 5080 | 16 GB | 2,415 (5 Amazon listings) | Same memory; about twice the speed for 2.7 times the card price. Two T2 boxes are cheaper |
| RTX 5090 desktop | 32 GB | {{frag:t3f_price}} for the whole machine | Same memory as T3 for $3,800 more. About 1.8 times faster, so worth a look only when one T3 box is full |
| Radeon AI PRO R9700 | 32 GB | 2,630 (1 listing) | Cheapest 32 GB card. Not used because the measured serving speeds in this file are all on NVIDIA cards |
| RTX PRO 5000 | 48 / 72 GB | 7,985 / 9,400 (1 listing each) | Sits between T3 and T5; no measured speeds found |
| NVIDIA DGX Spark class | 128 GB shared | 6,293 (4 listings, none on Amazon) | Same job as T4 at 1.7 times the price {{ref:dgx}} |
| Mac mini M6 | 16 / 24 / 32 GB | 900 / 1,100 / 1,300 (launch list) | Cheap and holds up to 12B models; no measured speeds on current models {{ref:apple}} |
| Mac Studio M5 Max / Ultra | 36 to 256 GB | 2,500 to about 9,500 | Alternative to T4 and T5 for single users |

### 3.3 Local cost

Monthly cost = boxes × (machine price ÷ 36) + electricity.

- Taka figures use Tk 123.75 per dollar, the latest Bangladesh Bank rate sheet (26 October 2026) {{ref:bb}}.
- Electricity = (busy hours × busy watts + idle hours × idle watts) ÷ 1,000 × ${{frag:kwh_usd}} per kWh. The tariff is Tk 15.36 per kWh, the lower commercial band {{ref:berc}}. The upper band is Tk 18.40. The machine is on all 730 hours of the month.
- Seconds of machine time per task come from published speed measurements where they exist and from stated assumptions where they do not (Section 9).
- One box is full at 70% busy. Above that, another box is added.
- When more than one tier can run a model, the model picks the tier with the lowest monthly bill at each volume. A slow, cheap machine wins at low volume and a fast one at high volume.
- **Left out on purpose:** loan interest, repairs, staff time, a UPS (about $235), labelling data for fine-tuning, internet, and any Bangladesh import or retail mark-up. Adding a 36-month loan at 11.83% a year and 12% a year for repairs, as in the earlier draft, raises the hardware line by about 55% (about 19% for the loan and 36% for repairs).
- **Each task is charged a whole box.** If one box runs several tasks, they share its cost. See Section 7.

### 3.4 API prices used

USD per million tokens, read on 10 November 2026 {{ref:anth_price,openai_price,vertex_price,gemini_price,openrouter,zai_price}}.

{{frag:apiprices}}

Notes:

- Claude Haiku 5.5's $0.10 / $0.50 applies to prompts up to 100,000 tokens. Longer prompts cost 5 times more {{ref:anth_price}}.
- Gemini 3.8 Flash doubles to $1.50 / $7.50 on 1 January 2027. Gemini 4 Argon doubles to $4 / $20 on 1 December 2026 {{ref:vertex_price}}.
- Gemini 3.5 Flash is listed on the Vertex AI page. A second check did not find it on the AI Studio pricing page.
- Hosted open models have many sellers on OpenRouter at different prices. Gemma 4 31B runs from $0.10 / $0.34 to $0.75 / $1.00 across about 18 listings. We use the cheapest provider and show the higher listing from the first pass in brackets. Section 6.3 shows what the higher listing does to the break-even.
- Batch APIs are about half price where offered. Volume discounts, taxes, card fees and currency spread on foreign payments are not included.

### 3.5 Tokens per task

{{frag:profiles}}

An image is about 1,000 to 1,300 tokens on the three big APIs {{ref:imgtokens}}. Reasoning ("thinking") tokens are not included. At high reasoning effort the output can grow several-fold: Claude Opus 5.5 costs $0.98 per benchmark task at low effort and $10.04 at maximum effort {{ref:aa_v5}}.

### 3.6 Usage tiers

1k, 10k, 100k, 1M and 10M tasks a month. For scale: 10k a month is about 330 a day, and 10M a month is about 4 a second all day.

### 3.7 The frontier

At each volume, an option is on the frontier if no other option is both at least as good and at least as cheap. Options with no published score cannot be placed on the frontier and are marked "n/a".

### 3.8 How to read a task table

- **Quality** is on the task's metric. Bold means at or above 90 on a percentage measure.
- **1k to 10M** are USD per 1,000 tasks at that monthly volume. For local rows the tier is in brackets, with the number of boxes if more than one.
- **On the frontier at** lists the volumes where the option is on the frontier.
- Under each table: the lowest-cost option at or above 90, the frontier from cheapest to best at three volumes (cost per 1,000 and score in brackets), and the break-even.

---

## 4. Multipliers: Bangla, RAG and agent loops

### 4.1 Bangla

Cost of one chat turn (1,200 tokens in, 400 out), USD per 1,000 turns, as the Bangla multiplier rises:

{{frag:bangla}}

- The API bill rises in step with the multiplier. The box bill moves by about 3% across the whole range, because it is almost all fixed cost.
- 2.0 is the measured range for clean Bangla on GPT-4o's tokenizer (1.79 to 2.11). Mixed Bangla-English text is 1.56 {{ref:tokprem}}.
- Open models can be much worse: 4.5 on the Qwen2.5 tokenizer {{ref:tokprem}} and 7.8 tokens per Bangla word on Llama 3.2 {{ref:titullm}}. On your own box this costs time and context length, not money.
- No Bangla figure was found for the Claude, Gemini or Gemma tokenizers. Claude models from Opus 4.7 on use a tokenizer that gives 1.0 to 1.35 times more tokens than before on the same text {{ref:willison}}. Measure this on your own text before quoting it.

### 4.2 RAG and agent loops on APIs

USD per 1,000 tasks, English:

{{frag:mult}}

- **RAG.** Retrieved text is extra input. Five chunks of 800 tokens make a task 3.5 times a chat turn in tokens; twenty chunks make it 11 times. Anthropic reports that twenty chunks worked best in its tests {{ref:anth_ctx}}. The search itself is cheap: embedding APIs cost $0.02 to $0.20 per million tokens and open embedding models run on T1 or T2 for nothing {{ref:embed}}.
- **Agentic search.** When the model decides how many searches to run, tokens per question vary from about 15,000 at low effort to 1.3 million at high effort {{ref:deepresearch}}.
- **Light agents.** Anthropic reports that an agent uses about 4 times the tokens of a chat, and a multi-agent system about 15 times {{ref:anth_multi}}.
- **Coding agents.** The measured profile is 33 model calls, 2.27 million input tokens of which 94% are served from cache, and 17,200 output tokens per solved task {{ref:codex_traces}}. That is about 1,400 times a chat turn in tokens. Cached input is billed at 5 to 10% of the normal input price {{ref:anth_cache}}. With cache pricing the task is about 100 times a chat turn in dollars (Claude Sonnet 5.5: $0.65 a task against $0.0064 a chat turn). Without caching it would be over 700 times. A separate study found $1.86 per agent task against $0.023 per chat task, a ratio of 81, and up to 30 times spread between runs of the same task {{ref:bai}}.
- All agent rows in this file use the coding-agent profile, because it is the only one with published token counts.

### 4.3 The same tasks on your own box

Gemma 4 31B or Qwen3.8 27B, USD per 1,000 tasks. The last row is an 8B model for comparison.

{{frag:mult_local}}

Reading: on a box, RAG and light agents cost almost nothing extra until the box is full. A coding agent fills a T3 box at about 7,000 tasks a month, so its cost settles near $26 per 1,000 tasks, against $649 on Claude Sonnet 5.5 and $105 on a hosted copy of the same open model.

---

## 5. New tasks

### 5.1 Speech to text, English

{{frag:table:stt_en}}

{{frag:pick:stt_en}}

Frontier (cheapest to best):
{{frag:front:stt_en}}

{{frag:be:stt_en}}

- Of 62 models on the Artificial Analysis board, 59 are under 10% word error on English {{ref:aa_stt}}. So the bar does not separate them; price does.
- The cheapest API is a hosted copy of an open model. DeepInfra lists Whisper large-v3-turbo at $0.0002 a minute {{ref:stt_prices}}.
- 142,000 minutes a month is about 79 hours of audio a day. Below that, use the API.
- Parakeet and Canary-Qwen do not support Bangla {{ref:parakeet,canary}}.

### 5.2 Speech to text, Bangla

{{frag:table:stt_bn}}

{{frag:pick:stt_bn}}

Frontier (cheapest to best):
{{frag:front:stt_bn}}

- **By words right, nothing passes.** The best independent API result is Sarvam at 81.8% on short clean clips {{ref:riverborn}}. On six other Bengali test sets, a free open model (IndicConformer, 77.3%) is level with Gemini 3 Flash (75.3%) and Sarvam's Saaras v3 (75.0%) {{ref:sravaani}}.
- **By characters right, two APIs pass:** Sarvam 93.1% and Soniox 91.9% on the same clips {{ref:riverborn}}. Bangla has many valid spellings of one word, so word scores are harsh. If your use tolerates spelling variants, these two are the candidates at $5.17 and $2.00 per 1,000 minutes.
- **The two best local scores (83.8 and 84.7) come from tests close to the training data** {{ref:dlsprint,arijitx}}. A third fine-tuned model reports 85.6% on a similar mix {{ref:w2vbert}}. Expect less on your own audio.
- **Whisper large-v3 without Bangla fine-tuning gets 28% of words right** {{ref:riverborn}}. Do not use it as it comes.
- Vendor claims below 10% word error exist (ElevenLabs reports 8.1% on FLEURS; a report it commissioned uses a lenient word-error measure) {{ref:eleven_bn}}. They are not used here.
- To reach the bar: fine-tune an open model on your own audio and test it on held-out recordings (Section 9.2).

### 5.3 Image classification

**General (1,000 everyday classes):**

{{frag:table:cls_general}}

{{frag:pick:cls_general}}

Frontier (cheapest to best):
{{frag:front:cls_general}}

- One model in the timm table passes 90: EVA02-Large, 305M parameters {{ref:timm}}. It fits T2.
- On one box, a bigger model costs almost the same as a smaller one until volume is very high. So pick by accuracy, then check the box can keep up.
- Models that need no training (SigLIP 2, PE-Core) reach 84 to 85 {{ref:siglip2,pecore}}.
- No current API model has a published ImageNet score. In 2024, GPT-4 Turbo scored 60.6 and Claude 3 scored 51.1 {{ref:zhang24}}. Google and AWS label APIs cost $1.00 to $1.50 per 1,000 images, return their own generic labels and publish no accuracy {{ref:gvision,rekog}}.

**Narrow (your own classes, fine-tuned):**

{{frag:table:cls_narrow}}

{{frag:pick:cls_narrow}}

More published results for small fine-tuned classifiers. All run on T1.

| Task | Model | Accuracy, % | Source |
|---|---|---|---|
| Rice leaf disease, Bangladesh field photos, 4 classes | EfficientNet-V2 (MobileNet-V2) | 91.5 (89.8) | {{ref:ricebd}} |
| Crop leaves, lab photos (PlantVillage) | ResNet-50 fine-tuned, 26M | 96.9 | {{ref:plantgpt}} |
| Bangla handwritten characters, 84 classes | small CNNs and ResNets | 95.1 to 97.2 | {{ref:banglalekha}} |
| Bangla handwritten digits (NumtaDB) | EfficientNetB0 | 96 | {{ref:numtadb}} |
| Chest X-ray, pneumonia or not | 388k-parameter CNN | 94.2 | {{ref:pneumo}} |
| Flowers-102 / Pets / CIFAR-10 | DINOv2 ViT-S, frozen, one trained layer on top, 21M | 99.6 / 95.1 / 97.7 | {{ref:dinov2}} |
| Food-101 / CIFAR-100 | DINOv2 ViT-B, frozen, one trained layer on top, 86M | 92.8 / 91.3 | {{ref:dinov2}} |
| Flowers-102, API with no training | GPT-4 Turbo (2024) | 79.9 | {{ref:zhang24}} |

Reading: on narrow image classes a small fine-tuned model passes 90 and the API route has no published pass. Field photos score lower than lab photos (91.5 against 96.9), so test on photos from the place of use.

### 5.4 Object detection

**General (80 everyday classes):**

{{frag:table:det_general}}

{{frag:pick:det_general}}

Frontier (cheapest to best):
{{frag:front:det_general}}

**Narrow (your own classes, fine-tuned), averaged over 100 domain datasets:**

{{frag:table:det_narrow}}

{{frag:pick:det_narrow}}

Frontier (cheapest to best):
{{frag:front:det_narrow}}

Single-domain results, where 90 is reached on the lenient measures:

| Domain | Model | mAP50 | mAP50-95 | Precision / recall | Source |
|---|---|---|---|---|---|
| Helmets and safety gear | YOLO11x | 96.9 | 70.9 | 90.9 / 90.8 | {{ref:ppe}} |
| Bangladeshi vehicles, 15 classes (Poribohon-BD) | YOLOv9-C, 25M | 93.4 | 73.2 | 92.1 / 86.2 | {{ref:poribohon}} |
| Bangla licence plates | YOLOv8m | not reported | not reported | 99.4 / 96.3 (recall 89.1 on outside CCTV images) | {{ref:plate}} |
| Faces, easy / hard (WIDER FACE) | YOLOv5n-Face, 1.7M | 93.6 / 80.5 (AP) | | | {{ref:wider}} |
| Bangladesh urban vehicles, harder set | YOLOv11x | 63.7 | 43.8 | 61.9 / 61.4 | {{ref:bdveh}} |

- **mAP50-95 is strict and not an accuracy.** No model is near 90 on it anywhere.
- **On mAP50, the 100-dataset average tops out at 89.0** {{ref:rf100}}. Single easy domains with few classes and clear photos pass 90. Hard street scenes do not (52 to 64). Some of the high single-domain scores may be inflated by near-copies of training images in the test set; the Poribohon-BD authors warn of this {{ref:poribohon}}.
- **API models with no training score 5 to 16** on the 100-dataset test, against 52 to 63 for fine-tuned detectors {{ref:rf100p}}. Google and AWS detection APIs cover fixed generic classes and publish no score.
- **The only API route with known quality is a hosting service for your own fine-tuned detector.** Roboflow charges about $0.63 to $0.94 per 1,000 images {{ref:roboflow_price}}. That is cheaper than your own box below about 43,000 images a month (against a YOLO26 model on T1) or about 117,000 (against RF-DETR on T2).
- RF-DETR-XL and -2XL carry a non-commercial licence. The largest freely licensed size is RF-DETR-L {{ref:rfdetr}}.

### 5.5 Segmentation

**General (instance masks, 80 everyday classes):**

{{frag:table:seg_general}}

{{frag:pick:seg_general}}

Frontier (cheapest to best):
{{frag:front:seg_general}}

Scene labelling (every pixel gets a class) is also below the bar: 76.2 mIoU on Cityscapes for SegFormer-B0 at 3.8M parameters, 78.8 for PIDNet-S at 93 frames a second, 84.2 to 84.5 for the best large models, and about 63 at most on the 150-class ADE20K {{ref:segformer,eomt}}.

**Narrow (one kind of object):**

{{frag:table:seg_narrow}}

{{frag:pick:seg_narrow}}

- Narrow segmentation passes 90 with trained local models: polyps 94.9, brain tumours 91.2, heart MRI 91.5, whole-body CT 94.3, clean building footprints 91.6, background removal 92.5 to 98 {{ref:effiseg,nnunet,totalseg,whu,birefnet}}. Harder medical targets stay at 80 to 89 (liver and kidney tumours, multi-organ CT) {{ref:nnunet,medsam2}}.
- SAM 3 segments any object from clicks without training and reaches 85.1 with five clicks {{ref:sam3}}. Hosted, it costs $5 per 1,000 images on fal.ai {{ref:fal_sam3}}.
- General API models are weak at masks: Gemini 2.5 Flash scores 28 to 31 on a reasoning-segmentation test {{ref:reasonseg}}.
- Background-removal APIs cost about $20 per 1,000 images and publish no score {{ref:photoroom}}. One open background-removal model (BRIA RMBG-2.0) is licensed for non-commercial use only.

---

## 6. Tasks from the earlier draft, re-checked and re-priced

### 6.1 Bank chat intent

{{frag:table:intent}}

{{frag:pick:intent}}

Frontier (cheapest to best):
{{frag:front:intent}}

- A fine-tuned 150M model on a mini PC is the only option above 90 {{ref:modernbert77}}.
- API models with instructions only score 78 to 82.5 (models of early 2026) {{ref:oumi}}. With retrieved examples GPT-4 reached 87.7 in 2023 {{ref:loukas}}. The earlier draft's "few-shot GPT-4 about 94%" was wrong.
- The best of 41 open 7 to 9B models with instructions only scored 70.8 {{ref:llm41}}.

### 6.2 Bangla sentiment

**Clean, two classes:**

{{frag:table:bn_sent2}}

{{frag:pick:bn_sent2}}

**Noisy social media, three classes:**

{{frag:table:bn_sent3}}

{{frag:pick:bn_sent3}}

- On clean two-class text, API models with 15 examples in the prompt passed 90 in a 2024 study, on a few hundred test items {{ref:motamot}}. No current model has been tested, so the rows are graded C. The fine-tuned local model is just under the bar at 88.1.
- On noisy three-class text nothing passes; the best is 69 to 70 {{ref:mubase}}. The task definition decides the outcome more than the model does.

### 6.3 Bangla knowledge questions

{{frag:table:bn_know}}

{{frag:pick:bn_know}}

Frontier (cheapest to best):
{{frag:front:bn_know}}

{{frag:be:bn_know}}

- The cheapest pass is an open model. Hosted, it costs $0.10 per 1,000 questions. On your own box the same model costs about $10 per 1,000 at 10k a month (on T4) and $0.19 at 1M (on T3).
- The test has about 400 Bengali questions, so each score is good to about 2 or 3 points. Gemma 4 31B (90.5) and Gemini 2.5 Flash (91.0) sit on the bar. For a clear pass, Gemini 3.5 Flash (94.8) costs $1.74 per 1,000.
- Small models tuned for Bangla do not close the gap. TituLLM scores near chance on a Bangla MMLU test {{ref:titullm}}. On BnMMLU in 2025 the best open model (Llama 3.3 70B, 59.3) trailed the best API (Gemini 2.0 Flash, 75.8) {{ref:bnmmlu}}.
- Hosted open models have many sellers, and the break-even depends on which price you pay:

{{frag:sens_hosted}}

### 6.4 Grounded answers from retrieved text (RAG)

{{frag:table:rag}}

{{frag:pick:rag}}

Frontier (cheapest to best):
{{frag:front:rag}}

{{frag:be:rag}}

- Small models pass. An 8B or 12B open model stays faithful to the source 95% of the time, better than several large reasoning models (88 to 90) {{ref:hhem}}.
- This test measures faithfulness to the retrieved text in English. It does not measure whether the search found the right text, and no Bangla result at this level was found.

### 6.5 Receipts

**Clean scans:**

{{frag:table:receipt_clean}}

{{frag:pick:receipt_clean}}

{{frag:be:receipt_clean}}

**Hard real-world photos:**

{{frag:table:receipt_hard}}

{{frag:pick:receipt_hard}}

- On clean scans a fine-tuned 133M model passes at 96.6 {{ref:layoutlmv3}}. It needs labelled receipts (the CORD training set has 800) and an OCR step in front.
- On hard photos nothing passes. A fine-tuned 8B open model (79.5) beats the frontier APIs of early 2026 (71 to 74) {{ref:receiptbench}}.
- Total amounts alone were read correctly 94.9 to 98.9% of the time by the large models tested in 2026 {{ref:imagetotable}}. Narrowing the task is the cheapest way over the bar.

### 6.6 Forms

{{frag:table:forms}}

{{frag:pick:forms}}

Printed forms pass with fine-tuned local models. Forms with handwriting do not: the best is 88.8 {{ref:david}}.

### 6.7 Document parsing

{{frag:table:parse}}

{{frag:pick:parse}}

Frontier (cheapest to best):
{{frag:front:parse}}

{{frag:be:parse}}

- A 0.9B open model (PaddleOCR-VL-1.5) has the best score of any model, local or API, and fits T2 {{ref:paddle15}}. The earlier draft compared only a 27B local model with a large API and called it even.
- Paid OCR services cost $1 to $2 per 1,000 pages and publish no score on this test {{ref:mistralocr,docai,textract}}.
- The test covers English and Chinese pages, not Bangla.

### 6.8 Bangla OCR

{{frag:table:bn_htr}}

{{frag:pick:bn_htr}}

- Handwriting: an 87M open model reads 93.8% of characters and 85.8% of words right. Gemini 2.5 Flash reads 80.6% and 67.5% {{ref:gradet}}. So the pass is on characters only.
- Printed words: BornoDrishti (86M) gets 94.7% of printed words right when trained on printed text, and 68.9% on handwriting; Tesseract gets 73.5% {{ref:bornodrishti}}.
- No current API model has a published Bangla OCR score.

### 6.9 Surface defect check

{{frag:table:defect}}

{{frag:pick:defect}}

- Small local detectors trained only on photos of good parts score 98.8 to 99.6 AUROC and run at hundreds of images a second {{ref:efficientad,dinomaly}}.
- AUROC is a ranking score. The only published accuracy is 93.3 for AnomalyGPT {{ref:anomalygpt}}. API models answered 75% of defect questions correctly in 2024, against 87% for a human expert {{ref:mmad}}.
- On real Bangladeshi fabric photos the best published F1 is 0.83 {{ref:bractextile}}. Lab benchmarks flatter this task.

### 6.10 Agents

**Coding agent:**

{{frag:table:code_agent}}

{{frag:pick:code_agent}}

Frontier (cheapest to best):
{{frag:front:code_agent}}

**Terminal agent:**

{{frag:table:term_agent}}

{{frag:pick:term_agent}}

**Computer-use agent:**

{{frag:table:cua}}

{{frag:pick:cua}}

Frontier (cheapest to best):
{{frag:front:cua}}

- Coding: one model passes 90, on a vendor's own report. The board cites an audit that estimated about 30% of the public test tasks to be broken {{ref:swepro}}.
- The frontier has a wide gap: about $9 to $27 per 1,000 tasks for 60 to 62% on your own box, then $649 for 81% and $2,170 for 93% on APIs.
- Terminal agents: reasoning effort changes the score a lot. Claude Opus 5 solves 35% at low effort and 53% at very high effort {{ref:tbench}}. No open model that fits the six tiers has a score on this board.
- Computer-use: an open 27B model (84.3) is within 2 points of the best API (86.1) at about 3% of the cost per task. All scores are vendor reports under different set-ups {{ref:osworld}}.
- Tool calling in general: the best score on BFCL v4 is 88.5, so nothing passes there either {{ref:bfcl}}.

### 6.11 Tasks with no percentage measure

The 90 bar cannot be applied to these. Published scores, for the frontier only:

- **Translation, English to Bangla (BLEU):** Google Translate 28.2, NLLB-3.3B 19.7, LLaMA-3-70B 18.9, NLLB-600M 17.6. The authors flag possible test leakage in the Google score {{ref:mahfuz}}. TranslateGemma improves on Gemma 3 for English to Bangla {{ref:translategemma}}. NLLB-600M runs on T1 and NLLB-3.3B on T2.
- **Summarisation, Bangla (ROUGE-2):** fine-tuned BanglaT5 (248M) 13.7; open LLMs with instructions only 6.4 to 7.5 {{ref:mahfuz}}.
- **Named entities, Bangla medical text (F1):** fine-tuned XLM-R 0.60; GPT-4o-mini 0.16 {{ref:bnner}}.

---

## 7. Overall reading

### 7.1 Which route passes 90

Of the 22 task rows:

| Outcome | Tasks |
|---|---|
| Only a local model passes (6) | General image classification, narrow image classification, narrow segmentation, bank intent, printed forms, Bangla handwriting (characters) |
| Both routes pass (5) | English speech, Bangla knowledge, grounded answers, clean receipts, document parsing |
| Only an API passes (2) | Clean two-class Bangla sentiment (old evidence), coding agent (vendor report) |
| Nothing passes (5) | Bangla speech, noisy Bangla sentiment, hard receipts, terminal agent, computer-use agent |
| Metric is not a percentage of right answers (4) | General detection, narrow detection, general segmentation, defect check. Local models lead all four |

### 7.2 The shape of the two bills

The box's bill is a flat monthly amount. The API's bill is a price per task. So the box wins when the API's price per 1,000 tasks is above the figure in this table:

{{frag:beprice}}

Example: at 100,000 tasks a month a T2 box wins against any API that costs more than $0.73 per 1,000 tasks. GPT-6 Luna and Claude Haiku 5.5 cost $0.07 per 1,000 short classifications, so they stay cheaper than T2 until about a million a month, if they pass the bar.

### 7.3 One box, many tasks

The model charges each task a whole box. In practice the small models for intent, classification, detection, forms and OCR all fit together on one T2 box at $73 a month. Then the box wins as soon as the combined volume passes the break-even, not each task alone. APIs add up task by task.

### 7.4 Decision rule

For each task:

1. If neither route reaches 90: narrow the task, add examples or fine-tune, or add human review. Pick from the frontier.
2. If one route reaches 90: use it.
3. If both do: use the API below the break-even volume and the box above it. Count the combined volume if the box is shared.

### 7.5 What extra quality costs

Along the frontier, quality above the bar gets expensive quickly:

- Bangla knowledge: 90.5 costs $0.10 per 1,000 questions, 94.8 costs $1.74, and about 95 costs $4.40.
- Coding agent: 62% costs about $27 per 1,000 tasks, 81% costs $649, and 93% costs $2,170.
- English speech: 95.4% of words right costs $0.20 per 1,000 minutes and 98.3% costs $2.82.

---

## 8. Claims in the 9 November draft that did not hold

| Claim in the draft | What the source shows | Effect |
|---|---|---|
| Few-shot GPT-4 scores about 94% on Banking77 | 80.4 with one example, 83.1 with three, 87.7 with 20 retrieved examples {{ref:loukas}} | The API does not tie the local model. Only the fine-tuned model passes |
| EfficientAD scores 99.8 AUROC on MVTec AD | 98.8 (small) and 99.1 (medium) {{ref:efficientad}} | Small change |
| PatchCore scores 99.1 to 99.6 | 99.1. The 99.6 belongs to Dinomaly {{ref:dinomaly}} | Small change |
| LayoutLM receipt scores cited to arXiv 2207.13979 | That paper is a different one. The LayoutLMv3 scores are in arXiv 2204.08387. The LayoutLMv2 SROIE figure could not be checked {{ref:layoutlmv3}} | Fix the citation |
| GLM-5.3-Flash 33% and Sonnet 5.5 64% on Terminal-Bench 4.0 "AA run" | 35.45% and 63.94% on the official Terminal-Bench 4.1 board {{ref:tbench}} | Fix the numbers and the source |
| GPT-6.1 Sol 65% on AutomationBench | Not found. One board lists 36.1% | Drop the claim |
| Claude Haiku 5.5 costs $0.10 / $0.50 | True for prompts up to 100,000 tokens; 5 times more above {{ref:anth_price}} | Matters for long RAG and agent prompts |
| Document parsing: local and API are even at 91 to 92 | A 0.9B local model scores 94.5 {{ref:paddle15}} | Local wins on quality and fits a cheaper machine |
| Motamot: Gemini 96.3% | True, but with 15 examples, two classes, a few hundred test items, and a 2024 model {{ref:motamot}} | Graded C here |
| ReceiptBench published at ACL 2026 | Only an arXiv preprint was found {{ref:receiptbench}} | Cite as a preprint |
| DenseNet121 94.27 on crop-disease classification | 94.12. The 94.27 is its healthy-or-diseased score {{ref:leafnet}} | Small change |

Confirmed as stated: the ModernBERT and Oumi Banking77 figures, MUBASE, the Global-MMLU-Lite Bengali column, TigerLLM, the BanglaNMT and XL-Sum figures, LayoutLMv3 on CORD, ReceiptBench scores, FormNLU, BornoDrishti, GraDeT-HTR, AnomalyGPT, MMAD, the SWE-bench Pro scores, and all API prices in the draft.

---

## 9. What is assumed, and what to measure

### 9.1 Speeds used for the local route

| What | Machine | Value used | Basis |
|---|---|---|---|
| 8B model at 4-bit | T2 | 3,000 tokens/s in, 500 out | Measured: 2,965 in and 69 out for one user; 115 to 1,798 out with many users, depending on prompt length {{ref:hc5060,vllm_consumer}}. 500 is a middle value |
| 12B model at 4-bit | T2 | 1,700 in, 250 out | 1,743 in and 41 out measured for one user {{ref:hc5060}}; the many-user figure is assumed |
| 27 to 31B dense model | T4 | 240 in, 11 out | Measured, one user {{ref:strixperf}} |
| 27 to 31B dense model | T5 | 6,000 in, 380 out | 380 measured at 12 to 24 users {{ref:hexgrid}}; the input rate is assumed |
| 27 to 31B dense model | T3 | 3,000 in, 210 out | **Assumed:** 0.55 of the T5 rate. No measurement of the RTX PRO 4500 was found. An RTX 5090 measures within 10% of one PRO 6000 {{ref:hcrank}} |
| 27B dense model | T6 | 1,600 to 1,800 out with 64 users | Measured {{ref:bittide}}. No pick in this file needs T6 |
| 26 to 35B mixture-of-experts | T4 | 1,140 in, 86 out | Measured, one user {{ref:strixperf}} |
| 26 to 35B mixture-of-experts | T3 | 5,000 in, 1,000 out | Assumed. An RTX 5090 measured 4,570 with many users {{ref:cloudrift}} |
| Agent tasks | all | the rates above, halved | Long prompts slow generation: 69 to 39 tokens/s from a 4k to a 32k prompt {{ref:hc5060}} |
| Text encoder, 110 to 150M | T1 / T2 | 0.05 s / 0.003 s per text | Assumed. An RTX 3090 measures 1,749 texts/s {{ref:berttrt}} |
| YOLO26 detectors and segmenters | T1 / T2 | Ultralytics CPU and T4 latencies | Measured, on other hardware {{ref:yolo26,yoloseg}} |
| RF-DETR | T2 | T4 latencies | Measured, on other hardware {{ref:rfdetr}} |
| Image classifiers | T2 | timm rates on an RTX 4090, divided by 4 | The division is assumed; the benchmark file's hardware label was not confirmed {{ref:timm}}. T1 values (0.03 to 0.3 s) are assumed |
| EfficientAD, PatchCore | T2 | 2.2 to 32 ms per image | Measured on an RTX A6000 {{ref:efficientad}} |
| Parakeet / Whisper large-v3-turbo | T2 | 239 / 41 times real time | Measured on an L4 card {{ref:e2e_asr}} |
| Whisper large-v3 | T2 | 10 times real time | Blog measurements on similar cards range from 5 to 16 {{ref:runpod_whisper}} |
| Parakeet on a CPU; Canary-Qwen; all Bangla speech models | T1 / T2 | 10 / 30 / 100 times real time on T2, 5 on T1 | Assumed |
| OCR and document models, LayoutLMv3 with OCR, SAM 3, Co-DETR, Mask2Former, BiRefNet, nnU-Net | T1 / T2 | 0.2 to 5 s per item | Assumed. Marked "speed assumed" in the tables |

These values hardly matter below a million tasks a month, because one box is enough and the bill is the box. They matter for the 10M column, for agent tasks and for large language models.

### 9.2 What to measure to replace the assumptions

- **Quality on your own data.** With no errors in n test items you can be 95% sure the true error rate is at most 3 ÷ n. So a pass at 90 needs at least 30 test items with no errors, and in practice 100 or more so that a few errors can be tolerated. Run the same items through the local model and one API.
- **Bangla speech.** Fine-tune one open model on your own audio and report words right and characters right on held-out recordings.
- **Speed of the T3 card** on a 27 to 31B model with several users.
- **Seconds per item** for the small specialist models on T1 and T2.
- **The Bangla token multiplier** on your own text for the Claude, Gemini, Gemma and Qwen tokenizers.
- **Tokens per image and per page** on each API for your own documents.
- **Tokens per agent task** for your own workflow. The coding profile used here may be far from a customer-service or back-office agent.

---

## 10. Caveats

- **How the numbers were read.** Web pages were read through a tool that summarises them, so a digit can be misread. A second, independent pass re-checked about 60 prices and about 120 scores against their sources. It found the differences that are now corrected in this file: OpenRouter prices vary by provider, the exchange rate, one LeafNet figure, and the tokenizer range. Before a number goes into the paper, open its source once more.
- **Amazon.** Amazon pages could not be opened. Amazon prices come from tracker sites, and many listings are from third-party sellers. Three of the six tiers rest on one graphics-card listing.
- **Prices move.** Card prices differ by a factor of two between shops on the same day. Two API prices are promotional and end on 30 November and 31 December 2026.
- **Benchmarks are stand-ins.** ImageNet, COCO and MVTec are not Bangladeshi shop floors. Receipts in CORD are Indonesian. OmniDocBench has no Bangla. Scores on your own data will be lower.
- **Different tests in one table.** Bangla speech, narrow segmentation and clean receipts mix test sets. The row names say which.
- **Grade C rows.** For many narrow tasks no current API model has been tested. The stand-in scores are from 2023 to early 2026 models. Newer models are probably better, so the gap to local models may be smaller than shown.
- **Vendor reports.** Most agent scores and some Bangla knowledge scores are self-reported or come from aggregator pages.
- **What the local cost leaves out.** Staff time, labelled data, repairs, backup power and financing. For a small team these can exceed the hardware.
- **Reasoning tokens** are not counted in API costs. They can multiply the bill.
- **The box is charged to one task.** Shared boxes are cheaper per task (Section 7.3).

---

## 11. References

The bundle `working_files.zip` holds the research notes with every listing, URL and check (files A to H, C2, B3, V1, V2) and the scripts that compute every table in this file (folder `cost_model`).

{{frag:refs}}

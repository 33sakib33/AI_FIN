# Speech-to-text: API vs local (English + Bangla). Research date 10 Nov 2026

Tags: [fetched] = number seen on opened page; [snippet] = search snippet only; [derived] = my arithmetic from a fetched number (stated). NOT FOUND = not located.
Budget was ~50 calls; many items below are NOT FOUND.

## 0. Key caveats
- AA-WER is an English-centric (AA's own test set) metric. It says nothing about Bangla.
- Bangla numbers come from many incompatible test sets (vendor page, phone speech, YouTube, FLEURS). Do not average them.
- The ElevenLabs Bengali page is vendor marketing. It gives inconsistent numbers (3.1% in intro vs 8.1% in its own table) and a Whisper-large-v3 figure of 89.4%.
- Whisper-large-v3 licence: the HF card for large-v3 showed "Apache-2.0" in my fetch, large-v3-turbo showed "MIT". I did not verify further.

## 1. Artificial Analysis STT leaderboard (all 62 listed models)
Source: https://artificialanalysis.ai/speech-to-text [fetched]. No data date shown on page (speed = median of last 7 days; page footer 2026). AA-WER v2, %, English.
Speed factor = x real-time. Price = USD per 1,000 audio minutes as displayed (0.00 shown as displayed; likely free/open-weights or promo).

| # | Model | Provider | AA-WER % | Speed x | $/1,000 min |
|---|---|---|---|---|---|
| 1 | Qwen3.5 Omni Flash | Alibaba Cloud | 13.5 | 76.2 | 0.00 |
| 2 | Qwen3.5 Omni Plus | Alibaba Cloud | 3.5 | 149.7 | 0.00 |
| 3 | Fun-Realtime-ASR-preview | Alibaba Cloud | 1.7 | 21.1 | 2.82 |
| 4 | Nova 2 Pro | Amazon Bedrock | 4.9 | 23.7 | 3.10 |
| 5 | Amazon Transcribe | Amazon Bedrock | 4.1 | 39.1 | 6.00 |
| 6 | Universal-3.5 Pro | AssemblyAI | 3.0 | 101.0 | 3.50 |
| 7 | Universal-3 Pro | AssemblyAI | 3.1 | 102.3 | 3.50 |
| 8 | Universal | AssemblyAI | 3.8 | 106.1 | 2.50 |
| 9 | MAI-Transcribe-2 | Microsoft AI | 2.0 | 313.3 | 1.67 |
| 10 | MAI-Transcribe-1.5 | Microsoft AI | 2.4 | 78.0 | 6.00 |
| 11 | transcribe-03-2026 | Cohere | 4.6 | 70.2 | 0.00 |
| 12 | Nova-3 | Deepgram | 5.2 | 531.9 | 4.30 |
| 13 | Nova-3, Telnyx | Telnyx | 4.8 | 328.1 | 5.00 |
| 14 | Nova-2, Telnyx | Telnyx | 5.1 | 318.7 | 5.00 |
| 15 | Scribe v2 | ElevenLabs | 2.2 | 79.7 | 3.67 |
| 16 | Solaria-1 | Gladia | 4.1 | 85.3 | 5.02 |
| 17 | Solaria-3 | Gladia | 3.2 | 83.0 | 2.98 |
| 18 | Chirp 3 | Google | 4.3 | 28.4 | 16.00 |
| 19 | Chirp | Google | 31.2 | 14.5 | 16.00 |
| 20 | Gemini 3.5 Transcribe | Google | 2.6 | 89.7 | 5.00 |
| 21 | Gemini 3.1 Pro Preview (High) | Google | 2.8 | 7.5 | 18.15 |
| 22 | Gemini 3.1 Pro Preview (Low) | Google | 3.6 | 7.8 | 7.72 |
| 23 | Gemini 3 Flash (High) | Google | 2.9 | 20.2 | 4.17 |
| 24 | Gemini 2.5 Flash Lite | Google | 5.2 | 77.8 | 0.67 |
| 25 | Gemini 2.5 Flash | Google | 5.1 | 68.4 | 2.51 |
| 26 | Gemini 2.5 Pro | Google | 2.9 | 11.4 | 8.69 |
| 27 | Gemini 3.1 Flash-Lite Preview (Minimal) | Google | 3.4 | 88.4 | 1.10 |
| 28 | Gradium Speech-to-Text | Gradium | 6.8 | 1.9 | 13.00 |
| 29 | Grok Voice Transcribe 2.0 | SpaceXAI | 2.3 | 178.1 | 1.67 |
| 30 | Inworld STT 1 | Inworld | 3.9 | 77.6 | 2.50 |
| 31 | Voxtral Small Transcribe 3 | Mistral | 2.1 | 67.4 | 4.00 |
| 32 | Voxtral Mini Transcribe 3 | Mistral | 2.2 | 77.6 | 3.50 |
| 33 | Voxtral Mini Transcribe 2 | Mistral | 3.6 | 85.1 | 3.00 |
| 34 | Voxtral Small | Mistral | 2.8 | 57.9 | 4.00 |
| 35 | Voxtral Mini | DeepInfra | 3.8 | 51.3 | 1.00 |
| 36 | Modulate STT Batch English VFast | Modulate | 4.2 | 43.5 | 0.42 |
| 37 | Nemotron 3.5 Transcribe | DeepInfra | 3.4 | 63.5 | 2.00 |
| 38 | Parakeet TDT 0.6B V3 | Together AI | 4.5 | 650.0 | 1.50 |
| 39 | Canary Qwen 2.5B | NVIDIA (via Replicate) | 4.3 | 7.9 | 0.74 |
| 40 | Parakeet TDT 0.6B V2 | NVIDIA | 6.4 | 90.2 | 0.00 |
| 41 | Parakeet RNNT 1.1B | Replicate | 5.4 | 6.2 | 1.91 |
| 42 | GPT Transcribe | OpenAI | 3.3 | 46.2 | 4.50 |
| 43 | GPT-4o Transcribe | OpenAI | 4.0 | 37.3 | 6.00 |
| 44 | GPT-4o Mini Transcribe | OpenAI | 4.5 | 44.7 | 3.00 |
| 45 | Smallest AI Pulse Pro | Smallest.ai | 3.4 | 292.9 | 4.00 |
| 46 | Resonant-1 | Reson8 | 3.4 | 359.1 | 22.33 |
| 47 | Rev AI | Rev AI | 5.9 | 11.6 | 3.33 |
| 48 | Smallest AI Pulse | Smallest.ai | 3.3 | 227.4 | 3.00 |
| 49 | Soniox v5 Async | Soniox | 3.8 | 45.1 | 1.66 |
| 50 | Speechmatics Melia | Speechmatics | 4.9 | 170.6 | 4.00 |
| 51 | Speechmatics Standard | Speechmatics | 5.1 | 48.2 | 7.50 |
| 52 | Speechmatics Enhanced | Speechmatics | 4.0 | 66.2 | 12.50 |
| 53 | StepAudio 2.5 ASR | StepFun | 4.7 | 85.2 | 0.37 |
| 54 | StepAudio 3 ASR | StepFun | 2.5 | 65.3 | 6.67 |
| 55 | Whisper Large v3 Turbo | Groq | 4.6 | 331.1 | 0.67 |
| 56 | Whisper Large v3 Turbo, Telnyx | Telnyx | 5.5 | 36.0 | 15.00 |
| 57 | Wizper Large v3 | fal.ai | 4.7 | 184.7 | 0.50 |
| 58 | Whisper Large v3 | Replicate | 10.1 | 2.8 | 4.23 |
| 59 | Whisper Large v3 | fal.ai | 4.1 | 111.2 | 1.15 |
| 60 | Whisper Large v3 | Together AI | 4.5 | 250.1 | 1.50 |
| 61 | Whisper Large v2 | OpenAI | 4.1 | 28.3 | 6.00 |
| 62 | Zoom Scribe V2 Pro | Zoom | 2.8 | 126.1 | 5.83 |

Observation: every listed model is at or below 13.5% AA-WER; all except Qwen3.5 Omni Flash (13.5), Chirp (31.2) and Whisper Large v3 on Replicate (10.1; borderline) are under 10% on English. That is English only.
Not on AA list as seen: Azure Speech (own page exists at artificialanalysis.ai/speech-to-text/models/azure, not opened), Deepgram "Nova-3" is listed (above), Fireworks, OpenRouter: NOT FOUND on list.

## 2. (a) API: price + English accuracy

| Provider / model | Official price | $/1,000 min (official) | English WER | Source / tag |
|---|---|---|---|---|
| ElevenLabs Scribe v2 (batch) | $0.22/hr | 3.67 [derived] | AA-WER 2.2% | https://elevenlabs.io/pricing/api [fetched]; AA above |
| ElevenLabs Scribe v2 Realtime | $0.39/hr | 6.50 [derived] | Pipecat benchmark 3.16% (English realtime; per Soniox page) | same; https://soniox.com/compare-stt/soniox-vs-elevenlabs/bengali [fetched] |
| AssemblyAI Universal-3.5 Pro | $0.21/hr | 3.50 [derived] | AA-WER 3.0% | https://www.assemblyai.com/pricing [fetched] |
| AssemblyAI Universal-2 | $0.15/hr | 2.50 [derived] | AA ("Universal") 3.8% | same |
| Deepgram Nova-3 monolingual PAYG | $0.0077/min | 7.70 [derived] | AA-WER 5.2% (AA price 4.30, probably batch) | https://deepgram.com/pricing [fetched] |
| Deepgram Nova-3 multilingual PAYG | $0.0092/min | 9.20 [derived] | n/a | same |
| Google Cloud STT V2 Standard (incl. Chirp family) | $0.016/min (first 500k min/mo); down to $0.004 at 2M+ | 16.00 (tiered to 4.00) | Chirp 3 AA-WER 4.3% | https://cloud.google.com/speech-to-text/pricing [fetched]; page does not list Chirp 3 separately |
| Google STT V2 dynamic batch | $0.003/min | 3.00 | n/a | same |
| Gemini 2.5 Flash audio input | $1.00 / 1M tokens | not computed (page gives 25 tokens/sec only in a TTS footnote; do not assume for STT) | AA-WER 5.1% | https://ai.google.dev/gemini-api/docs/pricing [fetched] |
| Gemini 2.5 Flash-Lite audio input | $0.30 / 1M tokens | AA: 0.67 | AA-WER 5.2% | same + AA |
| Gemini 3.1 Flash-Lite audio input | $0.50 / 1M tokens | AA: 1.10 | AA-WER 3.4% | same + AA |
| Gemini 3.5 Transcribe | NOT FOUND on Google page | AA: 5.00 | AA-WER 2.6% | AA |
| AWS Transcribe batch | $0.006/min (US East, example given) | 6.00 [derived] | AA-WER 4.1% | https://aws.amazon.com/transcribe/pricing/ [fetched] |
| Azure Speech | page showed "$- per hour" (redacted) | NOT FOUND | MAI-Transcribe-2 (Microsoft AI) AA-WER 2.0% at AA $1.67/1k min | Azure pricing page [fetched, no numbers]; AA |
| Speechmatics batch Standard | $0.23/hr | 3.83 [derived] | AA Standard 5.1%, Enhanced 4.0% | https://www.speechmatics.com/pricing [fetched]. Note AA lists $7.50/$12.50 per 1k min, conflicting with the official page. Enhanced official $0.38 or $0.40/hr (page inconsistent) |
| Soniox | $0.12/hr (stt-rt-v6, "Updated June 2026"); FAQ ~$0.10-0.12/hr | 2.00 [derived] | Soniox v5 Async AA 3.8%; Pipecat 1.25% (vendor-run) | https://soniox.com/compare-stt/soniox-vs-elevenlabs/bengali [fetched] |
| OpenAI gpt-4o-transcribe / mini / whisper-1 | official pricing page says per-minute but showed NO rate | AA: gpt-4o-transcribe 6.00, mini 3.00, GPT Transcribe 4.50, whisper-large-v2 6.00 | AA-WER 4.0 / 4.5 / 3.3 / 4.1 | https://developers.openai.com/api/docs/pricing [fetched]; AA. Same page: gpt-live-transcribe $0.017/min = 17.00 per 1k [derived] |
| Mistral Voxtral API | NOT FOUND on official pages (mistral.ai/pricing and docs gave no rate) | AA: Voxtral Mini Transcribe 3 = 3.50, Small Transcribe 3 = 4.00, Mini Transcribe 2 = 3.00 | AA-WER 2.2 / 2.1 / 3.6 | AA |
| Groq Whisper Large v3 Turbo | official page had no rate | AA: 0.67 | AA-WER 4.6% | AA (groq.com/pricing fetched, no number) |
| Together AI Whisper Large v3 / Parakeet v3 | NOT FOUND officially | AA: 1.50 / 1.50 | AA-WER 4.5 / 4.5 | AA |
| Fireworks, OpenRouter hosted Whisper | NOT FOUND (not searched, not on AA list) | NOT FOUND | NOT FOUND | - |
| Gladia Solaria-3 | NOT FOUND officially | AA: 2.98 | AA-WER 3.2% | AA |
| Rev AI | NOT FOUND officially | AA: 3.33 | AA-WER 5.9% | AA |

## 3. (b) API: Bangla support and Bangla accuracy

| Provider / model | Supports Bangla? | Bangla WER/CER | Dataset / notes | Source / tag |
|---|---|---|---|---|
| ElevenLabs Scribe v1 | Yes (dedicated Bengali page) | WER 8.1% (page table); intro claims 3.1% FLEURS and 5.5% Common Voice (page does not reconcile) | FLEURS Bengali, vendor-run | https://elevenlabs.io/speech-to-text/bengali [fetched] |
| Gemini Flash 2 (on ElevenLabs page) | Yes | 8.7% | FLEURS Bengali, vendor-run | same |
| Whisper Large v3 (on ElevenLabs page) | Yes | 89.4% | FLEURS Bengali, vendor-run; looks implausibly high, treat with caution | same |
| Deepgram Nova 2 (on ElevenLabs page) | listed | 100.0% | FLEURS Bengali, vendor-run | same |
| ElevenLabs Scribe v2 | Yes | OI-WER 7.9% | JoshTalks "Voice of India", Bengali, 50.3 h unscripted telephone speech, Aug 2026. OI-WER accepts valid spelling variants, so not comparable to plain WER | https://elevenlabsreport.ai.joshtalks.com/ [fetched] |
| Saaras v3 | n/s | OI-WER 5.2% | same | same |
| Amazon Transcribe | Yes (listed) | OI-WER 6.6% | same | same |
| Gemini 3 Pro | Yes | OI-WER 6.6% | same | same |
| IndicConformer (AI4Bharat) | Yes (open) | OI-WER 9.5% | same | same |
| Gemini 3 Flash | Yes | OI-WER 11.1% | same | same |
| Microsoft Realtime | Yes | OI-WER 13.7% | same | same |
| OpenAI Realtime Whisper | Yes | OI-WER 15.9% | same | same |
| GPT-4o Mini Transcribe | Yes | OI-WER 19.2% | same | same |
| Gemma E4B | n/s | OI-WER 19.6% | same | same |
| Omnilingual ASR LLM 7B | Yes (open) | OI-WER 20.9% | same | same |
| Microsoft Speech-to-Text | Yes | OI-WER 23.3% | same | same |
| Deepgram Nova 3 | listed | OI-WER 27.6% | same | same |
| Google Cloud STT Chirp 3 | Yes: bn-BD and bn-IN, status Preview (not GA) | NOT FOUND | no diarization for Bengali | https://docs.cloud.google.com/speech-to-text/docs/models/chirp-3 [fetched] |
| Google STT (older model), 2023 | Yes | Kathbath 20.6, Kathbath-Hard 22.4, CommonVoice 26.1, FLEURS 27.3, IndicTTS 37.0 | Vistaar paper, 2023; probably stale | https://ar5iv.labs.arxiv.org/html/2305.15386 [fetched] |
| Azure STT, 2023 | Yes | Kathbath 16.7, Kathbath-Hard 18.4, CommonVoice 15.0, FLEURS 29.9, IndicTTS 21.2 | same; stale | same |
| Soniox | Yes | 6.3 WER | Soniox own YouTube set (45-70 min), March 2025. Other 7 vendor values 84.2, 48.9, 17.7, 40.7, 27.7, 101.1, 23.8 could not be matched to vendors | https://soniox.com/media/SonioxSTTBenchmarks2025.pdf [fetched; table garbled] |
| AssemblyAI, Speechmatics, Gladia, Rev, Mistral Voxtral, Groq | Voxtral: NO (Mistral docs list 13 languages, no Bengali; Voxtral-Mini-3B-2507 lists 8, no Bengali). Others: NOT FOUND | NOT FOUND | - | https://docs.mistral.ai/studio-api/audio/speech_to_text/ [fetched] |
| AWS Transcribe, OpenAI | AWS and OpenAI appear in JoshTalks table with Bengali scores (above) | see above | - | - |
| OpenAI per-language FLEURS Bengali figure | NOT FOUND | NOT FOUND | OpenAI community thread exists (community.openai.com/t/reproducing-gpt-4o-transcribe-fleurs-results/1151187) but was not opened | [snippet] |

Takeaway: published Bangla API numbers disagree wildly by test set (Scribe 7.9 to 8.1% on clean/phone sets; Nova 3 27.6 to 100%). No independent source I saw shows an API below 10% on a non-vendor, plain-WER Bangla set. Under 10% (OI-WER, JoshTalks phone set): Saaras v3, Amazon Transcribe, Gemini 3 Pro, ElevenLabs Scribe v2, IndicConformer (9.5).

## 4. (c) Local / open models

| Model | Params | VRAM | English WER | Bangla WER/CER | RTFx / speed (hardware) | Licence | Source / tag |
|---|---|---|---|---|---|---|---|
| Whisper large-v3 | 1550M (table) | NOT FOUND on card | Open ASR mean 7.44 (card); 7.16 (Oct 2026 blog) | zero-shot Bengali FLEURS WER 89.4 (ElevenLabs page); CER 30.46 FLEURS, 37.31 Common Voice 25 (BuzzASR page) | RTFx 145.51 (card, hardware not stated) | Apache-2.0 per card as fetched | https://huggingface.co/openai/whisper-large-v3 [fetched]; https://pinggy.io/blog/best_open_source_self_hosted_speech_to_text_models/ [fetched] |
| Whisper large-v3-turbo | ~0.8B (809M) | NOT FOUND | Open ASR mean 7.83 (card) | NOT FOUND | RTFx 200.19 (card, hardware not stated); torch.compile gives 4.5x forward pass | MIT | https://huggingface.co/openai/whisper-large-v3-turbo [fetched] |
| distil-whisper, faster-whisper, Moonshine, Kyutai STT, IBM Granite Speech | NOT FOUND (not opened) | - | - | - | Granite Speech 5.0 TurboCTC and Parakeet named as fastest (thousands x RT on H200) | - | pinggy blog [fetched] |
| NVIDIA Parakeet TDT 0.6B v3 | 600M | card: min 2 GB system RAM; GPU not stated | Open ASR mean 6.34 (table) / 6.32 (metadata); AA (Together) 4.5 | NOT SUPPORTED (25 European languages) | RTFx 3,332.74 (card; hardware not stated) | CC-BY-4.0 | https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3 [fetched] |
| Parakeet TDT 0.6B v2 | 0.6B | NOT FOUND | AA 6.4 | English only (not opened) | AA speed 90.2x | NOT FOUND | AA |
| NVIDIA Canary-Qwen 2.5B | ~2.5B | NOT FOUND | Open ASR mean 5.63; RTFx 418.28 | NOT SUPPORTED (English only) | RTFx 418 (hardware not stated) | CC-BY-4.0 | https://huggingface.co/nvidia/canary-qwen-2.5b [fetched] |
| Cohere Transcribe | 2B | NOT FOUND | Open ASR avg 5.42; RTFx 525 (chart, vendor) | 14 languages, Bengali not confirmed | - | Apache 2.0 | https://the-decoder.com/cohere-releases-open-source-model-that-tops-speech-recognition-benchmarks/ [fetched] |
| Qwen3-ASR-1.7B | "2B" on card | NOT FOUND | Open ASR avg 5.40 (blog); LibriSpeech 1.63 clean / 3.38 other; FLEURS-en 3.35 | NOT SUPPORTED (30 languages, no Bengali) | - | Apache-2.0 | https://huggingface.co/Qwen/Qwen3-ASR-1.7B [fetched] |
| Voxtral Mini 3B (2507) | "5B" listed, name 3B | ~9.5 GB bf16/fp16 | Open ASR mean 7.05 | NOT SUPPORTED (8 languages, no Bengali) | - | Apache-2.0 | https://huggingface.co/mistralai/Voxtral-Mini-3B-2507 [fetched] |
| Meta Omnilingual ASR CTC 300M / 1B / 3B / 7B v2 | 325.5M / 975.1M / 3.08B / 6.5B | ~2 / ~3 / ~8 / ~15 GiB (BF16) | n/a | Bengali CER NOT FOUND. Only claim: 7B LLM variant CER <10% for 78% of 1,600+ languages. JoshTalks OI-WER for LLM 7B = 20.9% | RTF 0.001 / 0.002 / 0.003 / 0.006 (~1000x / 500x / 333x / 167x) on A100, batch 1, 30 s | NOT FOUND | https://mintlify.com/facebookresearch/omnilingual-asr/models/model-specifications [fetched] |
| Omnilingual LLM 300M / 1B / 3B / 7B v2 | 1.63B / 2.28B / 4.38B / 7.80B | ~5 / ~6 / ~10 / ~17 GiB | n/a | see above | RTF ~0.09 (~11x) on A100 | NOT FOUND | same |
| AI4Bharat IndicConformer 600M multilingual | 600M | NOT FOUND | n/a | Bengali: not on card. JoshTalks OI-WER 9.5%. Card recommends newer Indic-Transcribe (25 languages) | NOT FOUND | MIT | https://huggingface.co/ai4bharat/indic-conformer-600m-multilingual [fetched] |
| IndicWhisper (2023) | NOT FOUND | NOT FOUND | n/a | Kathbath 16.6, Kathbath-Hard 19.4, CommonVoice 24.7, FLEURS 20.9, IndicTTS 18.8 | NOT FOUND | NOT FOUND | Vistaar paper (ar5iv link above) [fetched] |
| IndicWav2Vec (2023) | NOT FOUND | NOT FOUND | n/a | Kathbath 14.3, Kathbath-Hard 18.1, CommonVoice 31.3, FLEURS 28.4, IndicTTS 28.1 | NOT FOUND | NOT FOUND | same |
| BuzzASR/bengali (Whisper-large-v3 fine-tune) | "2B" on page (F16) | NOT FOUND | n/a | FLEURS WER 31.97 / CER 10.16; Common Voice 25 WER 19.42 / CER 5.5; combined WER 25.6 / CER 7.79 (normalized) | NOT FOUND | MIT | https://huggingface.co/BuzzASR/bengali [fetched] |
| Wav2Vec-BERT (Bangla fine-tune) | NOT FOUND | NOT FOUND | n/a | WER 14.42 / CER 2.67 (70k samples; Common Voice 17 + OpenSLR mix, not split out) | NOT FOUND (training time 13:26 only) | NOT FOUND | https://arxiv.org/html/2507.01931v1 [fetched] |
| Whisper-Large-v2 Bangla fine-tune | 1.55B (not stated in paper) | "high-end PC" only | n/a | WER 28.86 / CER 7.47 (same setup) | NOT FOUND | - | same |
| Whisper-Small Bangla fine-tune | not stated | OOM on low-end PC >20k samples | n/a | WER 32.17 / CER 18.17 | NOT FOUND (trained on RTX 4090) | - | same |
| Whisper tiny..large Bengali, LoRA/full FT (Ol Chiki paper side data) | - | - | n/a | Zero-shot: tiny 201, base 197, small 111.6, medium 116, large 108.4 WER. Best FT: small on Common Voice 28.47. IndicVoices FT best 54.28 (base) | - | - | https://preview.aclanthology.org/vol-to-evt/2025.findings-ijcnlp.16.pdf [fetched]. Non-normalized, likely inflated; treat cautiously |
| tugstugi / BengaliAI Whisper-medium | ~769M (not verified) | NOT FOUND | n/a | Bengali-Loop long-form WER 34.07% (arXiv 2602.14291); DL Sprint long-form public WER 0.6586 baseline, best pipeline 0.36 | NOT FOUND | NOT FOUND (HF page failed to load) | https://arxiv.org/abs/2602.14291 [fetched]; https://arxiv.org/pdf/2602.21741 [fetched] |
| hishab titu_stt_bn_fastconformer | not stated | NOT FOUND | n/a | not readable (images only) | NOT FOUND | cc-by-nc-4.0 (non-commercial) | https://huggingface.co/hishab/titu_stt_bn_fastconformer [fetched] |
| MMS (Meta) | NOT FOUND | - | - | NOT FOUND | - | - | not searched |
| bangla-speech-processing wav2vec2, OpenSLR-53 results, OOD-Speech, Bengali.AI | NOT FOUND | - | - | NOT FOUND | - | - | not found in my searches |

## 5. Which models reach <=10% WER
English (open ASR leaderboard mean WER, local): Qwen3-ASR-1.7B 5.40, Cohere Transcribe 5.42, Canary-Qwen 2.5B 5.63, Parakeet TDT 0.6B v3 6.34, Voxtral Mini 3B 7.05, Whisper large-v3 7.44 (card) / 7.16 (blog), large-v3-turbo 7.83. All under 10%. Every API on the AA list except Qwen3.5 Omni Flash (13.5), Chirp (31.2) is also under 10% AA-WER (Whisper Large v3 on Replicate = 10.1, just over).
Bangla: no open model with a verified plain-WER <=10% on a public benchmark found. Closest verified: Wav2Vec-BERT fine-tune 14.42% WER (mixed Common Voice 17/OpenSLR test, 2025 paper), IndicWav2Vec 14.3% Kathbath (2023), BuzzASR Common Voice 25 19.42%. Under 10% only on OI-WER, a lenient metric, on JoshTalks phone set: IndicConformer 9.5, plus APIs Saaras v3 5.2, Amazon Transcribe 6.6, Gemini 3 Pro 6.6, Scribe v2 7.9. ElevenLabs's own page claims Scribe v1 8.1% (and 3.1% in intro) on FLEURS Bengali (vendor-run).

## 6. Gaps (NOT FOUND)
Official OpenAI per-minute rates, Azure rate, Mistral Voxtral rate, Groq/Together/Fireworks/OpenRouter official rates, Gladia/Rev official rates; OpenAI/ElevenLabs official per-language FLEURS tables (only the ElevenLabs Bengali page numbers); live Open ASR Leaderboard table (page is a JS app, fetch returned no data; used model cards and a blog instead); Kathbath/IndicVoices/OpenSLR-53/OOD-Speech numbers for current models; MMS, Kyutai, Moonshine, Granite, distil-whisper details; VRAM for most models; Bangla numbers for Chirp 3, Gemini 3.5, Azure current.

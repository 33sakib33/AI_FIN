# C2: Bangla ASR follow-up (research date 10 Nov 2026)
Tags: [fetched] = read on fetched page; [snippet] = search snippet only. "derived" = my arithmetic, labelled. NOT FOUND = failed.
Caveat: WebFetch returns a model-summarised page, so every number is as relayed by the fetch tool; spot-check before publication.

## Part 1. Vendor FLEURS Bengali (bn_in) figures
| Model | Result | Metric / normalisation / who ran | Source | Tag |
|---|---|---|---|---|
| Whisper large-v3 / turbo FLEURS bn | NOT FOUND. GitHub announcement says chart covers languages under 60% error, values in image only; FLEURS "transcription" column (normalised) used; Bengali not in CER list so presumably WER | OpenAI | https://github.com/openai/whisper/discussions/1762 | fetched |
| Whisper paper appendix table (arXiv 2212.04356) | NOT FOUND (fetch returned only 114k chars, Bengali row not located) | - | https://arxiv.org/pdf/2212.04356 | fetched |
| Whisper large-v3 on FLEURS Bengali | 89.4% WER (from first pass, ElevenLabs page, vendor-run competitor) | ElevenLabs | https://elevenlabs.io/speech-to-text/bengali | fetched (first pass) |
| gpt-4o-transcribe / mini / "GPT Transcribe" FLEURS bn | NOT FOUND (OpenAI audio-models post has charts only; OpenAI model pages give no WER) | OpenAI | https://openai.com/index/introducing-our-next-generation-audio-models/ | fetched |
| ElevenLabs Scribe v1/v2 | docs/models page gives no WER or per-language tier; 8.1% WER on FLEURS bn only on marketing page (first pass) | vendor | https://elevenlabs.io/docs/overview/models | fetched |
| Google Chirp 2/3, USM, Gemini 2.5/3.x FLEURS bn | NOT FOUND (search returned only Chirp 3 doc page, which has no WER) | - | https://docs.cloud.google.com/speech-to-text/docs/models/chirp-3 | snippet |
| Meta MMS FLEURS bn | NOT FOUND (not searched) | - | - | - |
| Meta Omnilingual ASR ben_Beng CER | NOT FOUND. Paper lists Bengali only in Appendix Table 25 as high-resource; per-language CER not located in the part fetched | Meta | https://arxiv.org/pdf/2511.09690 | fetched |
| Microsoft MAI-Transcribe-1.5 | Bengali IS supported (43 languages, 18 added in 1.5). No Bengali WER; only 43-language FLEURS average WER: MAI 4.86%, Scribe v2 5.53%, OAI-transcribe 5.73%, Gemini flash-lite 5.63% (Microsoft-run) | vendor | https://microsoft.ai/pdf/MAI-Transcribe-1.5-Model-Card.PDF | fetched |
| MAI-Transcribe-2 | 60 languages; Bengali not mentioned on page; FLEURS claim without per-language table | vendor | https://microsoft.ai/models/mai-transcribe-2 (via https://microsoft.ai/models/mai-transcribe-1-5/) | fetched |
| Mistral Voxtral (Mini Transcribe V2, Realtime) | Bengali NOT supported (13 languages: en, zh, hi, es, ar, fr, pt, ru, de, ja, ko, it, nl). ~4% FLEURS WER is top-10 languages only | vendor | https://mistral.ai/news/voxtral-transcribe-2 | fetched |
| Deepgram Nova-3 | Bengali (bn) supported (multilingual and monolingual lists). Not on Nova-2/Flux. No Deepgram-published WER found | - | https://developers.deepgram.com/docs/models-overview | fetched |
| AssemblyAI | Bengali listed only under Universal-2 in "Fair accuracy (>50% WER)" tier. Universal-3.5 Pro (18 languages) list not shown | AssemblyAI docs | https://www.assemblyai.com/docs/speech-to-text/pre-recorded-audio/supported-languages | fetched |
| Speechmatics | Bengali (bn) listed, Enhanced/Standard. No WER | - | https://docs.speechmatics.com/speech-to-text/languages | fetched |
| Soniox | benchmarks page has no Bengali figures (English Pipecat benchmark). 6.3 WER from first pass is own-set | vendor | https://soniox.com/benchmarks | fetched |
| Sarvam Saaras v3 | No Bengali-specific WER on blog. IndicVoices, 10 languages, Saaras v3 19.31% WER (v2.5 ~22%). Normalisation not described. Vendor-run | vendor | https://sarvam.ai/blogs/asr | fetched |

## Part 2. Independent / third-party Bangla benchmarks
| Study | Model | Test set | Metric (normalisation) | Result | Source | Tag |
|---|---|---|---|---|---|---|
| Riverborn (company run, funded by itself, no vendor ties claimed), Sept 2026, batch | Sarvam saarika:v2.5 | BanSpeech, 1,001 clips, 13 domains, 50 min, 77 clips/domain, mean 3 s | CER / WER, NFC + punctuation, digit and whitespace normalisation applied to refs and outputs | CER 6.9 [6.2-7.5] / WER 18.2 | https://raw.githubusercontent.com/riverbornai/bangla-speech-to-text-benchmark/main/README.md | fetched |
| same | Soniox stt-async-v5 | same | same | CER 8.1 / WER 21.5 | same | fetched |
| same | Deepgram nova-3 | same | same | CER 10.1 / WER 23.9 | same | fetched |
| same | Gemini 2.5 Flash | same | same | CER 13.3 / WER 27.0 | same | fetched |
| same | ElevenLabs scribe_v1 (may have been served by v2) | same | same | CER 14.7 / WER 26.0 | same | fetched |
| same | Google Chirp 2 | same | same | CER 21.9 / WER 41.4 | same | fetched |
| same | OpenAI gpt-4o-transcribe | same | same | CER 28.7 / WER 45.1 | same | fetched |
| same | Groq whisper-large-v3 | same | same | CER 30.7 / WER 71.7 | same | fetched |
| Riverborn streaming | Soniox stt-rt-v5 7.4/19.7; Sarvam saaras:v3-realtime 9.0/20.3; Deepgram nova-3 17.5/33.3; Chirp 2 23.6/43.8; gpt-4o-transcribe realtime 24.6/42.4; Scribe v2 realtime 38.6/55.4; Gemini Live 69.6/79.2 (CER/WER) | same | same | - | same | fetched |
| Riverborn caveat | Clean short clips (97% < 10 s), no phone/noise/code-switch/long-form; dialects excluded | | | | same | fetched |
| SraVaani paper (arXiv 2608.08235) | Gemini 3 Flash / Saaras v3 / IndicConformer-600M / SraVaani-1.0 | mean of 6 Bengali sets, 32.33 h (CommonVoice, FLEURS, IndicTTS, Kathbath, etc. as named in paper) | WER, lowercase + punctuation removal, same for all | 24.7 / 25.0 / 22.7 / 19.8 | https://arxiv.org/pdf/2608.08235 | fetched (SraVaani authors' own model, not neutral) |
| IndicContextEval (arXiv 2606.19157), Bengali, L5 | Sarvam Audio 12.7; Gemini 3 Flash 13.3; GPT-4o Transcribe 18.5; Gemma-3N 28.5 | IndicContextEval Bengali portion | WER (Indic NLP Library) | as listed | https://arxiv.org/pdf/2606.19157 | fetched |
| DL Sprint 4 long-form (arXiv 2602.21741) | Whisper large-v3 75.0; IndicWav2Vec 317M >40; BanglaASR small ~50; tugstugi-medium 769M base 34.8-35.9; fine-tuned 16.751 public / 15.551 private. IndicConformer 600M produced no output; OmniASR 7B too slow/messy | competition long-form hour-long audio | WER, normalisation unclear | as listed | https://arxiv.org/pdf/2602.21741 | fetched |
| DL Sprint 4 (arXiv 2603.03158) | tugstugi-medium + Silero VAD 0.368 public / 0.390 private; best pipeline 0.3667 / 0.3801; WhisperX baseline 0.79 private | same | WER | as listed | https://arxiv.org/pdf/2603.03158 | fetched |
| Ben-10 dialect (arXiv 2510.23252) | Avg over 10 regions, WER/CER ratios: Google ASR 1.03/1.03; Hishab Conformer 0.87/0.56; Wav2Vec2 (SCB) 0.89/0.62; Tugstugi 0.81/0.52; Wav2Vec2 FT Ben-10 0.83/0.53; Tugstugi FT Ben-10 0.70/0.36 | Ben-10 only (no RegSpeech12) | normalisation not stated | as listed | https://arxiv.org/pdf/2510.23252 | fetched |
| JoshTalks (first pass) | Saaras v3 5.2, Amazon 6.6, Gemini 3 Pro 6.6, Scribe v2 7.9, IndicConformer 9.5, Gemini 3 Flash 11.1 ... Nova 3 27.6 (OI-WER, lenient) | phone speech 50 h | OI-WER | - | https://elevenlabsreport.ai.joshtalks.com/ | fetched (first pass); ElevenLabs-commissioned |
| OOD-Speech, Bengali.AI, Vistaar bn, Lahaja, RegSpeech12, BanglaTalk | No usable numbers: OOD-Speech abstract has no WER; Vistaar bn already in first pass (2023, stale) | | | | https://arxiv.org/abs/2305.09688 | fetched; NOT FOUND otherwise |

## Part 3. Open Bangla models with reported WER
| Model | Params | Test set / WER / CER | Licence | Source | Tag |
|---|---|---|---|---|---|
| bangla-speech-processing/BanglaASR (Whisper small) | 0.2B (244M) | "WER 4.58%", validation split of Common Voice Bangla (7k of ~47k), not a held-out public test; normalisation not stated; self-reported | MIT | https://huggingface.co/bangla-speech-processing/BanglaASR | fetched |
| arijitx/wav2vec2-xls-r-300m-bengali | ~300M | OpenSLR-53, last 5% (10,935 utts): WER 21.73 / CER 4.73 without LM; WER 15.32 / CER 3.41 with 5-gram LM | Apache-2.0 | https://huggingface.co/arijitx/wav2vec2-xls-r-300m-bengali | fetched |
| bengaliAI/tugstugi_bengaliai-asr_whisper-medium | 0.8B (769M) | Model card empty; no WER on card. Independent: 16.75 / 15.55 (fine-tuned competition model, not this checkpoint) and base 34.8-35.9 on long-form; Bengali-Loop 34.07 (first pass) | Apache-2.0 | https://huggingface.co/bengaliAI/tugstugi_bengaliai-asr_whisper-medium | fetched |
| hishab/titu_stt_bn_fastconformer | not stated | WER/CER only in images; trained on ~18,333 h MegaBNSpeech (news 17,640 h). Ben-10 paper: avg WER 0.87 on dialects | CC-BY-NC-4.0 (non-commercial) | https://huggingface.co/hishab/titu_stt_bn_fastconformer | fetched |
| ai4bharat/indicconformer_stt_bn_hybrid_ctc_rnnt_large | ~120M | no WER on card | MIT | https://huggingface.co/ai4bharat/indicconformer_stt_bn_hybrid_ctc_rnnt_large/raw/main/README.md | fetched |
| ai4bharat/indic-conformer-600m-multilingual | 600M | SraVaani paper mean Bengali WER 22.7 over 6 sets; JoshTalks OI-WER 9.5; DL Sprint 4: produced no output | MIT | see Part 2 | fetched |
| KhushiDS/whisper-large-v3-Bengali | n/s | FLEURS eval WER 44.50 (also listed as training set) | Apache-2.0 | https://huggingface.co/KhushiDS/whisper-large-v3-Bengali | fetched |
| BuzzASR/bengali (large-v3 FT) | first pass | FLEURS WER 31.97, Common Voice 25 19.42 | MIT | first pass | fetched |
| arif11/bangla-ASR-v5 (Whisper small) | n/s | Common Voice 13 WER 36.70 | Apache-2.0 | https://huggingface.co/arif11/bangla-ASR-v5 | fetched |
| asif00/whisper-bangla (Whisper small) | 0.2B | No WER reported | Apache-2.0 | https://huggingface.co/asif00/whisper-bangla | fetched |
| Whisper large-v3/turbo Bengali FT with WER < 15 on independent test | NOT FOUND | | | | |
| Parakeet / Canary Bengali | NOT FOUND (Parakeet v3 is European languages only, first pass) | | | | |
| Sarvam / Krutrim open ASR | NOT FOUND | | | | |
| SraVaani-1.0 (FastConformer, 17 layers, d=1024) | count not stated | mean Bengali WER 19.8 | not stated | https://arxiv.org/pdf/2608.08235 | fetched |

## Part 4. Speed and VRAM of open models
| Model / hardware | Result | Source quality | Source | Tag |
|---|---|---|---|---|
| faster-whisper large-v2, RTX 3070 Ti 8GB, 13 min audio | fp16 1m03s (about 12x RT, derived), VRAM 4525 MB; batch 8 fp16 17s (about 46x, derived), 6090 MB; int8 59s, 2926 MB; int8 batch 8 16s, 4500 MB. NOTE large-v2, not v3 | SYSTRAN README | https://github.com/SYSTRAN/faster-whisper | fetched |
| faster-whisper small, CPU i7-12700K 8 threads, 13 min | int8 1m42s (about 7.6x RT, derived); int8 batch 8 51s; RAM 1477 MB | same | same | fetched |
| faster-whisper large-v3 int8, single-stream (RunPod) | RTX 4090 19.7x RT, 1.9 GB; RTX 5090 24.8x, 2.4 GB; RTX 3090 18.9x, 2.1 GB; L4 15.5x, 1.7 GB; A100 PCIe 18.1x; fp16 peak VRAM 3.3-4.4 GB | vendor blog (GPU cloud) | https://www.runpod.io/articles/guides/best-gpu-for-whisper | fetched |
| faster-whisper large-v3 RTF (GigaGPU, UK, 10 min English) fp16 / int8 | RTX 3050 0.32/0.22; RTX 4060 0.18/0.12; RTX 4060 Ti 0.13/0.09; RTX 3090 0.09/0.06; RTX 5080 0.06/0.04; RTX 5090 0.04/0.028; about 3 GB VRAM fp16 | vendor blog, low rigor | https://gigagpu.com/whisper-large-v3-rtf-by-gpu/ | fetched |
| Whisper large-v3, "x real-time" fp16/int8 | 5090 15/20; 4090 12/16; 4070 Ti Super 8/11; 4060 Ti 16GB 5/7; 4060 4/6; 3060 12GB 3/4. Software, method not stated | low-quality blog | https://dev.to/thurmon_demich/best-gpu-for-whisper-in-2026-6-cards-speed-ranked-5ci3 | fetched |
| faster-whisper large-v3, RTF (jisaku) | 4060 0.25; 4070 0.18; 4090 0.07; CPU i9-14900K about 2.5 RTF (150 s per min audio, derived from page's estimate) | low-quality blog, Japanese audio, estimated | https://jisaku.com/posts/ai-bench-faster-whisper-speed-2026 | fetched |
| Whisper large-v3-turbo, NVIDIA L4, LibriSpeech | bf16 batch 4: 41.1x RT, peak 2,299 MB; beam 4 bs 1: 26.9x, 2,121 MB | E2E Networks blog, own run | https://www.e2enetworks.com/blog/benchmarking-asr-models-nvidia-l4-parakeet-whisper-nemotron | fetched |
| Parakeet TDT 0.6B v3, NVIDIA L4 | bf16 batch 8: 238.9x RT, 5,151 MB peak | same | same | fetched |
| Parakeet on CPU | NOT FOUND (article gave no numbers) | | https://letsdatascience.com/news/parakeet-outperforms-whisper-on-low-cost-cpu-deployment-de238707 | fetched |
| IndicConformer / FastConformer 600M throughput; wav2vec2/w2v-BERT 600M | NOT FOUND | | | |
| Omnilingual CTC 300M-7B on A100, RTF 0.001-0.006; VRAM about 2-15 GiB | from first pass | mintlify docs | first pass | fetched |

## Part 5. Official API prices
| Provider / model | Price | Source | Tag |
|---|---|---|---|
| OpenAI gpt-transcribe | $0.0045 per minute (= $0.27/h, derived) | https://developers.openai.com/api/docs/models/gpt-transcribe | fetched |
| OpenAI gpt-live-transcribe | $0.017 per minute (= $1.02/h, derived) | https://developers.openai.com/api/docs/models/gpt-live-transcribe | fetched |
| OpenAI gpt-4o-transcribe | $2.50 / 1M audio input tokens, $10 / 1M output; marked Deprecated; no per-minute figure on page | https://developers.openai.com/api/docs/models/gpt-4o-transcribe | fetched |
| OpenAI gpt-4o-mini-transcribe | "$1.25" shown, unlabelled; whisper-1: NOT FOUND officially. OpenAI pricing page lists only gpt-realtime-translate $0.034/min and gpt-live-transcribe $0.017/min | https://developers.openai.com/api/docs/pricing | fetched |
| Groq whisper-large-v3 | $0.111 per hour, 10-s minimum per request; Groq lists WER 10.3% (not Bengali-specific), speed 189x | https://console.groq.com/docs/speech-to-text | fetched |
| Groq whisper-large-v3-turbo | $0.04 per hour, speed factor 216x; listed WER 12% | same, and https://console.groq.com/docs/model/whisper-large-v3-turbo | fetched |
| Sarvam speech-to-text | INR 0.49/min pay-as-you-go (INR 29.4/h), Pro 0.45, Growth 0.41; with diarisation 0.59. Billed per second. Excl. GST. Page does not name Saaras vs Saarika | https://docs.sarvam.ai/api/getting-started/pricing.md | fetched |
| Microsoft MAI-Transcribe-2 | $0.10/h introductory; MAI-Transcribe-2-Streaming $0.54/h; MAI-Transcribe-1.5 $0.36/h (microsoft.ai page). Azure pricing page shows "$-" placeholders | https://microsoft.ai/models/mai-transcribe-1-5/ ; https://azure.microsoft.com/en-us/pricing/details/cognitive-services/speech-services/ | fetched |
| Mistral Voxtral Mini Transcribe V2 | $0.003/min; Voxtral Realtime $0.006/min. No Bengali | https://mistral.ai/news/voxtral-transcribe-2 | fetched |
| Together AI batch | Whisper Large v3 $0.0015/min; Parakeet TDT 0.6B v3 $0.0015/min; Whisper v3 streaming $0.0035/min | https://together.ai/pricing | fetched |
| DeepInfra | Whisper large-v3-turbo $0.00020/min (about $0.012/h, derived); large-v3 price not on page | https://deepinfra.com/openai/whisper-large-v3-turbo | fetched |
| Fireworks | NOT FOUND (page lacked STT section) | https://fireworks.ai/pricing | fetched |
| OpenRouter | NOT FOUND (only listing seen) | https://openrouter.ai/models/openai/whisper-large-v3-turbo | snippet |
| Soniox | $0.12/h stt-rt-v6 real-time PAYG | https://soniox.com/benchmarks | fetched |
| Riverborn-compiled list prices (24 Sep 2026, third-party): Sarvam $0.31/h, Soniox $0.10, Deepgram nova-3 $0.26 batch/$0.46 streaming, ElevenLabs $0.22, Chirp 2 $0.96, gpt-4o-transcribe $0.36 est, Groq $0.11 | https://raw.githubusercontent.com/riverbornai/bangla-speech-to-text-benchmark/main/README.md | fetched |

## Assessment: Bangla WER at or below 10%
- No API has a verified plain-WER at or below 10% on an independent Bangla set. Best independent plain-WER: Sarvam saarika:v2.5 18.2% (CER 6.9%) on BanSpeech clean short clips (Riverborn, one study, 50 min). Under 10% only as CER (Sarvam 6.9, Soniox 8.1) or on lenient OI-WER (JoshTalks, commissioned by ElevenLabs) or vendor claims (Scribe 8.1% FLEURS).
- No open model has verified WER at or below 10% on an independent set. BanglaASR (Whisper small) card claims 4.58% on a Common Voice validation split (self-reported, in-distribution). Best independent open: tugstugi-medium fine-tune 15.55-16.75% on competition long-form; arijitx wav2vec2 15.32% with LM on OpenSLR-53 (in-distribution).
- Whisper large-v3 zero-shot is bad on Bangla (75% long-form, 71.7% WER Groq, 89.4% FLEURS vendor-run).

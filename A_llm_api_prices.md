# A. LLM API prices, November 2026 (data collected 10 Nov 2026)

Prices are USD per 1M tokens unless stated. Tags: [fetched] = number seen on a page I opened; [snippet] = only in a search snippet. NOTE: WebFetch returns a small-model summary of each page, not raw HTML, so [fetched] means "seen in the fetch result". Odd-looking values are flagged ANOMALY. Hints for the paper: re-verify any number that will be quoted in text.

Key source URLs
- Anthropic pricing: https://platform.claude.com/docs/en/about-claude/pricing
- Anthropic deprecations: https://platform.claude.com/docs/en/about-claude/model-deprecations
- Anthropic vision: https://platform.claude.com/docs/en/build-with-claude/vision
- OpenAI pricing: https://developers.openai.com/api/docs/pricing
- Google Gemini API pricing: https://ai.google.dev/gemini-api/docs/pricing
- Google Vertex pricing: https://cloud.google.com/vertex-ai/generative-ai/pricing
- OpenRouter list: https://openrouter.ai/api/v1/models (fetched in 100k-char chunks, offsets 0-800000; file is 832k chars; the x-ai/mistral/minimax/etc. entries were seen but the last ~32k chars (offset 800000+) were NOT read)
- Artificial Analysis: https://artificialanalysis.ai/leaderboards/models

## Table 1. Native API prices by vendor

| Vendor | Model id / name | Release (source) | Input | Output | Cached input (read) | Batch | Context | Image in / Audio in | Intro/temp discount, scheduled change | Deprecated? | AA Intelligence Index (setting, cost/task) | Source / tag |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Anthropic | Claude Fable 5.2 | 2026-11-09 (OR created) | 8 | 40 | 0.20 | 4 / 20 | 1M (OR) | image yes (OR) / audio NOT FOUND | none listed | no | NOT FOUND | platform.claude.com pricing [fetched]; OR [fetched] |
| Anthropic | Claude Mythos 5.2 | NOT FOUND | 8 | 40 | 0.20 | 4 / 20 | NOT FOUND | NOT FOUND | none listed | no | NOT FOUND | pricing page [fetched] |
| Anthropic | Claude Opus 5.5 | NOT FOUND (not seen in OR chunks read) | 4 | 20 | 0.20 | 2 / 10 | 1M ("all other models use one rate across 1M context") | image yes / audio NOT FOUND | none | no | max 59 ($10.04), xhigh 57, high 52, medium 48, low 35 | pricing page [fetched]; AA [fetched] |
| Anthropic | Claude Sonnet 5.5 (`claude-sonnet-5-5`) | 2026-09-28 (OR created) | 2 | 10 | 0.10 | 1 / 5 | 1M | image yes (OR: text,image,file) / audio NOT FOUND | none | no | max 55 ($10.02), xhigh 50, high 42, medium 31, low 26 | pricing page [fetched]; OR [fetched]; AA [fetched] |
| Anthropic | Claude Haiku 5.5 | 2026-10-07 (OR created); launch article URL suggests 2026-10-15 [snippet, unverified] | <=100K prompt: 0.10; >100K prompt: 0.50 | <=100K: 0.50; >100K: 2.50 | <=100K: 0.01; >100K: 0.05 | <=100K: 0.05 / 0.25; >100K: 0.25 / 1.25 | 1M | image yes / audio NOT FOUND | Pricing page lists NO introductory/promotional pricing. $0.10/$0.50 is the standard rate for prompts <=100K tokens; above 100K the rate is 5x. | no | max 36 ($0.41), xhigh 35, high 30, medium 25, low 19 | pricing page [fetched]; OR [fetched]; AA [fetched] |
| Anthropic | Claude Opus 5 / Sonnet 5 | NOT FOUND | Opus 5: 5; Sonnet 5: 2 | Opus 5: 25; Sonnet 5: 10 | Opus 5: 0.50; Sonnet 5: 0.20 | half | NOT FOUND | - | - | superseded, not marked deprecated | NOT FOUND | pricing page [fetched] |
| Anthropic | Claude Haiku 4.5 | - | 1 | 5 | 0.10 | 0.50 / 2.50 | NOT FOUND | - | - | not deprecated per page | NOT FOUND | pricing page [fetched] |
| OpenAI | gpt-6-astra | NOT FOUND | 10 | 50 | 1.00 | 5 / 25 (Flex/Batch tab, label inferred) | NOT FOUND (Short/Long toggle, no limits) | NOT FOUND | none | no | NOT FOUND | developers.openai.com pricing [fetched] |
| OpenAI | gpt-6.1-sol | 2026-09-29 (OR created) | 2 | 10 | 0.10 | 1 / 5 | 1.05M (OR) | image yes (OR) / audio NOT FOUND | Page says "GPT-5.6 Sol" promo pricing runs until 30 Nov 2026 - name mismatch, unclear if same model | no | max 55 ($1.27), xhigh 52, high 50, medium 46, low 35 | OpenAI [fetched]; OR [fetched]; AA [fetched] |
| OpenAI | gpt-6.1-terra | 2026-10-26 (OR created) | 1.00 | 5.00 | 0.05 | 0.50 / 2.50 | 1.05M (OR) | image yes (OR) / audio NOT FOUND | none | no | max 51 ($0.96), xhigh 45, high 42, medium 38, low 29, non-reasoning 31 | OpenAI [fetched]; OR [fetched]; AA [fetched] |
| OpenAI | gpt-6-luna | 2026-09-22 (OR created for luna-pro) | 0.10 | 0.50 | 0.01 | 0.05 / 0.25 | 1.05M (OR, luna-pro) | image yes (OR) / audio NOT FOUND | none | no | max 28 ($0.15), xhigh 23, high 21, medium 18, low 10, non-reasoning 9 | OpenAI [fetched]; OR [fetched]; AA [fetched] |
| OpenAI | Other tiers on page | - | Fast (ex-Priority) 2x; Ultrafast for astra/sol only (sol 12/60) | | | | | | | | | OpenAI [fetched] |
| OpenAI | gpt-realtime-2.1-mini (audio/realtime) | NOT FOUND | audio 10; text 0.60; image 0.80 | audio 20; text 2.40 | audio 0.30 | - | - | audio+image in | - | - | - | OpenAI [fetched] |
| Google | gemini-4-argon | 2026-10-13 (OR created) | Vertex page: 2.00 until 30 Nov 2026, 4.00 from 1 Dec 2026 | 10.00 -> 20.00 | 0.10 -> 0.20 | Flex/Batch 1.00/5.00 -> 2.00/10.00 (tiers inferred by summarizer) | 1,048,576 | image, video, audio yes | Intro ends 30 Nov 2026; doubles 1 Dec 2026. Vertex calls the promo "50% credits back on net spend". Non-global endpoints +10%. | no | high 50 ($9.95) | Vertex [fetched]; aipricing.guru [fetched, secondary]; AA [fetched]. NOT on ai.google.dev pricing page (fetched) |
| Google | gemini-3.8-flash | 2026-09-02 (OR created) | Vertex page global: 0.75 through 31 Dec 2026; 1.50 from 1 Jan 2027 | 3.75 -> 7.50 | 0.075 -> 0.15 | Flex/Batch 0.375/1.875 -> 0.75/3.75 | 1,048,576 (OR) | image, video, audio yes | Intro ends 31 Dec 2026; doubles 1 Jan 2027 | no | high 31 ($7.77), medium 30 ($6.26), low 23 | Vertex [fetched]; OR [fetched]; AA [fetched]. NOT on ai.google.dev pricing page (fetched) |
| Google | gemini-3.5-flash | NOT FOUND | 1.50 | 9.00 | 0.15 | 0.75 / 4.50 | NOT FOUND | NOT FOUND | none | no | NOT FOUND | ai.google.dev pricing [fetched] |
| Google | gemini-3.1-flash-lite | NOT FOUND | 0.25 (text/image/video); 0.50 audio | 1.50 | 0.025 (audio 0.05) | 0.125 / 0.75 | NOT FOUND | image, video, audio yes | none | no | NOT FOUND | ai.google.dev pricing [fetched] |
| Google | gemini-3.1-pro-preview | NOT FOUND | 2.00 (<=200k); 4.00 (>200k) | 12.00; 18.00 | 0.20; 0.40 | 1.00 in / 6.00 out (<=200k) | NOT FOUND | NOT FOUND | none | preview | NOT FOUND | ai.google.dev pricing [fetched] |
| xAI | grok-4.7 | 2026-09-21 (OR created) | 2.00 | 6.00 | 0.50 | supported, discount not shown on page; OR `:batch` variant 1.60/4.80 | 500k (>200k requests billed at different, unlisted rates) | image yes (JPG/PNG, <=20 MiB, no count limit); audio NO (text+image in) | none seen | page links "Model Retirement (May 15, 2026)", names NOT FOUND | xhigh 35 ($7.77), high 35 ($6.18), low 31 | docs.x.ai [fetched]; OR [fetched]; AA [fetched] |
| DeepSeek | `deepseek-flash` (= V4.1-Flash-1017) | 2026-09-10 (V4.1 Flash, OR); snapshot 2026-10-17 | NOT FOUND on official page (page lists names only) | NOT FOUND | NOT FOUND | NOT FOUND | 1,048,576 (OR) | image yes per OR (`~deepseek-flash-latest`: text,image); audio NOT FOUND | NOT FOUND | `deepseek-v4-flash` and `deepseek-v4-flash-vision-exp` retired, routed to Flash and billed at Flash rate (no date) | V4.1 Flash 1017: max 33 ($0.60), high 29, non-reasoning 19 | api-docs.deepseek.com [fetched]; AA [fetched] |
| DeepSeek | `deepseek-v4-pro` | NOT FOUND | NOT FOUND on official page | NOT FOUND | NOT FOUND | - | 1,048,576 (OR) | text only (OR) | - | - | NOT FOUND | see OR table |
| Alibaba | qwen3.8-max (0902 snapshot) | 2026-09-03 | 2.00 | 6.00 | 0.25 (OR) | OR `:batch` 1.15/3.45 | 1M | image, video yes / audio NO (qwen3.8-omni-flash has audio) | none seen | 0803 checkpoint superseded by 0902 | Qwen3.8 Max (0902): 34 ($10.02) | Alibaba Model Studio page had NO prices [fetched]; prices from OR page for Alibaba Cloud Int. provider [fetched] |
| Alibaba | qwen3.8-plus | NOT FOUND (Model Studio list shows qwen3.7-plus, not 3.8-plus) | NOT FOUND | NOT FOUND | | | | | | | NOT FOUND | alibabacloud.com model list [fetched] |
| Alibaba | qwen3.8-flash | 2026-08-26 (OR) | 0.15 (OR) | 0.47 (OR) | 0.016 | - | 1M | image, video yes; qwen3.8-omni-flash adds audio | none | - | NOT FOUND | OR [fetched]; native price NOT FOUND |
| Moonshot | kimi-k3.1-pro | 2026-10-23 (OR page "Oct 23, 2026") | 2.00 | 10.00 | 0.20 | 60% of standard price (batch) | 1,048,576 | image, video yes; audio NOT FOUND | none seen on OR; official page tables did not render | K2 series closed to new users from 31 Oct 2026; all K2 retire by end Dec 2026 | 46 ($3.68) | Moonshot as provider on OR page [fetched]; platform.kimi.ai/docs/pricing/chat for batch/deprecation [fetched, tables not rendered] |
| Zhipu / Z.ai | GLM-5.3 | NOT FOUND (OR glm-5.3-prime 2026-09-23) | 1.40 | 4.40 | 0.26 | - | 1M (OR) | text only (OR) | none | - | max 32 ($5.01), low 23 | docs.z.ai [fetched]; AA [fetched] |
| Zhipu / Z.ai | GLM-5.3-Flash | 2026-08-26 (OR) | 0.15 | 0.50 | 0.03 | OR `:batch` 0.03/0.061 | 1,048,576 (OR) | image, video (OR) | none | - | NOT FOUND | docs.z.ai [fetched]; OR [fetched] |
| Zhipu / Z.ai | GLM-5.3-FlashX | 2026-09-18 (OR) | 0.37 | 1.25 | 0.075 | - | 1M | image, video (OR) | none | - | NOT FOUND | docs.z.ai [fetched] |
| Zhipu / Z.ai | GLM-4.7-Flash, GLM-4.5-Flash, GLM-4.6V-Flash | - | FREE | FREE | free | - | NOT FOUND | 4.6V-Flash: image | free tier | - | - | docs.z.ai [fetched] |
| Zhipu / Z.ai | GLM-4.6V / 4.6V-FlashX / OCR | - | 0.30 / 0.04 / 0.03 | 0.90 / 0.40 / 0.03 | 0.05 / 0.004 | - | NOT FOUND | image; billed per token, no separate per-image rule | Cache storage "limited-time free", no expiry date | - | - | docs.z.ai [fetched] |
| Mistral | Mistral Large (mistral.ai pricing page) | NOT FOUND | 0.50 | 1.50 | NOT FOUND (cache "up to 90% off") | Batch -50% | NOT FOUND | NOT FOUND | none | page does not list Large 4, Medium, Small | NOT FOUND | mistral.ai/pricing [fetched]. Page shows only "Mistral Large"; unclear whether it is Large 4 |
| MiniMax | MiniMax-M3.1-Flash | 2026-10-19 (OR) | 0.075 | 0.30 | 0.0075 | OR `minimax-m3` batch exists | 1M | image, video (OR list) | none | - | 29 ($0.49) | OR page, MiniMax as provider [fetched]. No native MiniMax page fetched |

## Table 2. OpenRouter prices (same models plus open-weight)

Prices converted from per-token values in the OR JSON [fetched]. "created" = OR listing date (not necessarily vendor release). Many models have a `:batch` variant listed at a different price.

| OR id | created | Context | Input | Output | Cache read | Input modalities | Notes |
|---|---|---|---|---|---|---|---|
| anthropic/claude-fable-5.2 | 2026-11-09 | 1M | 8 | 40 | 0.20 | text,image,file | matches native |
| anthropic/claude-sonnet-5.5 | 2026-09-28 | 1M | 2 | 10 | 0.10 | text,image,file | matches native |
| anthropic/claude-haiku-5.5 | 2026-10-07 | 1M | 0.10 | 0.50 | 0.01 | text,image,file | OR shows only the <=100K rate; native has 5x rate above 100K |
| anthropic/claude-opus-5.5 | NOT FOUND in chunks read | | | | | | not seen |
| openai/gpt-6.1-sol (and -pro) | 2026-09-29 | 1.05M | 2 | 10 | 0.10 | text,image,file | |
| openai/gpt-6.1-terra (and -pro) | 2026-10-26 | 1.05M | 1 | 5 | 0.05 | text,image,file | |
| openai/gpt-6-luna-pro | 2026-09-22 | 1.05M | 0.10 | 0.50 | 0.01 | text,image,file | plain gpt-6-luna id not seen on OR in chunks read |
| google/gemini-4-argon | 2026-10-13 | 1,048,576 | 2.00 | 10.00 | 0.10 | text,image,file,audio,video | OR also shows image price 0.000002 per image unit (field `image`) - meaning of unit NOT verified |
| google/gemini-3.8-flash | 2026-09-02 | 1,048,576 | 0.825 | 4.125 | 0.0825 | text,image,video,file,audio | this equals the Vertex NON-global rate (0.75 x 1.1), not the global 0.75. `:batch` 0.375/1.875 |
| google/gemini-omni-1.2-flash / 1.1-flash | 2026-11-?? / 2026-10-?? | 131,072 | 1.50 | 9.00 | n/a | text,image,video | |
| google/gemini-nano-banana-2.1 | 2026-10-?? | 65,536 | 1.50 | 7.50 | n/a | text,image | |
| x-ai/grok-4.7 | 2026-09-21 | 500k | 2.00 | 6.00 | 0.50 | text,image,file | `:batch` 1.60/4.80 (cache 0.40) |
| deepseek/deepseek-v4.1-flash | 2026-09-10 | 1,048,576 | headline 0.006 (Relace); typical provider 0.10-0.30 | headline 0.50; typical 0.42-1.20 | 0.005-0.03 | text,image | ANOMALY: headline input is the cheapest of ~37 providers (Relace). Most providers $0.12-0.30 in / $0.42-1.20 out. List-JSON showed 0.051/0.567 for the default |
| ~deepseek/deepseek-flash-latest | 2026-09-14 | 1,048,576 | 0.006 | 0.50 | 0.005 | text,image | |
| deepseek/deepseek-v4.1-flash-1017 | 2026-10-17 | 1,048,576 | 0.006 | 0.50 | 0.005 | text,image | |
| ~deepseek/deepseek-pro-latest | 2026-09-14 | 1,048,576 | 0.0999 | 8.00 | 0.0999 | text | ANOMALY pricing shape (input 0.1, output 8) |
| deepseek/deepseek-v4-pro-0813 | 2026-08-12 | 1,048,576 | 0.111 | 4.44 | 0.097 | text | |
| deepseek/deepseek-v4-flash-0731 | 2026-07-31 | 1,048,576 | 0.0434 | 0.30 | 0.035 | text | |
| qwen/qwen3.8-max-0902 | 2026-09-03 | 1M | 2.00 | 6.00 | 0.25 | text,image,video | `:batch` 1.15/3.45 (ctx 262k) |
| qwen/qwen3.8-max-prime | 2026-09-23 | 1M | 4.00 | 12.00 | 0.50 | text,image,video | higher-throughput SKU, 2x price |
| qwen/qwen3.8-flash | 2026-08-26 | 1M | 0.15 | 0.47 | 0.016 | text,image,video | |
| qwen/qwen3.8-omni-flash | 2026-09-21 | 1M | 0.15 | 0.47 | 0.016 | text,image,audio,video | |
| qwen/qwen3.8-27b (open weight) | 2026-08-14 | 1,024,000 | 0.15 | 1.875 | 0.0375 | text,image,video | `:batch` 0.16/2.00 (ctx 262k) |
| qwen/qwen3.7-flash | 2026-07-?? | 1M | 0.03 | 0.13 | 0.006 | text,image,video | |
| qwen/qwen3.5-9b | 2026-03-?? | 262,144 | 0.17 | 0.25 | n/a | text,image,video | small open weight |
| moonshotai/kimi-k3.1-pro | 2026-10-23 | 1,048,576 | 2.00 | 10.00 | 0.20 | text,image,video | many providers; 1.50-4.00 in. Moonshot "Highspeed" 4/20 |
| moonshotai/kimi-k3 | 2026-07-?? | 1,048,576 | listed 0.192 | listed 16.00 | 0.182 | text,image,video | ANOMALY values; batch 2.28/11.40 |
| moonshotai/kimi-k2.6 / k2.7-code | 2026 | 262k | 0.65 / 0.60 | 3.41 / 3.50 | 0.15 / 0.16 | text,image | K2 series retiring |
| z-ai/glm-5.3-prime | 2026-09-23 | 1M | 2.80 | 8.80 | 0.56 | text | differs from Z.ai native GLM-5.3 (1.40/4.40) |
| z-ai/glm-5.3 :batch | 2026-08-?? | 1,048,576 | 0.45 | 2.00 | 0.10 | text | |
| z-ai/glm-5.3-flash | 2026-08-26 | 1,048,576 | 0.15 | 0.50 | 0.03 | text,image,video | matches Z.ai native |
| z-ai/glm-5.3-flashx | 2026-09-18 | 1,048,576 | 0.37 | 1.25 | 0.075 | text,image,video | matches native |
| ~z-ai/glm-flash-latest | 2026-08-27 | 1,048,576 | 0.0335 | 0.083 | 0.03 | text,image,video | ANOMALY (looks like cheapest-provider alias) |
| z-ai/glm-4.7-flash | 2026-01-?? | 200,000 | 0.0605 | 0.40 | n/a | text | small open weight |
| mistralai/mistral-large-4-0 | 2026-10-06 | 1,048,576 | 0.70 | 2.10 | 0.07 | text,image | differs from mistral.ai page "Mistral Large" 0.50/1.50 |
| mistralai/mistral-small-2603 | 2026-03-?? | 262,144 | 0.15 | 0.60 | 0.015 | text,image | |
| mistralai/ministral-3b / 8b / 14b-2512 | 2025-12 | 131k / 262k / 262k | 0.10 / 0.15 / 0.20 | 0.10 / 0.15 / 0.20 | 0.01 / 0.015 / 0.02 | text,image | |
| minimax/minimax-m3.1-flash | 2026-10-19 | 1M | 0.075 | 0.30 | 0.0075 | text,image,video | |
| minimax/minimax-m3 | 2026-05-?? | 1,048,576 | 0.30 | 1.20 | 0.06 | text,image,video | batch 0.224/0.88 |
| minimax/minimax-m2.7 | 2026-03-?? | 196,608 | 0.21 | 0.84 | 0.042 | text | |
| google/gemma-4-26b-a4b-it | 2026-04-03 | 262,144 | 0.0765 | 0.255 | 0.0425 | text,image,video | `:free` variant exists (0/0) |
| google/gemma-4-31b-it | 2026-04-02 | 262,144 | 0.20 | 0.40 | - | text,image,video | `:free` variant exists (0/0) |
| google/gemma-3-27b-it / 12b / 4b | 2025-03 | 131,072 | 0.08 / 0.05 / 0.05 | 0.45 / 0.15 / 0.10 | 0.04 / - / - | text,image | older |
| openai/gpt-oss-120b | 2025-08 | 131,072 | 0.15 | 0.60 | 0.075 | text | `:batch` 0.0296/0.136 |
| openai/gpt-oss-20b | 2025-08 | 131,072 | 0.03 | 0.13 | 0.03 | text | `:batch` 0.024/0.112 |
| openai/gpt-oss-safeguard-20b | 2025-10 | 131,072 | 0.075 | 0.30 | 0.0375 | text | |
| meta-llama/llama-4-maverick | 2025-04 | 524,288 | 0.35 | 1.00 | 0.17 | text,image | |
| meta-llama/llama-4-scout | 2025-04 | 1,310,720 | 0.10 | 0.30 | - | text,image | |
| meta-llama/llama-3.3-70b-instruct | 2024-12 | 131,072 | 0.59 | 0.79 | 0.295 | text | |
| meta-llama/llama-3.1-8b-instruct | 2024-07 | 131,072 | 0.02 | 0.04 | - | text | |
| meta-llama/llama-3.2-3b / 1b | 2024-09 | 131k / 60k | 0.05 / 0.027 | 0.33 / 0.20 | - | text | |
| nvidia/nemotron-3.5-lightning | 2026-08-?? | 262,144 | 0.07 | 0.20 | 0.04 | text | `:free` exists |
| nvidia/nemotron-3-super-120b-a12b | 2026-03 | 1,048,576 | 0.075 | 0.40 | - | text | |
| nvidia/nemotron-3-ultra-550b-a55b | 2026-06 | 262,144 | 0.60 | 2.40 | 0.12 | text | `:free` exists |
| microsoft/phi-4 | 2025-01 | 16,384 | 0.07 | 0.14 | - | text | |

Caveats: (a) The last ~32k chars of the OR JSON (offset 800000) were not read. (b) OR lists per-token prices as returned in the JSON; some `~...-latest` aliases and kimi-k3 / glm-5.2 entries had implausible values (e.g. input of 0.000000006 per token = $0.006/M) that I could not cross-check; treat as ANOMALY. (c) The fetch tool summarises pages; dates written "2026-xx-??" were not converted.

## Table 3. Confirm / contradict for the prior-draft claims

| # | Claim | Verdict | Evidence |
|---|---|---|---|
| 1 | Claude Haiku 5.5: $0.10 in / $0.50 out (temporary discount? list price?) | CONFIRM, with a correction | Anthropic pricing page: $0.10 / $0.50 for prompts <=100K tokens; $0.50 / $2.50 for prompts >100K (cache read 0.01 / 0.05; batch half). The page lists NO introductory discount. So $0.10/$0.50 is the list price only for short prompts; long prompts cost 5x. OR shows 0.10/0.50. [fetched] platform.claude.com/docs/en/about-claude/pricing; openrouter.ai/api/v1/models. Secondary articles mention "75% below Haiku 4.5" [snippet] (braindetox.kr, aiweekly.co) |
| 2 | GPT-6 Luna: $0.10 / $0.50 | CONFIRM | OpenAI pricing page: gpt-6-luna $0.10 in, $0.01 cached, $0.50 out; Flex/Batch $0.05/$0.25. OR gpt-6-luna-pro 0.10/0.50. [fetched] developers.openai.com/api/docs/pricing |
| 3 | Gemini 3.8 Flash: $0.75 / $3.75, doubling to $1.50 / $7.50 on 1 Jan 2027 | CONFIRM (Vertex global); partial caveat | Vertex pricing page: intro through 31 Dec 2026 $0.75/$3.75 (global), standard from 1 Jan 2027 $1.50/$7.50. Non-global 0.825/4.125 (OR shows this 0.825/4.125 figure). NOT listed on ai.google.dev pricing page (fetched). [fetched] cloud.google.com/vertex-ai/generative-ai/pricing; secondary [snippet] ecorpit.com title "price doubles 1 January" |
| 4 | GPT-6.1 Terra: $1 / $5 | CONFIRM | OpenAI page 1.00 / 0.05 cached / 5.00; batch 0.50/2.50. OR 1/5. [fetched] |
| 5 | Qwen3.8-Max: $2 / $6 | CONFIRM for `qwen3.8-max-0902`; CONTRADICT for `qwen3.8-max-prime` | OR page: 0902 = $2/$6; Prime SKU = $4/$12. Native Alibaba page had no prices. [fetched] openrouter.ai/qwen/qwen3.8-max-0902, API list |
| 6 | Claude Sonnet 5.5: $2 / $10 | CONFIRM | Anthropic page and OR. cache read $0.10, batch $1/$5. [fetched] |
| 7 | Kimi K3.1 Pro: $2 / $10 | CONFIRM | OR page lists Moonshot AI as provider at $2/$10 (cache $0.20); other providers $1.50-$4.00 in. Official Moonshot pricing table did not render in fetch. [fetched] openrouter.ai/moonshotai/kimi-k3.1-pro; snippet title "official $2 / $10 per MTok" qcode.cc [snippet] |
| 8 | Claude Opus 5.5: $4 / $20 | CONFIRM | Anthropic page: $4/$20, cache read $0.20, batch $2/$10. Note older Opus 4.x/5 are $5/$25. [fetched] |
| 9 | "Gemini 4 Argon" price change on 1 Dec 2026 | CONFIRM | Vertex page: promo $2.00/$10.00 (cached 0.10) through 30 Nov 2026; $4.00/$20.00 (cached 0.20) from 1 Dec 2026. aipricing.guru says "Introductory pricing ends 2026-11-30" and tags itself unverified/overdue. The ai.google.dev pricing page did not list Argon in the fetch. [fetched] cloud.google.com/vertex-ai/generative-ai/pricing; https://www.aipricing.guru/models/gemini-4-argon/ |

Additional surprises: Anthropic has a new top tier "Claude Fable 5.2" at $8/$40 (and Mythos 5.2 at $8/$40); OpenAI has gpt-6-astra at $10/$50; Opus 5.5 ($4/$20) is cheaper than Opus 5 / 4.x ($5/$25); AA ranks Claude Opus 5.5 (max 59) highest among models fetched.

## Table 4. Image / audio input billing rules

| Vendor | Rule | Source / tag |
|---|---|---|
| Anthropic | tokens = ceil(w/28) x ceil(h/28), billed at the model's input price. Standard tier (models before 4.7): max long edge 1,568 px, max 1,568 tokens. High-res tier (Claude 4.7 and later): long edge 2,576 px, max 4,784 tokens. Examples: 1000x1000 = 1,296; 1920x1080 = 1,560 (std) / 2,691 (hi-res); 3840x2160 = 1,560 / 4,784. Limits: 100 images/request on 200k-context models, 600 on others; 8000x8000 px max; 10 MB base64. Note: Claude 4.7+ tokenizer yields ~30% more tokens for same text. Audio: NOT FOUND | platform.claude.com/docs/en/build-with-claude/vision [fetched] |
| OpenAI | Images become input tokens at model input price; detail level matters ("low does not always use fewer tokens than high"; gpt-5.4 family: low = 6,144-patch budget). gpt-5.5: up to 2,500 patches at high, 10,000 at original. NO GPT-6 formula found (page truncated before "Calculating costs"). Audio: Realtime gpt-realtime-2.1 audio in $32 / out $64; -mini audio in $10 / out $20; gpt-live-1 $0.05/min; live transcribe $0.017/min | developers.openai.com/api/docs/guides/images-vision [fetched, partial]; pricing page [fetched] |
| Google | Same per-token input rate for text/image/video/audio on Argon and 3.8 Flash (Vertex). Gemini 3.1 Flash-Lite has separate audio rate ($0.50 vs $0.25). Live API: audio 25 tokens/s, image 258 tokens each (as stated on Vertex page, may not apply to standard requests). 3.1 Flash Live Preview: audio in $3.00/M or $0.005/min | Vertex [fetched]; ai.google.dev [fetched] |
| xAI | Image input JPG/PNG up to 20 MiB, no limit on count; token formula NOT FOUND. Voice API: STT $0.10/hr batch, $0.20/hr streaming; TTS $15 per 1M chars | docs.x.ai [fetched] |
| Z.ai | Vision models billed per token at listed rates; no separate per-image fee (GLM-4.6V 0.30/0.90; 4.6V-FlashX 0.04/0.40) | docs.z.ai [fetched] |
| Moonshot, Qwen, DeepSeek, Mistral, MiniMax | image token rules NOT FOUND (official pages did not render those tables). OR lists image/video input modalities for Kimi K3.x, Qwen3.8, DeepSeek V4.1 Flash, MiniMax M3.x, Mistral Large 4 | OR [fetched] |

## Table 5. Deprecated / retired models (do not cite as current)

| Vendor | Model | Status | Dates | Source |
|---|---|---|---|---|
| Anthropic | claude-sonnet-4-5-20250929 | Deprecated, still live | deprecated 30 Sep 2026, retires 30 Nov 2026 | [fetched] model-deprecations |
| Anthropic | claude-mythos-preview | Deprecated | 9 Jun 2026; retirement TBA | [fetched] |
| Anthropic | claude-opus-4-1-20250805 | Retired | dep 5 Jun 2026, retired 5 Aug 2026 | [fetched] |
| Anthropic | claude-opus-4-20250514, claude-sonnet-4-20250514 | Retired | retired 15 Jun 2026 | [fetched] |
| Anthropic | claude-3-haiku-20240307 | Retired | 20 Apr 2026 | [fetched] |
| Anthropic | claude-3-7-sonnet, claude-3-5-haiku | Retired | 19 Feb 2026 | [fetched] |
| Anthropic | claude-3-opus | Retired | 5 Jan 2026 | [fetched] |
| Anthropic | claude-3-5-sonnet (both versions) | Retired | 28 Oct 2025 | [fetched] |
| Anthropic | claude-2.x, claude-3-sonnet, claude-1.x, claude-instant | Retired | 2024-2025 | [fetched] |
| Google | Gemini 2.0 Flash, Gemini 2.0 Flash-Lite | Shut down | 1 Jun 2026 | ai.google.dev pricing [fetched] |
| DeepSeek | deepseek-v4-flash, deepseek-v4-flash-vision-exp | Retired names; calls routed to V4.1-Flash-1017 at Flash price | no date given | api-docs.deepseek.com [fetched] |
| Moonshot | Kimi K2 series | closed to new users from 31 Oct 2026; all retire by end Dec 2026 | | platform.kimi.ai [fetched] |
| xAI | models in "Model Retirement (May 15, 2026)" guide | names NOT FOUND (guide not opened) | 15 May 2026 | docs.x.ai [fetched] |
| OpenAI | legacy GPT-4.1 / 4.1-mini fine-tunes only appear as legacy fine-tuning rates; fine-tuning closed to new users. No deprecation list for base models found | | | OpenAI pricing [fetched] |
| Z.ai, Mistral, MiniMax, Alibaba | deprecation lists NOT FOUND (pages did not mark any) | | | |

## Gaps (NOT FOUND)
- Official native pricing: DeepSeek, Qwen (Model Studio), Kimi (tables did not render), Mistral (only "Mistral Large" shown), MiniMax.
- Audio input support and billing for Claude, GPT-6 text models, Kimi, DeepSeek, MiniMax.
- GPT-6 image-token formula; xAI image-token formula; Alibaba/Moonshot/DeepSeek image formulas.
- AA scores for Gemma 4 31B (4), gpt-oss (none shown), Mistral Large 4, Qwen3.8 Flash, GLM-5.3-Flash. AA page gave no update date.
- OpenRouter: Claude Opus 5.5 id, gpt-6-luna (non-pro) id, last 32k chars of JSON.

# G3: Agentic tasks and RAG - quality and token usage (collected 2026-11-10)

Tags: [fetched] = number seen on a page I opened. [snippet] = only in a search snippet (none used; the search tool returned links only). "Aggregator" = BenchLM etc. mirroring vendor claims; BenchLM says most rows are PROVIDER SELF-REPORTS, not independent runs. Parameter counts are NOT listed on BenchLM; sizes below are only what the model NAME implies and are flagged "name-implied".

## PART 0 - Verification of prior-draft claims

| Claim | Verdict | Evidence | Source / tag |
|---|---|---|---|
| Opus 5.5 = 89.9 SWE-bench Pro | CONFIRMED as listed (self-report, aggregator). But Claude Fable 5.2 is 93%, above it | BenchLM, verified 2026-11-09; 83 of 87 rows provider self-reports; page notes OpenAI July 2026 audit estimated ~30% of public task split broken | https://benchlm.ai/benchmarks/swePro [fetched] |
| Sonnet 5.5 = 81.3 SWE-bench Pro | CONFIRMED as listed (same caveats) | same | same [fetched] |
| Qwen3.8 27B = 61.7 SWE-bench Pro | CONFIRMED as listed ("Qwen3.8-27B", open weights Yes, 61.7%). Size 27B is name-implied | same | same [fetched] |
| Kimi K3.1 Pro 67% Terminal-Bench 4.0 (AA run) | CONFIRMED (AA Index v5 article lists Kimi K3.1 Pro 67% TB 4.0). Note: AA says weights NOT yet released; Index score 46 | AA v5 article | https://artificialanalysis.ai/articles/artificial-analysis-intelligence-index-v5 [fetched]; "weights not released" also in AA open-weights page https://artificialanalysis.ai/models?group=open [fetched] |
| Sonnet 5.5 64% Terminal-Bench 4.0 (AA run) | PARTLY: 63.94% is on the official Terminal-Bench 4.1 board (Claude Code, max reasoning), NOT an AA run, and is 4.1 not 4.0. AA v5 article did not state a Sonnet 5.5 TB score | BenchLM mirror of tbench.ai, 2026-11-09 | https://benchlm.ai/benchmarks/aaTerminalBench4 [fetched] |
| GLM-5.3-Flash 33% Terminal-Bench | CONTRADICTED/unmatched: tbench 4.1 board shows GLM-5.3-Flash 35.45% (Claude Code, no reasoning). No 33% found | same | same [fetched] |
| GPT-6.1 Sol 65% AutomationBench-AA | COULD NOT CHECK / likely wrong. AA pages I opened give no GPT-6.1 Sol AutomationBench-AA number. AA v4.3 (Sep 7) lists GPT-6 Astra (max) 68.5%, Grok 4.6 66.7%, GLM-5.3 (max) 62.2%. BenchLM "AutomationBench" (provider self-reports, possibly a different version) lists GPT-6.1 Sol 36.1%. AA v5 article: Gemini 4 Argon (high) 78% | https://artificialanalysis.ai/articles/artificial-analysis-intelligence-index-v4-3 [fetched]; https://benchlm.ai/benchmarks/automationbench [fetched]; v5 article [fetched] |

## PART 1 - Quality scores

### 1a Coding agents

SWE-bench Pro (BenchLM, 2026-11-09, mostly self-reports; https://benchlm.ai/benchmarks/swePro [fetched])

| Model | Score | Open weights | Size note |
|---|---|---|---|
| Claude Fable 5.2 | 93% | No | - |
| Claude Opus 5.5 | 89.9% | No | - |
| Claude Sonnet 5.5 | 81.3% | No | - |
| Claude Opus 5 | 79.2% | No | - |
| GPT-5.6 Sol | 64.6% | No | - |
| Ling 3.1 Flash | 68.7% | Yes | not listed |
| Qwen3.8 Max | 67.7% | Yes (per page) | not listed |
| Beam 1.0 501B-A23B (also FP8 65.9, NVFP4 65.6) | 66.1% | Yes | 501B total / 23B active (name-implied) |
| Ornith-1.5-397B | 65.1% | Yes | 397B (name) |
| Qwen3.8-27B | 61.7% | Yes | 27B (name-implied) - fits 1 big GPU |
| Ornith-1.5-35B-A3B | 59.6% | Yes | 35B/3B active (name) |
| GLM-5.2 | 62.1% | Yes | not listed |
| MiniMax M3 | 59% | Yes | not listed |
| Qwen3.6-27B | 53.5% | Yes | 27B (name) |
| DeepSeek V4 Pro 0813 | 55.4% | Yes | not listed |
| Qwen3.6-35B-A3B | 49.5% | Yes | 35B/3B active (name) |
| Granite 4.2 30B | 33.3% | Yes | 30B (name) |

Terminal-Bench 4.1 official board (tbench.ai, mirrored by BenchLM 2026-11-09; https://benchlm.ai/benchmarks/aaTerminalBench4 [fetched]). Score depends heavily on harness and reasoning level.

| Model (harness, effort) | Score |
|---|---|
| Claude Opus 5.5 (Claude Code, max) | 65.76% |
| Claude Sonnet 5.5 (Claude Code, max) | 63.94% |
| GPT-6.1 Sol (Codex, max) | 60.91% |
| GPT-6 Astra (Codex, max) | 60.30% |
| Claude Fable 5.1 (Claude Code, xhigh) | 57.58% |
| GLM-5.3 (Claude Code, max) | 41.21% |
| GLM-5.3-Flash (Claude Code, no reasoning) | 35.45% |
| Qwen3.8-Max-0902 (Claude Code, max) | 26.97% |
| Gemini 3.8 Flash (mini-SWE-agent, high) | 18.18% |
Same page: Terminal-Bench 4.0 table dated 2026-08-28 has Opus 5.5 leading at 64.85% (only that number retrieved).
Opus 5 effort sweep: low 34.85, medium 45.15, high 49.70, xhigh 53.33, max 52.12 (same page) - effort level changes score by ~18 points.

Artificial Analysis Terminal-Bench 4.0 (66 tasks, 3 runs): v4.3 article Sep 2026: GPT-6 Astra (max) 59.1%, Fable 5.1 52.0%, Opus 5 49.0%, GPT-5.6 Sol 39.9% [fetched] https://artificialanalysis.ai/articles/artificial-analysis-intelligence-index-v4-3 . v5 article (Oct 27): Kimi K3.1 Pro 67% [fetched] (URL above).

AA Coding Agent Index v2.0 = mean of FrontierCode v1.1 (100 tasks), Terminal-Bench 4.0 (66), SWE-Atlas-QnA-AA (124); also reports tokens (input/cached/cache-write/reasoning/output) and cost per task, but the methodology page gives no values [fetched] https://artificialanalysis.ai/de/methodology/coding-agents-benchmarking . Index v5: FrontierCode 2.0: Opus 5.5 46%, Sonnet 5.5 42% [fetched] v5 article.

SWE-bench Verified, Aider Polyglot, LiveCodeBench: NOT FOUND (not retrieved in budget; swebench.com bash-only page returned no table: https://www.swebench.com/bash-only.html [fetched, empty]).

### 1b Computer-use / web agents
OSWorld-Verified (BenchLM, 2026-11-10, 34 of 37 rows self-reports; scores across protocols not comparable; https://www.benchlm.ai/benchmarks/osWorldVerified [fetched])

| Model | Score | Open | Size note |
|---|---|---|---|
| Qwen3.8 Max | 86.1% | Yes | - |
| Claude Fable 5 / Mythos 5 | 85% | No | - |
| Qwen3.8-27B | 84.3% | Yes | 27B name-implied |
| Claude Opus 4.8 | 83.4% | No | - |
| Holo3-35B-A3B (H Company) | 82.6% | Yes | 35B/3B active (name) |
| MiMo-V2.6-Flash | 80.8% | Yes | - |
| UI-Mate-27B (Tencent) | 77% | Yes | 27B (name) |
| MiniMax M3 | 70.1% | Yes | - |
| UI-Mate-9B | 66.2% | Yes | 9B (name) |
| Kimi K2.5 | 63.3% | Yes | - |
WebArena / WebVoyager: NOT FOUND. Online-Mind2Web (HAL, old 2025 data): SeeAct+GPT-5 Medium 42.3% acc, Browser-Use+Sonnet 4 40.0% [fetched] https://hal.cs.princeton.edu/ (stale; HAL paused adding models).

### 1c Business workflow / tool calling
| Item | Value | Source / tag |
|---|---|---|
| BFCL v4 top | BTL-3 88.5%, then Atria Dawn Preview 77.0%, Qwen3.7 Max 75.0%. NO model above 90% (25/26 rows self-reports). Notably absent: frontier closed models | https://benchlm.ai/benchmarks/bfclV4 [fetched] |
| tau2-bench Airline (BenchLM, 2026-11-07, self-reports, only 5 rows) | Trinity-Large-Thinking 88.0% (open), Nemotron 3.5 Super VL 120B A12B 76.5% (open) | https://benchlm.ai/benchmarks/tau2airline [fetched] |
| tau2 retail/telecom, tau-bench frontier scores | NOT FOUND | - |
| AutomationBench-AA | see Part 0; v4.3 values: GPT-6 Astra 68.5, Grok 4.6 66.7, GLM-5.3 62.2 | AA v4.3 [fetched] |
| AutomationBench (BenchLM, self-reports) | MiniMax M3.1 Flash 62.2, DeepSeek V4.1 Flash 60.5, Gemini 4 Carbon 53.9, Opus 5.5 40.0, GPT-6 Astra 41.4, GPT-6.1 Sol 36.1 | https://benchlm.ai/benchmarks/automationbench [fetched] |
| AA Intelligence Index v4.3 (Sep 2026) | Fable 5.1 53, GPT-6 Astra 53, Opus 5 51, GLM-5.3 Flash 42, Qwen3.8 2.4T A95B 40, DeepSeek V4 Pro 0813 36 | AA v4.3 [fetched] |
| AA Intelligence Index v5 (Oct 2026) | Opus 5.5 (max) 58, GPT-6.1 Sol (max) 55, Kimi K3.1 Pro 46 (open weights leader, weights unreleased); top open per AA open page: Kimi K3.1 Pro 46, DeepSeek V4.1 Flash 1017 (Max) 33, GLM-5.3 (Max) 32. Scores not comparable with v4.3 | v5 article [fetched]; https://artificialanalysis.ai/models?group=open [fetched] |

## PART 2 - TOKENS AND COST PER AGENTIC TASK (key deliverable)

| Metric | Value | Model / setup | Source / tag |
|---|---|---|---|
| Codex agent on SWE-bench Pro, 610 successful traces: LLM calls per task | mean 33, median 30, P90 57, P99 90 | "codex agent", model unnamed | https://huggingface.co/datasets/Inferact/codex_swebenchpro_traces/blob/main/README.md [fetched] |
| same: input tokens / task | mean 2.27M, median 1.64M (of which cached mean 2.13M, uncached 132k) | same | same [fetched] |
| same: output tokens / task | mean 17.2k, median 15.7k | same | same [fetched] |
| same: per call | 68.3k input (64.3k cached), 520 output; cache hit 94.2% | same | same [fetched] |
| SWE-bench Verified (500 inst.) agentic coding: tokens per task | 4.17M avg; cost $1.857/task | 8 models (Sonnet 3.7/4/4.5, GPT-5/5.2, Qwen3-Coder-480B, Kimi-K2, Gemini 3 Pro), via secondary page citing Bai et al. 2026 | https://capitalandcompute.net/blog/ai-coding-agent-token-usage/ [fetched]; paper https://arxiv.org/pdf/2604.22750v2 [fetched] |
| Same study: chat task | 3.39k tokens, $0.023; single-turn code reasoning 1.19k tokens, $0.016 | same | capitalandcompute [fetched] |
| Derived multiplier agent vs multi-turn chat | ~1,230x tokens, ~81x cost (page's own division); paper itself says ~1000x vs code reasoning/chat, and 3500x vs single-round reasoning, 1200x vs multi-round chat | | arXiv paper [fetched] |
| Input:output token ratio | 153.85 agentic, 1.33 chat, 0.16 code reasoning; cache reads dominate tokens and cost | | capitalandcompute / arXiv [fetched] |
| Run-to-run variance | up to 30x tokens on same task; accuracy often peaks at intermediate cost | | arXiv [fetched] |
| Anthropic multi-agent research system | agents ~4x tokens of chat; multi-agent ~15x; token usage explains 80% of BrowseComp performance variance | | https://www.anthropic.com/engineering/multi-agent-research-system [fetched] |
| AA Intelligence Index v5: median output tokens per index task | 35k (v4.3) -> 59k (v5); agentic evals = 55% of weight but ~90% of output tokens | | v5 article [fetched] |
| AA GPT-6.1 Sol (max): output tokens to run whole Index | 63.7M (median model 72.8M); input tokens 1.92B; output/input 3.3% | | https://artificialanalysis.ai/models/gpt-6-1-sol [fetched] |
| AA cost per Index task (weighted avg) | GPT-6.1 Sol $0.72 (Sep 29 article) / $1.27 (v5 re-weighted); GPT-6 Astra $3.26; GPT-6 Sol $1.05; GPT-5.6 Terra $1.40; GPT-5.6 Luna $0.18; GLM-5.3-Flash $0.25; Fable 5.1 $7.63; Opus 5.5 max $10.04 | indexes differ by version | AA v4.3, GPT-6.1 Sol article, v5 article [fetched] |
| Reasoning-effort cost overhead | Opus 5.5: $0.98/task at low effort (Index 35) vs $10.04 at max (Index 58) = 10x cost for +23 points | | v5 article [fetched] |
| GPT-6.1 Sol output verbosity | uses 10-30% more output tokens than GPT-6 Sol across effort levels | | https://artificialanalysis.ai/articles/gpt-6-1-sol-replaces-gpt-6-sol-after-just-7-days-with-near-astra-intelligence [fetched] |
| Terminal-Bench 4.0 run totals (via secondary) | Sonnet 5: 21.6B tokens over 330 trials (~65M/trial); Opus 5: 6.5B (trial count not given) | | capitalandcompute [fetched] (derived division is mine; secondary) |
| HAL full-benchmark cost (2025 models, per whole benchmark run, NOT per task) | GAIA Sonnet 4.5 $178; Online Mind2Web Sonnet 4 $1,577; SWE-bench Verified Mini (50 issues) Sonnet 4.5 $506, Opus 4.1 $1,351; TAU-bench Airline Opus 4.1 $180; CORE-Bench Hard Opus 4.5 $87 | HAL says ~21,730 rollouts ~$40k total | https://hal.cs.princeton.edu/ [fetched]; https://huggingface.co/blog/evaleval/eval-costs-bottleneck [fetched] |
| MLE-Bench o1-preview | 127.5M input + 15M output per seed (75 competitions) | | HF blog [fetched] |
| mini-SWE-agent / OpenHands Index per-instance cost | NOT FOUND (leaderboard tables not readable; OpenHands post only qualitative, Opus 4.7 top cost/perf, DeepSeek ~1/10 price of Claude) | | https://hub.openhands.dev/blog/openhands-index-3-months-out [fetched] |
| tau-bench tokens/conversation | NOT FOUND | | |

### Defensible multiplier (my synthesis, not a sourced number)
Tokens per agent task = N x one chat call. Sources support: Low ~4x (Anthropic agent vs chat), Typical ~ tens-to-hundreds of x for a coding agent if "one chat call" ~ 3-4k tokens: Codex SWE-bench Pro 2.27M input = ~600-700x a 3.4k chat task; High ~1,000-1,200x (Bai et al.) for agentic coding, and ~15x chat for multi-agent research (Anthropic). Key points: (1) ~94% of input is cache-read, so dollar multiplier (~81x) is far below token multiplier (~1,230x); (2) output is only ~0.8% of tokens (17k of 2.27M); (3) run-to-run variance up to 30x; (4) reasoning effort can change cost 10x (Opus 5.5).
For hardware sizing: self-hosting must handle ~33 calls x ~68k context (prefill-heavy, needs prefix caching) per task.

## PART 3 - RAG

### Retrieved context per query
| Item | Value | Source / tag |
|---|---|---|
| Anthropic Contextual Retrieval | chunks "a few hundred tokens" (cost example 800 tokens); tested 5/10/20 chunks to model, 20 best (=~16k tokens at 800/chunk, my multiplication); rerank pipeline retrieves 150 then keeps 20; top-20 failure 5.7% -> 1.9% with contextual embeddings+BM25+rerank; one-time cost $1.02/M document tokens | https://www.anthropic.com/news/contextual-retrieval [fetched] |
| BrowseComp-Plus | top-5 passages, each truncated to 512 tokens (~2.5k tokens/search call); search calls/query: gpt-5 21.7 (w/ Qwen3-Embed-8B), o3 24.0, gpt-oss-120B-high 18.4, Sonnet 4 9.0, Gemini 2.5 Pro 6.0 | https://arxiv.org/html/2508.06600v1 [fetched] |
| OpenAI file search defaults (chunk size, overlap) | NOT FOUND on guide page (only max_num_results param) | https://developers.openai.com/api/docs/guides/tools-file-search [fetched] |
| LlamaIndex/LangChain/Pinecone/Cohere defaults, CRAG, FRAMES | NOT FOUND (not searched in budget) | - |

### Agentic RAG / deep-research tokens per query (gpt-oss, BrowseComp-Plus-style, 830 queries; per-query = paper totals / 830, computed by the fetch tool)
| Agent | Search-call tokens/query | Reasoning tokens/query |
|---|---|---|
| gpt-oss-20b low | ~11.5k | ~277 |
| gpt-oss-120b low | ~15.1k | ~325 |
| gpt-oss-120b medium | ~227k | ~2.1k |
| gpt-oss-120b high | ~1.27M | ~8.1k |
| gpt-oss-20b high | ~1.77M | ~11.7k |
| gpt-oss-120b high + rerank d=50 | ~1.05M + ~995k rerank | ~7k + 87k |
Source: https://arxiv.org/html/2601.14224v2 [fetched]. Calls/query: ~2 low, 11-14 medium, 23-30 high.

### Embedding and reranker API prices (USD per 1M tokens unless stated)
| Provider / model | Price | Source / tag |
|---|---|---|
| OpenAI text-embedding-3-small | $0.02 | https://pecollective-com.pages.dev/tools/text-embedding-models-compared/ [fetched, secondary; OpenAI pricing page didn't list it] |
| OpenAI text-embedding-3-large | $0.13 | same |
| Google gemini-embedding-2 | $0.20 (batch $0.10) | https://ai.google.dev/gemini-api/docs/pricing [fetched] |
| Google gemini-embedding-001 | $0.15 (batch $0.075) | same |
| Voyage voyage-4-large / 4 / 4-lite | $0.12 / $0.06 / $0.02 (200M free tokens) | https://docs.voyageai.com/docs/pricing [fetched] |
| Voyage rerank-3 / rerank-3-lite (also 2.5 / 2.5-lite) | $0.05 / $0.02 | same |
| Mistral mistral-embed | $0.10 ($0.11 EU routing) | https://openrouter.ai/mistralai/mistral-embed-2312 [fetched, reseller] |
| Cohere Embed v4 / Embed 5 | NOT FOUND (cohere.com/pricing has none) | - |
| Cohere Rerank 3.5 / 4 Fast / 4 Pro | ~$2.00 / ~$2.00 / ~$2.50 per 1,000 searches (1 search = query + up to 100 docs) | https://apicostcalc.com/cohere-vs-voyage-vs-jina-rerank-cost-calculator.html [fetched; "representative", checked 2026-09-01, not vendor quote] |
| Jina reranker v2 multilingual / v3.5 | ~$0.02 / ~$0.05 | same [fetched, same caveat] |
| Jina embeddings v3/v4 API price | NOT FOUND | - |

### Open embedding models (local)
| Model | Params | MTEB Multilingual mean(task) | Bengali | Source / tag |
|---|---|---|---|---|
| Qwen3-Embedding-8B | 8B | 70.58 | NOT FOUND | https://huggingface.co/Qwen/Qwen3-Embedding-8B [fetched] |
| Qwen3-Embedding-4B | 4B | 69.45 | NOT FOUND | same |
| Qwen3-Embedding-0.6B | 0.6B | 64.33 | NOT FOUND | same |
| multilingual-e5-large-instruct | 0.6B | 63.22 | NOT FOUND | same |
| BGE-M3 | 0.6B | 59.56 | NOT FOUND | same |
| EmbeddingGemma-300m | 0.3B | 61.15 (English v2: 69.67) | NOT FOUND | https://huggingface.co/google/embeddinggemma-300m [fetched] |
| gemini-embedding-exp-03-07 (reference) | n/a | 68.37 | - | Qwen3 card [fetched] |
| jina-embeddings-v3/v4 | NOT FOUND | NOT FOUND | NOT FOUND | - |
Bangla: only NanoMIRACL-bn on HAKARI-Bench: BM25 nDCG@10 0.5033; dense harrier_oss_v1_270m 0.7661; reranking hybrid 0.6537 (candidate-subset setup, not comparable to full MIRACL) [fetched] https://hakari-bench-leaderboard.hf.space/docs/benchmark-tasks/NanoMIRACL/bn . MIRACL-bn nDCG@10 for BGE-M3/e5/Qwen3: NOT FOUND (search returned candidate papers e.g. https://arxiv.org/pdf/2409.15700, https://arxiv.org/pdf/2407.19669 but not opened).

### Prompt caching
| Provider | Read price | Write price | Lifetime | Source / tag |
|---|---|---|---|---|
| Anthropic (general) | 0.1x input (90% off) | 1.25x (5-min), 2x (1-hour) | 5 min default, refreshed on hit; 1h option | https://platform.claude.com/docs/en/build-with-claude/prompt-caching [fetched] |
| Anthropic Opus 5.5, Sonnet 5.5 | 0.05x (95% off) | same | same | same |
| Anthropic Fable/Mythos 5.1, 5.2 | 0.025x | same | same | same |
| Anthropic min cacheable | 512 tokens (Opus/Sonnet 5.5, Fable 5.x), 1,024-4,096 older | | | same |
| OpenAI GPT-6.1 Sol | $0.10 vs $2.00 input = 95% off; GPT-6.1 Terra $0.05 vs $1.00 | write $2.50 (30-min), $5.00 (12-hour) | 30 min / 12 h | https://developers.openai.com/api/docs/pricing [fetched] |
| Google Gemini | discount %, TTL, storage price NOT stated on caching page; implicit caching on by default for 2.5+; min 4,096 tokens (Gemini 4 Argon/3.x), 2,048 (2.5) | | | https://ai.google.dev/gemini-api/docs/caching [fetched] |

API list prices seen: GPT-6.1 Sol $2 in / $10 out per 1M; GPT-6.1 Terra $1 in / $5 out.

## Gaps
SWE-bench Verified/Aider/LiveCodeBench current scores; WebArena/WebVoyager; tau2 retail/telecom; per-task token counts from AA Coding Agent Index and mini-SWE-agent/OpenHands; Cohere Embed and Jina prices; MIRACL-bn for named models; CRAG/FRAMES/LlamaIndex/LangChain defaults; Google cache discount; OpenAI embedding prices from primary page.

"""All inputs: machine tiers, API prices, task options. Sources are in the research files and
are cited in the report by reference number. Nothing here is fitted or tuned."""
from engine import api_tokens

# ----------------------------------------------------------------------------
# 1. Machine tiers (USD). Filled from B1/B3 research files. See build.py for the table.
# ----------------------------------------------------------------------------
# Rest-of-system parts (averages of the listings found, Nov 2026)
PARTS = {}  # filled by set_parts() once the component prices are final


def make_tiers(p):
    """p: dict of average part prices (USD). Returns tier dict with a parts breakdown."""
    def desk(cpu, mb, ram, ssd, psu, cool="cooler"):
        return [("CPU", p[cpu]), ("Motherboard", p[mb]), ("Memory", p[ram]), ("SSD", p[ssd]),
                ("Power supply", p[psu]), ("Case", p["case"]), ("Cooler", p[cool])]
    T = {
        "T1": dict(name="Mini PC, no graphics card (Ryzen 7, 32 GB)", mem="32 GB RAM",
                   holds="Models under about 0.5B: text encoders, small detectors and classifiers",
                   gpu=("none", 0), rest=[("Whole machine", p["minipc"])], idle_w=10, load_w=65, power_src="assumed"),
        "T2": dict(name="Desktop with RTX 5060 Ti 16 GB", mem="16 GB VRAM",
                   holds="Models up to about 12B at 4-bit; every specialist speech, vision and OCR model in this file",
                   gpu=("RTX 5060 Ti 16 GB", p["gpu_5060ti"]), rest=desk("cpu_9600x", "mb_b650", "ram32", "ssd1", "psu750"),
                   idle_w=105, load_w=291, power_src="measured"),
        "T3": dict(name="Desktop with RTX PRO 4500 32 GB", mem="32 GB VRAM",
                   holds="27-35B models at 4-bit (Gemma 4 31B, Qwen3.8 27B)",
                   gpu=("RTX PRO 4500 Blackwell 32 GB", p["gpu_pro4500"]), rest=desk("cpu_9700x", "mb_b650", "ram32", "ssd1", "psu750"),
                   idle_w=105, load_w=305, power_src="idle + card rating"),
        "T4": dict(name="Mini PC, Ryzen AI Max+ 395, 128 GB shared memory", mem="128 GB shared",
                   holds="Big models that only need to fit, not run fast: 27-35B, and up to about 120B mixture-of-experts",
                   gpu=("built in", 0), rest=[("Whole machine", p["strix128"])], idle_w=12, load_w=120, power_src="reported"),
        "T5": dict(name="Workstation with RTX PRO 6000 96 GB", mem="96 GB VRAM",
                   holds="27-35B at full precision for many users at once; 70B at 4-bit; 120B mixture-of-experts",
                   gpu=("RTX PRO 6000 Blackwell 96 GB", p["gpu_pro6000"]), rest=desk("cpu_9950x", "mb_x870e", "ram64", "ssd2", "psu1000"),
                   idle_w=152, load_w=918, power_src="measured"),
        "T6": dict(name="Workstation with 2x RTX PRO 6000 (192 GB)", mem="192 GB VRAM",
                   holds="235B mixture-of-experts at 4-bit; 27-35B at very high throughput",
                   gpu=("2x RTX PRO 6000 Blackwell", 2 * p["gpu_pro6000"]), rest=desk("cpu_tr9960x", "mb_trx50", "ram128", "ssd2", "psu1600", "aio"),
                   idle_w=170, load_w=1520, power_src="one-card measurement + second card rating"),
        "T3F": dict(name="Desktop with RTX 5090 32 GB (faster 32 GB option)", mem="32 GB VRAM",
                    holds="Same models as T3, about 1.8x faster",
                    gpu=("RTX 5090 32 GB", p["gpu_5090"]), rest=desk("cpu_9700x", "mb_b650", "ram32", "ssd1", "psu1000"),
                    idle_w=105, load_w=680, power_src="idle + card rating"),
    }
    for t in T.values():
        t["base"] = sum(v for _, v in t["rest"])
        t["price"] = t["gpu"][1] + t["base"]
    return T


# ----------------------------------------------------------------------------
# 2. API prices, USD per 1M tokens (input, output, cached input). Nov 2026.
# ----------------------------------------------------------------------------
P = {
    "haiku55":   dict(name="Claude Haiku 5.5", i=0.10, o=0.50, c=0.01, via="Anthropic"),
    "luna":      dict(name="GPT-6 Luna", i=0.10, o=0.50, c=0.01, via="OpenAI"),
    "terra":     dict(name="GPT-6.1 Terra", i=1.00, o=5.00, c=0.05, via="OpenAI"),
    "sol":       dict(name="GPT-6.1 Sol", i=2.00, o=10.00, c=0.10, via="OpenAI"),
    "sonnet55":  dict(name="Claude Sonnet 5.5", i=2.00, o=10.00, c=0.10, via="Anthropic"),
    "opus55":    dict(name="Claude Opus 5.5", i=4.00, o=20.00, c=0.20, via="Anthropic"),
    "opus5":     dict(name="Claude Opus 5", i=5.00, o=25.00, c=0.50, via="Anthropic (previous generation, still on sale)"),
    "fable52":   dict(name="Claude Fable 5.2", i=8.00, o=40.00, c=0.20, via="Anthropic"),
    "g38flash":  dict(name="Gemini 3.8 Flash", i=0.75, o=3.75, c=0.075, via="Google Vertex"),
    "argon":     dict(name="Gemini 4 Argon", i=2.00, o=10.00, c=0.10, via="Google Vertex"),
    "g35flash":  dict(name="Gemini 3.5 Flash", i=1.50, o=9.00, c=0.15, via="Google Vertex"),
    "g35lite":   dict(name="Gemini 3.5 Flash-Lite", i=0.30, o=2.50, c=0.03, via="Google Vertex"),
    "g31lite":   dict(name="Gemini 3.1 Flash-Lite", i=0.25, o=1.50, c=0.025, via="Google"),
    "g31pro":    dict(name="Gemini 3.1 Pro (preview)", i=2.00, o=12.00, c=0.20, via="Google"),
    "g25flash":  dict(name="Gemini 2.5 Flash", i=0.30, o=2.50, c=0.03, via="Google (previous generation, still on sale)"),
    "g25lite":   dict(name="Gemini 2.5 Flash-Lite", i=0.10, o=0.40, c=0.01, via="Google (previous generation, still on sale)"),
    "qwenmax":   dict(name="Qwen3.8-Max (0902)", i=2.00, o=6.00, c=0.25, via="OpenRouter / Alibaba"),
    "qwen27":    dict(name="Qwen3.8-27B (hosted)", i=0.035, o=1.50, c=0.035, via="OpenRouter, cheapest provider", alt="0.15 / 1.875"),
    "kimi":      dict(name="Kimi K3.1 Pro", i=2.00, o=10.00, c=0.20, via="Moonshot (through OpenRouter)"),
    "glm53":     dict(name="GLM-5.3", i=1.40, o=4.40, c=0.26, via="Z.ai"),
    "glmflash":  dict(name="GLM-5.3-Flash", i=0.15, o=0.50, c=0.03, via="Z.ai", alt="cheapest OpenRouter provider 0.0335 / 0.083"),
    "gemma31":   dict(name="Gemma 4 31B (hosted)", i=0.10, o=0.34, c=0.10, via="OpenRouter, cheapest provider", alt="0.20 / 0.40"),
    "gemma26":   dict(name="Gemma 4 26B-A4B (hosted)", i=0.04, o=0.15, c=0.04, via="OpenRouter, cheapest provider", alt="0.0765 / 0.255"),
    "gemma3_27": dict(name="Gemma 3 27B (hosted)", i=0.08, o=0.45, c=0.04, via="OpenRouter"),
    "gemma3_12": dict(name="Gemma 3 12B (hosted)", i=0.05, o=0.15, c=0.05, via="OpenRouter"),
    "llama70":   dict(name="Llama 3.3 70B (hosted)", i=0.10, o=0.32, c=0.10, via="OpenRouter, cheapest provider", alt="0.59 / 0.79"),
}

PHI = 2.0  # Bangla token multiplier for API tokenizers (clean Bangla, o200k: 1.8-2.1)

# Token profiles (input, output) per task type
PROF = {
    "classify":   (600, 20),      # instruction + label list + one short text
    "fewshot":    (1800, 20),     # the same plus about 15 solved examples
    "mcq":        (400, 60),      # one multiple-choice question
    "chat":       (1200, 400),    # one chat turn
    "rag":        (5200, 400),    # chat + 5 retrieved chunks of 800 tokens
    "rag_heavy":  (17200, 400),   # chat + 20 retrieved chunks of 800 tokens
    "img_label":  (1500, 30),     # one image (about 1,300 tokens) + prompt, one label out
    "img_boxes":  (1500, 300),    # one image, boxes as JSON out
    "img_fields": (1500, 500),    # one receipt/form image, fields as JSON out
    "page":       (2500, 1000),   # one dense page image, page text out
    "agent4x":    (4800, 1600),   # light tool-using agent, 4x chat
    "agent15x":   (18000, 6000),  # multi-agent research, 15x chat
}
# Measured coding-agent profile (Codex on SWE-bench Pro, 610 traces): per task
AGENT_CODE = dict(uncached_in=132_000, cached_in=2_130_000, out=17_200, calls=33)


def api(model, prof, bn_in=False, bn_out=False):
    p = P[model]
    ti, to = PROF[prof]
    return api_tokens(p["i"], p["o"], ti, to, PHI if bn_in else 1.0, PHI if bn_out else 1.0)


def api_agent_code(model):
    p = P[model]
    a = AGENT_CODE
    return api_tokens(p["i"], p["o"], a["uncached_in"], a["out"], cached_in=a["cached_in"], p_cached=p["c"])


# ----------------------------------------------------------------------------
# 3. Local speed assumptions: seconds of box time per task
# ----------------------------------------------------------------------------
# LLM serving rates (tokens per second: input prefill, output) by (model class, tier).
# "m" = measured in a cited source for that hardware; "a" = assumed/scaled, flagged in the report.
RATE = {
    ("llm8", "T2"):    (3000, 500, "m/a"),   # 8B 4-bit: 2,965 in single; 115-1,798 out batched (5060 Ti); 500 used
    ("llm12", "T2"):   (1700, 250, "a"),     # 12-14B 4-bit: 1,743 in, 41 out single-stream measured; 250 batched assumed
    ("dense30", "T4"): (240, 11, "m"),       # 32B 4-bit on Ryzen AI Max+ 395, single stream
    ("dense30", "T3"): (3000, 210, "a"),     # 0.55 x the PRO 6000 rate (same chip class as RTX 5080)
    ("dense30", "T3F"): (6000, 380, "a"),    # RTX 5090 is within 10% of one PRO 6000 single-stream
    ("dense30", "T5"): (6000, 380, "m"),     # Gemma 4 31B FP8, vLLM, 12-24 users
    ("dense30", "T6"): (30000, 1600, "m"),   # Qwen 3.6 27B BF16, 64 users
    ("moe30", "T4"):   (1140, 86, "m"),      # Qwen3 30B-A3B 4-bit, single stream
    ("moe30", "T3"):   (5000, 1000, "a"),    # RTX 5090 measured 4,570 batched; scaled down and rounded
    ("moe30", "T5"):   (10000, 8425, "m"),   # Qwen3-Coder-30B-A3B AWQ, 400 users
    ("dense70", "T4"): (82, 5.1, "m"),
    ("dense70", "T5"): (6000, 1031, "m"),    # Llama 3.3 70B AWQ-INT4
}


def llm_sec(cls, tier, t_in, t_out, phi=1.0):
    ri, ro, _ = RATE[(cls, tier)]
    return phi * (t_in / ri + t_out / ro)


def llm_cands(cls, tiers, prof, phi=1.0):
    ti, to = PROF[prof]
    return [(t, llm_sec(cls, t, ti, to, phi)) for t in tiers]


def agent_code_cands(cls, tiers, slow=2.0):
    """Coding agent: prefill the uncached input, generate the output. Long contexts (about 68k per call)
    slow generation and cut how many sessions fit in memory, so the serving rates are divided by `slow`
    (measured: 69 -> 39 tokens/s from a 4k to a 32k context on an RTX 5060 Ti)."""
    a = AGENT_CODE
    out = []
    for t in tiers:
        ri, ro, _ = RATE[(cls, t)]
        out.append((t, slow * (a["uncached_in"] / ri + a["out"] / ro)))
    return out

import csv, json, math, sys
sys.path.insert(0, "/home/claude/model")
from engine import *
import data
from data import P, PROF, PHI, api, api_agent_code, llm_cands, agent_code_cands, AGENT_CODE, RATE, llm_sec
import tasks as TK
from refs import REFS, NUM, cite

PARTS = dict(minipc=929, strix128=3654, gpu_5060ti=896, gpu_pro4500=4650, gpu_pro6000=17690, gpu_5090=8390,
             cpu_9600x=279, cpu_9700x=359, cpu_9950x=649, cpu_tr9960x=1601, mb_b650=160, mb_x870e=450, mb_trx50=823,
             ram32=494, ram64=1120, ram128=1451, ssd1=220, ssd2=450, psu750=94, psu1000=168, psu1600=378,
             case=100, cooler=40, aio=151)
TIERS = data.make_tiers(PARTS)
MAIN = ["T1", "T2", "T3", "T4", "T5", "T6"]

# seconds of box time per minute of audio
STT = dict(parakeet_gpu=60 / 239, parakeet_cpu=60 / 10, turbo_gpu=60 / 41.1, large_gpu=60 / 10, canary_gpu=60 / 30)

TK.build_static()
STATIC = TK.T[:]
TK.T.clear()

# ---- speech tasks
stt_en = dict(id="stt_en", title="Speech to text, English", unit="minute of audio",
              metric="words right, % (100 minus AA-WER)", bar=True, options=TK.stt_en_options(STT),
              note="AA-WER is Artificial Analysis's own English test. The local rows use the score measured on a hosted copy of the same open model.")
stt_en["options"].insert(0, TK.A("DeepInfra Whisper large-v3-turbo (score from Groq's copy of the same model)", 95.4, "B", 0.0002, ["stt_prices", "aa_stt"]))

A_, L_ = TK.A, TK.L
stt_bn = dict(id="stt_bn", title="Speech to text, Bangla", unit="minute of audio",
              metric="words right, % (100 minus WER)", bar=True, options=[
    A_("Sarvam Saarika v2.5 (BanSpeech; characters right 93.1)", 81.8, "A", 0.31 / 60, ["riverborn"]),
    A_("Soniox async v5 (BanSpeech; characters right 91.9)", 78.5, "A", 0.12 / 60, ["riverborn", "stt_prices"]),
    A_("Deepgram Nova-3 (BanSpeech)", 76.1, "A", 4.30 / 1000, ["riverborn", "aa_stt"]),
    A_("Gemini 3 Flash (mean of 6 Bengali sets)", 75.3, "A", 4.17 / 1000, ["sravaani", "aa_stt"]),
    A_("ElevenLabs Scribe (BanSpeech)", 74.0, "A", 0.22 / 60, ["riverborn", "stt_prices"]),
    A_("Gemini 2.5 Flash (BanSpeech)", 73.0, "A", 2.51 / 1000, ["riverborn", "aa_stt"]),
    A_("Google Chirp 2 (BanSpeech)", 58.6, "A", 0.96 / 60, ["riverborn"]),
    A_("Groq Whisper large-v3, not fine-tuned (BanSpeech)", 28.3, "A", 0.111 / 60, ["riverborn", "stt_prices"]),
    L_("wav2vec2 XLS-R 300M Bengali + language model (OpenSLR-53, own split)", 84.7, "B", [("T1", 12.0), ("T2", 0.6)], ["arijitx"], "self-reported, test data from the same source as training; speed assumed"),
    L_("Whisper-medium fine-tuned for Bangla, 769M (long-form competition audio)", 83.8, "A", [("T2", 3.0)], ["dlsprint"], "speed assumed"),
    L_("IndicConformer 600M (mean of 6 Bengali sets)", 77.3, "A", [("T1", 12.0), ("T2", 0.6)], ["sravaani"], "speed assumed"),
    L_("Whisper large-v3, not fine-tuned (BanSpeech, via Groq's copy)", 28.3, "A", [("T2", 6.0)], ["riverborn"]),
], note="No option reaches 90% of words right on an independent Bangla test. The rows use different test sets (named in each row), so compare within a test set first.")

ORDER = ["stt_en", "stt_bn", "cls_general", "cls_narrow", "det_general", "det_narrow", "seg_general", "seg_narrow",
         "intent", "bn_sent2", "bn_sent3", "bn_know", "rag", "receipt_clean", "receipt_hard", "forms", "parse", "bn_htr",
         "defect", "code_agent", "term_agent", "cua"]
ALL = {t["id"]: t for t in STATIC + [stt_en, stt_bn]}
TASKS = [ALL[i] for i in ORDER]

# ---------------------------------------------------------------- compute
rows_csv = []
RES = {}
for t in TASKS:
    res = []
    for idx, o in enumerate(t["options"]):
        kind, spec = o["cost"]
        per = []
        for v in VOLS:
            if kind == "api":
                per.append(dict(usd=spec, tier=None, boxes=None) if spec is not None else None)
            else:
                u, tier, boxes, monthly = best_local(TIERS, spec, v)
                per.append(dict(usd=u, tier=tier, boxes=boxes))
        res.append(dict(o=o, per=per, idx=idx))
    # frontier per volume
    for vi, v in enumerate(VOLS):
        pts = [(r["idx"], r["per"][vi]["usd"], r["o"]["q"]) for r in res if r["o"]["q"] is not None and r["per"][vi] is not None]
        fr = pareto(pts)
        for r in res:
            r.setdefault("front", []).append(r["idx"] in fr)
    RES[t["id"]] = res
    for r in res:
        for vi, v in enumerate(VOLS):
            p = r["per"][vi]
            rows_csv.append(dict(task=t["title"], option=r["o"]["name"], route=r["o"]["route"], quality=r["o"]["q"],
                                 metric=t["metric"], evidence=r["o"]["ev"], volume_per_month=v,
                                 usd_per_unit=(None if p is None else round(p["usd"], 8)),
                                 usd_per_month=(None if p is None else round(p["usd"] * v, 2)),
                                 machine_tier=(None if p is None else p["tier"]), boxes=(None if p is None else p["boxes"]),
                                 on_frontier=r["front"][vi], bar_applies_to_metric=t["bar"], at_or_above_90=(t["bar"] and r["o"]["q"] is not None and r["o"]["q"] >= 90),
                                 unit=t["unit"]))

with open("/home/claude/out/options_costs.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows_csv[0].keys()))
    w.writeheader()
    w.writerows(rows_csv)


PLURAL = {"minute of audio": "minutes of audio", "page line set": "pages", "text": "texts"}
def plural(u):
    return PLURAL.get(u, u + "s")


def front_str(fl):
    if all(fl):
        return "all volumes"
    if not any(fl):
        return "no"
    return ", ".join(VOL_LABELS[i] for i, x in enumerate(fl) if x)


def cell(p):
    if p is None:
        return "not published"
    s = fmt_usd(p["usd"] * 1000)
    if p["tier"]:
        s += f" ({p['tier']}" + (f" x{p['boxes']}" if p["boxes"] > 1 else "") + ")"
    return s


def cheapest90(tid, vi):
    best = None
    for r in RES[tid]:
        q = r["o"]["q"]
        p = r["per"][vi]
        if q is None or q < 90 or p is None:
            continue
        if best is None or p["usd"] < best[0]:
            best = (p["usd"], r)
    return best


def best_quality(tid):
    rs = [r for r in RES[tid] if r["o"]["q"] is not None]
    return max(rs, key=lambda r: r["o"]["q"])


def short(name):
    return name.split(" (proxy")[0].split(" (score")[0]


FR = {}
for t in TASKS:
    tid = t["id"]
    lines = []
    lines.append(f"| Option | Route | Quality | Evidence | 1k | 10k | 100k | 1M | 10M | On the frontier at | Sources |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for r in RES[tid]:
        o = r["o"]
        q = "no score" if o["q"] is None else f"{o['q']:.1f}"
        mark = "**" if (o["q"] is not None and o["q"] >= 90 and t["bar"]) else ""
        nm = o["name"] + (f" ({o['note']})" if o.get("note") else "")
        lines.append(f"| {nm} | {o['route']} | {mark}{q}{mark} | {o['ev']} | " + " | ".join(cell(p) for p in r["per"])
                     + f" | {front_str(r['front']) if o['q'] is not None and r['per'][0] is not None else 'n/a'} | {cite(o['refs'])} |")
    FR[f"table:{tid}"] = "\n".join(lines)

    # cheapest >= 90
    if t["bar"]:
        groups = []
        ok = True
        for vi, lab in enumerate(VOL_LABELS):
            b90 = cheapest90(tid, vi)
            if b90 is None:
                ok = False
                break
            p = b90[1]["per"][vi]
            nm = short(b90[1]["o"]["name"])
            item = f"{lab} ${fmt_usd(b90[0]*1000)}" + (f" on {p['tier']}" if p["tier"] else "")
            if groups and groups[-1][0] == nm:
                groups[-1][1].append(item)
            else:
                groups.append((nm, [item]))
        if not ok:
            bq = best_quality(tid)
            FR[f"pick:{tid}"] = f"**Lowest cost at or above 90:** none. The best published score is {bq['o']['q']:.1f} ({short(bq['o']['name'])})."
        else:
            FR[f"pick:{tid}"] = "**Lowest cost at or above 90, by monthly volume (USD per 1,000):** " + "; then ".join(
                f"{nm} ({', '.join(items)})" for nm, items in groups) + "."
    else:
        bq = best_quality(tid)
        FR[f"pick:{tid}"] = f"**The 90 bar does not apply to this metric.** The best published score is {bq['o']['q']:.1f} ({short(bq['o']['name'])})."

    # frontier listing at 10k, 100k, 1M
    fl = []
    for vi in (1, 2, 3):
        fr = [r for r in RES[tid] if r["front"][vi] and r["o"]["q"] is not None and r["per"][vi] is not None]
        fr.sort(key=lambda r: r["per"][vi]["usd"])
        fl.append(f"- At {VOL_LABELS[vi]} a month: " + " → ".join(
            f"{short(r['o']['name'])} (${fmt_usd(r['per'][vi]['usd']*1000)}, {r['o']['q']:.1f})" for r in fr))
    FR[f"front:{tid}"] = "\n".join(fl)

    # break-even: cheapest local >=90 vs cheapest API >=90 (or best local vs best API if bar missing)
    def cheapest(route, need90):
        c = [r for r in RES[tid] if r["o"]["route"] == route and r["o"]["q"] is not None and r["per"][0] is not None
             and (not need90 or r["o"]["q"] >= 90)]
        return c
    be = ""
    if t["bar"]:
        loc = cheapest("Local", True); apis = cheapest("API", True)
        if loc and apis:
            a = min(apis, key=lambda r: r["per"][0]["usd"])
            # local option with the lowest cost at high volume
            l = min(loc, key=lambda r: r["per"][2]["usd"])
            v = breakeven(TIERS, l["o"]["cost"][1], a["per"][0]["usd"])
            be = (f"**Break-even:** the box ({short(l['o']['name'])}) becomes cheaper than the cheapest API at or above 90 "
                  f"({short(a['o']['name'])}) above about {fmt_vol(v)} {plural(t['unit'])} a month.") if v else \
                 (f"**Break-even:** the box never becomes cheaper than {short(a['o']['name'])} at these volumes.")
    FR[f"be:{tid}"] = be

FR["pick:seg_narrow"] = ("**Lowest cost at or above 90:** each passing row is a different kind of object, so there is no single winner. "
                         "Each of them runs on one T2 box: $72.9 per 1,000 images at 1k a month, $7.29 at 10k, $0.73 at 100k and about $0.07 at 1M. No API has a published score at 90.")
# ---------------------------------------------------------------- master summary
MASTER_NOTE = {
 "det_general": "This metric is not an accuracy and nothing is near 90 on it: best 66.0 (Co-DETR), 57.5 for the best small detector (YOLO26-x, about $2.67 per 1,000 images at 10k a month on T1)",
 "det_narrow": "Average of 100 domains: best mAP50 is 89.0, just under the bar (RF-DETR-2XL on T2). On single easy domains a small detector on T1 passes 90 on mAP50 (Section 5.4)",
 "seg_general": "This metric is not an accuracy and nothing is near 90 on it: best 54.5 (Mask DINO); 47.0 for YOLO26x-seg on T1",
 "defect": "AUROC is not an accuracy. Small local detectors score 98.8-99.6 on T2 ($7.29 per 1,000 images at 10k a month, $0.73 at 100k). The only published accuracy is 93.3 (AnomalyGPT, local)",
}
ms = ["| Task | Metric | 10k a month | 100k a month | 1M a month | 10M a month | Own box beats the cheapest passing API above |", "|---|---|---|---|---|---|---|"]
for t in TASKS:
    tid = t["id"]
    if not t["bar"]:
        bq = best_quality(tid)
        ms.append(f"| {t['title']} | {t['metric']} | {MASTER_NOTE[tid]} | | | | |")
        continue
    cells = []
    none = False
    for vi in (1, 2, 3, 4):
        b = cheapest90(tid, vi)
        if b is None:
            none = True
            break
        p = b[1]["per"][vi]
        cells.append(f"{short(b[1]['o']['name'])}: ${fmt_usd(b[0]*1000)}" + (f" ({p['tier']})" if p['tier'] else " (API)"))
    if none:
        bq = best_quality(tid)
        ms.append(f"| {t['title']} | {t['metric']} | none reaches 90; best {bq['o']['q']:.1f} ({short(bq['o']['name'])}) | | | | |")
    else:
        loc = [r for r in RES[tid] if r["o"]["route"] == "Local" and r["o"]["q"] is not None and r["o"]["q"] >= 90]
        apis = [r for r in RES[tid] if r["o"]["route"] == "API" and r["o"]["q"] is not None and r["o"]["q"] >= 90 and r["per"][0] is not None]
        if loc and apis:
            a = min(apis, key=lambda r: r["per"][0]["usd"])
            l = min(loc, key=lambda r: r["per"][2]["usd"])
            v = breakeven(TIERS, l["o"]["cost"][1], a["per"][0]["usd"])
            bes = fmt_vol(v) if v else "never"
        elif loc:
            bes = "no API passes"
        else:
            bes = "no local model passes"
        ms.append(f"| {t['title']} | {t['metric']} | " + " | ".join(cells) + f" | {bes} |")
FR["master"] = "\n".join(ms)

# ---------------------------------------------------------------- tier table
tl = ["| Tier | Machine | Memory for models | What it holds | Graphics card (USD) | Rest of machine (USD) | Total (USD) | Total (Tk) | Hardware per month, 36 months (USD) | Power idle / busy (W) | Monthly total, idle to 70% busy (USD) |", "|---|---|---|---|---|---|---|---|---|---|---|"]
for k in MAIN:
    t = TIERS[k]
    m_idle = t["price"] / AMORT_MONTHS + t["idle_w"] * HOURS / 1000 * KWH
    m_busy = t["price"] / AMORT_MONTHS + (0.7 * t["load_w"] + 0.3 * t["idle_w"]) * HOURS / 1000 * KWH
    tl.append(f"| {k} | {t['name']} | {t['mem']} | {t['holds']} | {t['gpu'][1]:,.0f} | {t['base']:,.0f} | **{t['price']:,.0f}** | {t['price']*FX:,.0f} | {t['price']/AMORT_MONTHS:,.0f} | {t['idle_w']} / {t['load_w']} | {m_idle:,.0f} to {m_busy:,.0f} |")
FR["tiers"] = "\n".join(tl)
pl = ["| Tier | Parts and average prices (USD) |", "|---|---|"]
for k in MAIN + ["T3F"]:
    t = TIERS[k]
    items = ([f"{t['gpu'][0]} {t['gpu'][1]:,.0f}"] if t["gpu"][1] else []) + [f"{n} {v:,.0f}" for n, v in t["rest"]]
    lab = "RTX 5090 desktop (alternative, not a tier)" if k == "T3F" else k
    pl.append(f"| {lab} | " + "; ".join(items) + f" = **{t['price']:,.0f}** |")
FR["tierparts"] = "\n".join(pl)
t3f = TIERS["T3F"]
FR["t3f_price"] = f"{t3f['price']:,.0f}"

# ---------------------------------------------------------------- API price table
al = ["| Model | Bought from | Input | Output | Cached input | One chat turn (1,200 in, 400 out), USD per 1,000 |", "|---|---|---|---|---|---|"]
for k in ["luna", "haiku55", "g25lite", "g31lite", "g35lite", "g25flash", "g38flash", "terra", "g35flash", "sol", "sonnet55", "argon", "g31pro", "qwenmax", "kimi", "glm53", "glmflash", "opus55", "opus5", "fable52",
          "gemma3_12", "gemma26", "gemma31", "qwen27", "llama70"]:
    p = P[k]
    alt = f" (higher-priced listing: {p['alt']})" if p.get("alt") and "cheapest" in p["via"] else (f" ({p['alt']})" if p.get("alt") else "")
    al.append(f"| {p['name']} | {p['via']}{alt} | {p['i']:g} | {p['o']:g} | {p['c']:g} | {fmt_usd(api(k,'chat')*1000)} |")
FR["apiprices"] = "\n".join(al)

# ---------------------------------------------------------------- Bangla multiplier table
bl = ["| Bangla token multiplier | GPT-6 Luna / Claude Haiku 5.5 | Gemini 3.8 Flash | Claude Sonnet 5.5 | Claude Opus 5.5 | Gemma 4 31B on your own box, 100k chats a month |", "|---|---|---|---|---|---|"]
for phi, lab in [(1.0, "1.0 (English)"), (1.56, "1.56 (mixed Bangla-English)"), (2.0, "**2.0 (clean Bangla, used in this file)**"), (3.0, "3.0"), (4.5, "4.5 (Qwen2.5 and old Mistral tokenizers)")]:
    cells = []
    for k in ["luna", "g38flash", "sonnet55", "opus55"]:
        p = P[k]
        cells.append(fmt_usd(api_tokens(p["i"], p["o"], 1200, 400, phi, phi) * 1000))
    u, tier, boxes, _ = best_local(TIERS, llm_cands("dense30", ["T4", "T3", "T5"], "chat", phi), 100_000)
    cells.append(f"{fmt_usd(u*1000)} ({tier}" + (f" x{boxes}" if boxes > 1 else "") + ")")
    bl.append(f"| {lab} | " + " | ".join(cells) + " |")
FR["bangla"] = "\n".join(bl)

# ---------------------------------------------------------------- RAG and agent multiplier table
def api_prof_custom(k, ti, to, cached=0):
    p = P[k]
    return api_tokens(p["i"], p["o"], ti, to, cached_in=cached, p_cached=p["c"])

ml = ["| Kind of task | Tokens in / out per task | Times one chat turn (tokens) | GPT-6 Luna / Haiku 5.5 | Gemini 3.8 Flash | Claude Sonnet 5.5 | Claude Opus 5.5 | Qwen3.8-27B hosted |", "|---|---|---|---|---|---|---|---|"]
kinds = [("One chat turn", 1200, 400, 0), ("RAG, 5 retrieved chunks", 5200, 400, 0), ("RAG, 20 retrieved chunks", 17200, 400, 0),
         ("Light agent (4x chat)", 4800, 1600, 0), ("Multi-agent research (15x chat)", 18000, 6000, 0),
         ("Coding agent, measured, with caching", AGENT_CODE["uncached_in"], AGENT_CODE["out"], AGENT_CODE["cached_in"]),
         ("Coding agent, measured, if nothing were cached", AGENT_CODE["uncached_in"] + AGENT_CODE["cached_in"], AGENT_CODE["out"], 0)]
for name, ti, to, ca in kinds:
    mult = (ti + to + ca) / 1600
    mult_s = f"{mult:,.1f}x" if mult < 10 else f"{mult:,.0f}x"
    cells = [fmt_usd(api_prof_custom(k, ti, to, ca) * 1000) for k in ["luna", "g38flash", "sonnet55", "opus55", "qwen27"]]
    tin = f"{ti:,} (+{ca:,} cached)" if ca else f"{ti:,}"
    ml.append(f"| {name} | {tin} / {to:,} | {mult_s} | " + " | ".join(cells) + " |")
FR["mult"] = "\n".join(ml)

# local cost per 1,000 tasks for the same kinds (Gemma 4 31B / Qwen3.8 27B class on own box)
ll = ["| Kind of task | Box-seconds per task (T4 / T3 / T5) | 1k | 10k | 100k | 1M | 10M |", "|---|---|---|---|---|---|---|"]
for name, ti, to, ca in kinds[:6]:
    if ca:
        c = agent_code_cands("dense30", ["T4", "T3", "T5"], slow=2.0)
    else:
        c = [(tt, llm_sec("dense30", tt, ti, to)) for tt in ["T4", "T3", "T5"]]
    secs = " / ".join(f"{s:,.1f}" for _, s in c)
    cells = []
    for v in VOLS:
        u, tier, boxes, _ = best_local(TIERS, c, v)
        cells.append(f"{fmt_usd(u*1000)} ({tier}" + (f" x{boxes}" if boxes > 1 else "") + ")")
    ll.append(f"| {name} | {secs} | " + " | ".join(cells) + " |")
c8 = llm_cands("llm8", ["T2"], "chat")
cells = []
for v in VOLS:
    u, tier, boxes, _ = best_local(TIERS, c8, v)
    cells.append(f"{fmt_usd(u*1000)} ({tier}" + (f" x{boxes}" if boxes > 1 else "") + ")")
ll.append(f"| One chat turn on an 8B model instead (T2 only) | {c8[0][1]:,.1f} on T2 | " + " | ".join(cells) + " |")
FR["mult_local"] = "\n".join(ll)

# small-LLM (8B) local chat for reference
u8 = []
for v in VOLS:
    u, tier, boxes, _ = best_local(TIERS, llm_cands("llm8", ["T2"], "chat"), v)
    u8.append(f"{fmt_usd(u*1000)} ({tier}" + (f" x{boxes}" if boxes > 1 else "") + ")")
FR["chat8"] = " | ".join(u8)


# break-even API price per 1,000 tasks for an idle-ish box (light tasks): monthly idle cost / volume
bp = ["| Tier | Monthly cost of one box, lightly used (USD) | 1k | 10k | 100k | 1M | 10M |", "|---|---|---|---|---|---|---|"]
for k in MAIN:
    t = TIERS[k]
    m = t["price"] / AMORT_MONTHS + t["idle_w"] * HOURS / 1000 * KWH
    bp.append(f"| {k} | {m:,.1f} | " + " | ".join(fmt_usd(m / v * 1000) for v in VOLS) + " |")
FR["beprice"] = "\n".join(bp)

# token profile table
pf = ["| Kind of task | Tokens in | Tokens out | Used for |", "|---|---|---|---|"]
USED = {"classify": "intent, sentiment (no examples)", "fewshot": "sentiment and intent with about 15 solved examples in the prompt",
        "mcq": "Bangla knowledge questions", "chat": "one chat turn; the yardstick for the multipliers", "rag": "grounded answers: chat plus 5 retrieved chunks of 800 tokens",
        "rag_heavy": "chat plus 20 retrieved chunks", "img_label": "one image in (about 1,300 tokens), one label out", "img_boxes": "one image in, boxes or polygons out",
        "img_fields": "one receipt or form image in, fields out", "page": "one dense page image in, the page text out", "agent4x": "light tool-using agent", "agent15x": "multi-agent research"}
for k, (ti, to) in PROF.items():
    pf.append(f"| {k} | {ti:,} | {to:,} | {USED[k]} |")
pf.append(f"| coding agent (measured) | {AGENT_CODE['uncached_in']:,} new + {AGENT_CODE['cached_in']:,} cached | {AGENT_CODE['out']:,} | coding, terminal and computer-use agents: {AGENT_CODE['calls']} model calls per task |")
FR["profiles"] = "\n".join(pf)

# sensitivity: hosted open-weight models at the higher list price instead of the cheapest provider
def be_for(tid, local_name, api_usd):
    l = [r for r in RES[tid] if r["o"]["name"].startswith(local_name)][0]
    return breakeven(TIERS, l["o"]["cost"][1], api_usd)
ALT = {"gemma31": (0.20, 0.40, 0.20), "qwen27": (0.15, 1.875, 0.0375), "gemma26": (0.0765, 0.255, 0.0425)}
def api_alt(k, prof, bn_in=False):
    i, o, c = ALT[k]; ti, to = PROF[prof]
    return api_tokens(i, o, ti, to, PHI if bn_in else 1.0, 1.0)
sl = ["| Task | Hosted model | Cheapest provider: USD per 1,000 and break-even | Higher listing: USD per 1,000 and break-even |", "|---|---|---|---|"]
a1, a2 = api("gemma31", "mcq", bn_in=True), api_alt("gemma31", "mcq", True)
sl.append(f"| Bangla knowledge questions | Gemma 4 31B | {fmt_usd(a1*1000)}; own box (T3) wins above {fmt_vol(be_for('bn_know','Gemma 4 31B on your own box',a1))} a month | {fmt_usd(a2*1000)}; above {fmt_vol(be_for('bn_know','Gemma 4 31B on your own box',a2))} |")
a1, a2 = api("qwen27", "page"), api_alt("qwen27", "page")
sl.append(f"| Document parsing | Qwen3.8-27B | {fmt_usd(a1*1000)}; own box (PaddleOCR-VL-1.5 on T2) wins above {fmt_vol(be_for('parse','PaddleOCR-VL-1.5',a1))} a month | {fmt_usd(a2*1000)}; above {fmt_vol(be_for('parse','PaddleOCR-VL-1.5',a2))} |")
a = AGENT_CODE
c1 = api_agent_code("qwen27"); i, o, c = ALT["qwen27"]
c2 = api_tokens(i, o, a["uncached_in"], a["out"], cached_in=a["cached_in"], p_cached=c)
sl.append(f"| Coding agent | Qwen3.8-27B | {fmt_usd(c1*1000)}; own box wins above {fmt_vol(be_for('code_agent','Qwen3.8-27B on your own box',c1))} tasks a month | {fmt_usd(c2*1000)}; above {fmt_vol(be_for('code_agent','Qwen3.8-27B on your own box',c2))} |")
FR["sens_hosted"] = "\n".join(sl)

# references
FR["refs"] = "\n".join(f"{i+1}. {txt}" for i, (k, txt) in enumerate(REFS))

# a few scalar values used in prose
FR["kwh_usd"] = f"{KWH:.4f}"
FR["fx"] = f"{FX}"
for k in MAIN + ["T3F"]:
    FR[f"price:{k}"] = f"{TIERS[k]['price']:,.0f}"
    FR[f"month:{k}"] = f"{TIERS[k]['price']/AMORT_MONTHS:,.0f}"

json.dump(FR, open("/home/claude/out/fragments.json", "w"), indent=1)
json.dump({k: {kk: vv for kk, vv in t.items()} for k, t in TIERS.items()}, open("/home/claude/out/tiers.json", "w"), indent=1, default=str)
print("tasks:", len(TASKS), "csv rows:", len(rows_csv))
print(FR["tiers"])
print(FR["master"])

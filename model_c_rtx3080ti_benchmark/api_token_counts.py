"""Offline estimate of Model A1 (offshore-API) token counts per task, from what the local L3 benchmark sent/received.

Everything is a PROXY: no hosted model or token-count API is ever called. Tokenizers are offline only
(tiktoken o200k_base = OpenAI proxy; Hugging Face google/gemma-4-12b-it = Gemini proxy; optionally a local
model's own tokenizer for a sanity check). HF_HUB_OFFLINE=1 is forced, so a tokenizer that is not in the local
cache is reported as NA instead of being downloaded.

Method
------
Population : Layer 3 only (layer == L3, phase == measure) rows of results/raw/requests.csv and
             results/raw/responses.jsonl (opened read-only, streamed; nothing is printed except aggregates).
t_in       : the text of every prompt actually sent is rebuilt with the benchmark's own code
             (run_tasks.build_items -> prompts.render) from the sampled cache hf_slice_cache/<task>/rows.jsonl
             (read with load_public_datasets.read_cache, i.e. cache only, no network). L3 sends ONE user message
             and no system message, so the counted text is the user message text. The chat template, the JSON
             schema passed as Ollama `format` (T1/T5/T6) and image tokens are NOT counted. The rebuilt text is
             validated against the logged `input_chars`; rows that do not match are dropped and reported.
             Unit = unique prompt (task, language, sample_id, text) over rows with an L3 measure record.
             The standard prompt (prompts.render without a model override) is what an API would receive;
             a model-specific override (glm_ocr `ocr_prompt` for T4) is reported separately under that model.
Tasks      : legacy T1-T6 and the Bangladesh set T4b, T6b, T7, T8, T9, T10, T11, T12, T13 (languages en, bn, bn_latn,
             bl = Banglish, en2bn / bn2en = T12 translation directions); prompts come from the same loaders and
             prompts.render path as run_tasks.py.
Images     : T4/T4b/T5/T6/T6b/T7/T8 image tokens are NA (config api_image_token_formulas is not set). image_count and mean sent
             width/height (after the max_image_side downscale) come from requests.csv, one value per unique item.
t_out      : `content` of L3 measure rows with think=false and status ok, re-tokenized with o200k and gemma, per
             task x language x source model and pooled over models (row-weighted). These are LOCAL-MODEL outputs
             re-tokenized, used as a proxy for API output length.
t_think_multiplier : think=true rows with status ok: (tokens(thinking) + tokens(content)) / tokens(content).
             `mean` is the aggregate sum(think+content)/sum(content); `median`/`p90` are per-row ratio quantiles.
             Rows with zero-length content are skipped and counted in `note`.
bn_en_ratio_* : ratio of the Bangla mean to the English mean (t_in: prompt means; t_out: pooled means).
Local sanity : prompts re-tokenized with a local model tokenizer (default qwen3p5_4b) vs that model's measured
             prompt_eval_count (think=false, ok rows, text-only tasks T1-T3 and T9-T13; for image tasks
             prompt_eval_count includes image tokens so the ratio is NA). prompt_eval_count includes chat-template tokens and may exclude
             prefix-cached tokens, so the ratio is a consistency check, not an identity.
Statistics : n, mean, median, p90 (numpy linear-interpolated 90th percentile) over the unit above.

Output (new files only): results/api_token_counts.csv, results/api_token_counts_notes.md.
Never writes to results/raw/ or results/run_manifest.json; never touches the GPU or Ollama.

Run:  python api_token_counts.py            (no required arguments; CPU only, well under 2 minutes)
"""
from __future__ import annotations

import os

# Offline / CPU-only / light on the machine: set BEFORE importing numpy, transformers, tiktoken.
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
os.environ["CUDA_VISIBLE_DEVICES"] = ""
os.environ["TOKENIZERS_PARALLELISM"] = "false"
os.environ.setdefault("PYTHONIOENCODING", "utf-8")
for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "RAYON_NUM_THREADS"):
    os.environ.setdefault(_v, "2")

import argparse  # noqa: E402
import csv  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import sys  # noqa: E402
import tempfile  # noqa: E402
import time  # noqa: E402
from collections import Counter, defaultdict  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import load_public_datasets as lpd  # noqa: E402
import run_tasks as rt  # noqa: E402
from bench_common import KEY_FIELDS, RESULTS_DIR, SAMPLE_MANIFEST, load_config, task_n  # noqa: E402
from prompts import render  # noqa: E402

COLUMNS = ["task", "language", "proxy", "source_model", "quantity", "n", "mean", "median", "p90", "method", "note"]
LEGACY_TASKS = ["t1", "t2", "t3", "t4", "t5", "t6"]
NEW_TASKS = ["t4b", "t6b", "t7", "t8", "t9", "t10", "t11", "t12", "t13"]  # Bangladesh task set (1 Nov 2026)
TASKS = LEGACY_TASKS + NEW_TASKS
TEXT_TASKS = ["t1", "t2", "t3", "t9", "t10", "t11", "t12", "t13"]   # no image: prompt_eval_count is comparable
IMAGE_TASKS = ["t4", "t5", "t6", "t4b", "t6b", "t7", "t8"]           # text prompt only; image tokens NA
# bl = Banglish stratum; en2bn / bn2en = translation directions (T12 `language` column)
LANG_ORDER = ["en", "bn", "bn_latn", "bl", "en2bn", "bn2en"]
API_PROXIES = ["o200k", "gemma"]
O200K_URL = "https://openaipublic.blob.core.windows.net/encodings/o200k_base.tiktoken"


# --------------------------------------------------------------------------- small helpers
def lower_priority() -> None:
    """Run below normal priority so this CPU job cannot disturb the concurrent GPU measurement run."""
    if os.name == "nt":
        try:
            import ctypes

            k32 = ctypes.windll.kernel32
            k32.SetPriorityClass(k32.GetCurrentProcess(), 0x00004000)  # BELOW_NORMAL_PRIORITY_CLASS
        except Exception:  # noqa: BLE001
            pass


def num(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def rnd(x, nd=3):
    return "NA" if x is None or (isinstance(x, float) and not math.isfinite(x)) else round(float(x), nd)


def describe(vals):
    """(n, mean, median, p90) of a list of numbers; n=0 -> all None."""
    if not vals:
        return 0, None, None, None
    a = np.asarray(vals, dtype=float)
    return len(a), float(a.mean()), float(np.median(a)), float(np.percentile(a, 90))


def lang_sort(langs):
    return sorted(langs, key=lambda l: LANG_ORDER.index(l) if l in LANG_ORDER else 99)


# --------------------------------------------------------------------------- tokenizers (offline only)
class Tok:
    def __init__(self, proxy: str, label: str, fn, error: str | None = None):
        self.proxy, self.label, self.fn, self.error = proxy, label, fn, error
        self._cache: dict = {}

    @property
    def ok(self) -> bool:
        return self.fn is not None

    def count(self, text: str):
        if self.fn is None or text is None:
            return None
        v = self._cache.get(text)
        if v is None:
            v = self.fn(text)
            self._cache[text] = v
        return v


def load_o200k(spec: dict) -> Tok:
    label = spec.get("label", "OpenAI proxy (o200k_base)")
    try:
        import tiktoken

        cache_dir = (os.environ.get("TIKTOKEN_CACHE_DIR") or os.environ.get("DATA_GYM_CACHE_DIR")
                     or os.path.join(tempfile.gettempdir(), "data-gym-cache"))
        cached = Path(cache_dir) / hashlib.sha1(O200K_URL.encode()).hexdigest()
        if not cached.exists():  # would need a network download of the vocab file -> stay offline
            return Tok("o200k", label, None, "o200k_base vocab not in local tiktoken cache (offline)")
        enc = tiktoken.get_encoding(spec.get("name", "o200k_base"))
        return Tok("o200k", label, lambda t: len(enc.encode(t, disallowed_special=())))
    except Exception as e:  # noqa: BLE001
        return Tok("o200k", label, None, f"{type(e).__name__}")


def load_hf(proxy: str, repo: str | None, label: str) -> Tok:
    if not repo:
        return Tok(proxy, label, None, "no repo configured")
    try:
        from transformers import AutoTokenizer

        tk = AutoTokenizer.from_pretrained(repo, trust_remote_code=False)
        return Tok(proxy, label, lambda t: len(tk.encode(t, add_special_tokens=False)))
    except Exception as e:  # noqa: BLE001
        return Tok(proxy, label, None, f"{type(e).__name__} (not in local HF cache / gated, offline)")


# --------------------------------------------------------------------------- raw logs (read-only)
def read_requests(path: Path):
    """L3 measure rows of requests.csv keyed by KEY_FIELDS (last occurrence wins)."""
    need = ["model", "task", "language", "sample_id", "think", "status", "input_chars", "prompt_eval_count",
            "eval_count", "num_predict", "image_count", "image_w", "image_h", "subgroup"]
    reqs, st = {}, Counter()
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            st["rows_total"] += 1
            if r.get("layer") != "L3" or r.get("phase") != "measure":
                continue
            if r.get("status") is None:  # partially written last line
                st["partial_row_skipped"] += 1
                continue
            key = tuple(r.get(k) for k in KEY_FIELDS)
            if key in reqs:
                st["duplicate_key_replaced"] += 1
            reqs[key] = {k: r.get(k) for k in need}
    st["l3_measure_unique"] = len(reqs)
    return reqs, st


def read_responses(path: Path, reqs: dict):
    """Stream responses.jsonl; keep content/thinking only for L3 measure records that match a request row."""
    resp, st = {}, Counter()
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                d = json.loads(line)
            except ValueError:
                st["bad_json_line_skipped"] += 1
                continue
            if d.get("layer") != "L3" or d.get("phase") != "measure":
                continue
            st["l3_measure_records"] += 1
            key = tuple(d.get(k) for k in KEY_FIELDS)
            if key not in reqs:
                st["no_matching_request_row"] += 1
                continue
            if key in resp:
                st["duplicate_key_replaced"] += 1
            resp[key] = (d.get("content") or "", d.get("thinking") or "")
    return resp, st


# --------------------------------------------------------------------------- output collector
class Out:
    def __init__(self):
        self.rows: list[dict] = []
        self.S: dict = {}  # (task, language, proxy, source, quantity) -> (n, mean, median, p90)

    def add(self, task, language, proxy, source, quantity, vals=None, *, stats=None, method="", note=""):
        n, mean, med, p90 = stats if stats is not None else describe(vals)
        self.S[(task, language, proxy, source, quantity)] = (n, mean, med, p90)
        self.rows.append({"task": task, "language": language, "proxy": proxy, "source_model": source,
                          "quantity": quantity, "n": n, "mean": rnd(mean), "median": rnd(med), "p90": rnd(p90),
                          "method": method, "note": note})

    def write_csv(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNS)
            w.writeheader()
            w.writerows(self.rows)


def subgroup_note(task: str, pairs: list, tok_label: str = "") -> str:
    """pairs = [(subgroup, value)] -> 'line: n=8 mean=12.3; page: n=8 mean=456.7' (T3 / T4 only)."""
    if task not in ("t3", "t4"):
        return ""
    g = defaultdict(list)
    for sg, v in pairs:
        if v is not None:
            g[sg or "NA"].append(v)
    return "; ".join(f"{sg}: n={len(v)} mean={np.mean(v):.1f}" for sg, v in sorted(g.items()))


# --------------------------------------------------------------------------- main
def main() -> None:
    ap = argparse.ArgumentParser(description="Offline API (Model A1) token-count proxies from L3 prompts/outputs.")
    ap.add_argument("--raw-dir", default=str(RESULTS_DIR / "raw"), help="read-only; requests.csv + responses.jsonl")
    ap.add_argument("--out-csv", default=str(RESULTS_DIR / "api_token_counts.csv"))
    ap.add_argument("--out-notes", default=str(RESULTS_DIR / "api_token_counts_notes.md"))
    ap.add_argument("--local-models", default="qwen3p5_4b",
                    help="comma-separated model keys whose own tokenizer is used for the sanity check")
    a = ap.parse_args()
    lower_priority()
    t0 = time.time()
    raw = Path(a.raw_dir)
    cfg = load_config()
    models_cfg = {m["key"]: m for m in cfg["models"]}
    local_keys = [k for k in a.local_models.split(",") if k]

    # ---- tokenizers
    pcfg = cfg["proxy_tokenizers"]
    toks: dict[str, Tok] = {"o200k": load_o200k(pcfg["o200k"]),
                            "gemma": load_hf("gemma", pcfg["gemma"].get("repo"), pcfg["gemma"]["label"])}
    for k in local_keys:
        repo = cfg["tokenizer_repos"].get(k)
        toks[f"local_{k}"] = load_hf(f"local_{k}", repo, f"local model tokenizer {k} ({repo})")
    for t in toks.values():
        print(f"[tokenizer] {t.proxy}: {'ok' if t.ok else 'NA - ' + str(t.error)}")
    api_toks = [toks[p] for p in API_PROXIES]

    # ---- sampled cache (cache only, no network) + sample manifest check
    manifest = json.loads(SAMPLE_MANIFEST.read_text(encoding="utf-8"))
    cache, cache_note = {}, {}
    for t in TASKS:
        e = manifest.get(t, {})
        if e.get("status") != "ok":
            cache_note[t] = f"sample manifest status={e.get('status')}"
            continue
        if e.get("n_requested") != task_n(cfg, t):
            cache_note[t] = f"manifest n_requested={e.get('n_requested')} != current task_n={task_n(cfg, t)}"
        rows = lpd.read_cache(t)
        if rows is not None:
            cache[t] = rows
    # ---- raw logs
    reqs, rq_stats = read_requests(raw / "requests.csv")
    resp, rs_stats = read_responses(raw / "responses.jsonl", reqs)

    # items are rebuilt only for the (task, think) combinations that have L3 measure rows
    items: dict = {}
    for t, think in sorted({(r["task"], r["think"] == "true") for r in reqs.values()}):
        if t in cache:
            its = rt.build_items(cfg, t, cache[t], False, think)
            items[(t, think)] = {(it["language"], it["sample_id"]): it for it in its}
    task_cfg_missing = sorted({r["task"] for r in reqs.values()} - set(TASKS))
    if task_cfg_missing:
        print(f"[warn] L3 tasks in the raw log that this script does not know: {task_cfg_missing}")

    # ---- rebuild prompts, validate against logged input_chars
    chk = defaultdict(Counter)  # task -> match / mismatch / unchecked / no_item
    std_pop: dict = {}  # (task, lang, sid, std_text) -> subgroup
    model_pop: dict = defaultdict(dict)  # model -> {(task, lang, sid, text): subgroup}
    fmt_by_task: dict = {}
    for key, r in reqs.items():
        task, lang, sid = r["task"], r["language"], r["sample_id"]
        r["think_b"] = r["think"] == "true"
        r["text"] = None
        item = items.get((task, r["think_b"]), {}).get((lang, sid))
        if item is None:
            chk[task]["no_item"] += 1
            continue
        mcfg = models_cfg.get(r["model"])
        p = render(task, lang, item["row"], mcfg)
        std = render(task, lang, item["row"], None)["text"]
        ic = num(r["input_chars"])
        if ic is None:
            chk[task]["unchecked"] += 1
        elif int(ic) == len(p["text"]):
            chk[task]["match"] += 1
        else:
            chk[task]["mismatch"] += 1
            continue
        r["text"], r["sg"] = p["text"], item.get("subgroup")
        std_pop[(task, lang, sid, std)] = item.get("subgroup")
        if p["text"] != std:
            model_pop[r["model"]][(task, lang, sid, p["text"])] = item.get("subgroup")
        if p["format"] is not None:
            fmt_by_task[task] = p["format"]

    out = Out()
    langs_by_task = {t: lang_sort({k[1] for k in std_pop if k[0] == t}) for t in TASKS}

    def na_row(task, lang, proxy, source, quantity, method, why):
        out.add(task, lang, proxy, source, quantity, stats=(0, None, None, None), method=method, note=why)

    # ---- t_in
    sanity: dict = {}  # (local_key, task, lang) -> dict
    for lk in local_keys:
        tk = toks[f"local_{lk}"]
        if not tk.ok:
            continue
        for key, r in reqs.items():
            if (r["model"] != lk or r["think_b"] or r["status"] != "ok" or r["text"] is None
                    or r["task"] not in TEXT_TASKS):
                continue
            pec = num(r["prompt_eval_count"])
            if pec is None or pec <= 0:
                continue
            s = sanity.setdefault((lk, r["task"], r["language"]), {"loc": 0, "pec": 0, "n": 0, "d": []})
            c = tk.count(r["text"])
            s["loc"] += c
            s["pec"] += pec
            s["n"] += 1
            s["d"].append(pec - c)

    def t_in_method(tk: Tok, model_specific: bool = False) -> str:
        return (f"proxy: {tk.label}; re-tokenized user-message text rebuilt via prompts.render "
                f"({'model-specific prompt override' if model_specific else 'standard prompt'}); no system message, "
                "chat template, JSON-schema format or image tokens; unique prompts over L3 measure rows")

    for task in TASKS:
        for lang in langs_by_task[task]:
            pop = {k: sg for k, sg in std_pop.items() if k[0] == task and k[1] == lang}
            for tk in toks.values():
                m = t_in_method(tk)
                if not tk.ok:
                    na_row(task, lang, tk.proxy, "prompt", "t_in", m, f"tokenizer unavailable: {tk.error}")
                    continue
                vals = [tk.count(k[3]) for k in pop]
                notes = []
                if task in IMAGE_TASKS:
                    notes.append("text prompt only; image tokens NA (api_image_token_formulas not configured)")
                if task in fmt_by_task:
                    ft = tk.count(json.dumps(fmt_by_task[task], ensure_ascii=False))
                    notes.append(f"JSON-schema `format` not included (~{ft} tokens if serialised)")
                sgn = subgroup_note(task, [(sg, tk.count(k[3])) for k, sg in pop.items()])
                if sgn:
                    notes.append(f"subgroups: {sgn}")
                ck = chk[task]
                if ck["mismatch"] or ck["no_item"]:
                    notes.append(f"rebuilt-vs-logged input_chars: dropped mismatch={ck['mismatch']} no_item={ck['no_item']}")
                if tk.proxy.startswith("local_"):
                    lk = tk.proxy[len("local_"):]
                    s = sanity.get((lk, task, lang))
                    if task in IMAGE_TASKS:
                        notes.append(f"sanity vs {lk} prompt_eval_count: NA (prompt_eval_count includes image tokens)")
                    elif s:
                        notes.append(f"sanity vs {lk} prompt_eval_count (think=false, ok rows): "
                                     f"sum_local/sum_pec={s['loc'] / s['pec']:.3f}, n={s['n']}, "
                                     f"mean(pec-local)={np.mean(s['d']):.1f}")
                out.add(task, lang, tk.proxy, "prompt", "t_in", vals, method=m, note="; ".join(notes))
    # model-specific prompt overrides (e.g. glm_ocr ocr_prompt for T4)
    for mk, pop_m in model_pop.items():
        for task in TASKS:
            for lang in lang_sort({k[1] for k in pop_m if k[0] == task}):
                pop = [k for k in pop_m if k[0] == task and k[1] == lang]
                for tk in toks.values():
                    m = t_in_method(tk, True)
                    if not tk.ok:
                        na_row(task, lang, tk.proxy, mk, "t_in", m, f"tokenizer unavailable: {tk.error}")
                        continue
                    nt = ("config ocr_prompt replaces the standard T4 prompt for this model; "
                          + ("text prompt only; image tokens NA" if task in IMAGE_TASKS else ""))
                    out.add(task, lang, tk.proxy, mk, "t_in", [tk.count(k[3]) for k in pop], method=m, note=nt)

    # ---- images (T4/T5/T6): one value per unique item
    img_seen: dict = {}
    img_conflict = 0
    for r in reqs.values():
        if r["task"] not in IMAGE_TASKS:
            continue
        vals = (num(r["image_count"]), num(r["image_w"]), num(r["image_h"]))
        k = (r["task"], r["language"], r["sample_id"])
        if k in img_seen and img_seen[k] != vals:
            img_conflict += 1
        img_seen[k] = vals
    for task in IMAGE_TASKS:
        for lang in lang_sort({k[1] for k in img_seen if k[0] == task}):
            v = [x for k, x in img_seen.items() if k[0] == task and k[1] == lang]
            im = ("requests.csv L3 measure rows, one value per unique item (task, language, sample_id); "
                  "w/h are the sent dimensions after the max_image_side downscale")
            nt = "image tokens NA: api_image_token_formulas not configured"
            out.add(task, lang, "NA", "pooled", "image_count", [x[0] for x in v if x[0] is not None], method=im, note=nt)
            out.add(task, lang, "NA", "pooled", "image_w_mean", [x[1] for x in v if x[1] is not None], method=im, note=nt)
            out.add(task, lang, "NA", "pooled", "image_h_mean", [x[2] for x in v if x[2] is not None], method=im, note=nt)

    # ---- t_out and t_think_multiplier from responses
    skipped_nonok = Counter()  # (task, lang, model, think) -> n
    tout_rows, think_rows = [], []
    think_skip_zero = Counter()
    for key, r in reqs.items():
        if r["status"] != "ok":
            skipped_nonok[(r["task"], r["language"], r["model"], r["think_b"])] += 1
    no_resp = 0
    for key, r in reqs.items():
        if r["status"] != "ok":
            continue
        if key not in resp:
            no_resp += 1
            continue
        content, thinking = resp[key]
        item = items.get((r["task"], r["think_b"]), {}).get((r["language"], r["sample_id"]))
        sg = item.get("subgroup") if item else None
        trunc = (num(r["eval_count"]) is not None and num(r["num_predict"]) is not None
                 and num(r["eval_count"]) >= num(r["num_predict"]))
        rec = {"task": r["task"], "lang": r["language"], "model": r["model"], "sg": sg, "trunc": trunc,
               "empty": len(content.strip()) == 0, "c": {}, "t": {}}
        for tk in api_toks:
            if tk.ok:
                rec["c"][tk.proxy] = tk.count(content)
                if r["think_b"]:
                    rec["t"][tk.proxy] = tk.count(thinking)
        (think_rows if r["think_b"] else tout_rows).append(rec)

    def out_method(tk):
        return (f"local-model output, re-tokenized with proxy {tk.label}; content of L3 measure rows, think=false, "
                "status ok; no chat-template/EOS tokens")

    groups = defaultdict(list)
    for d in tout_rows:
        groups[(d["task"], d["lang"], d["model"])].append(d)
        groups[(d["task"], d["lang"], "pooled")].append(d)
    for (task, lang, src) in sorted(groups, key=lambda k: (k[0], lang_sort([k[1]]), k[2] != "pooled", k[2])):
        g = groups[(task, lang, src)]
        for tk in api_toks:
            if not tk.ok:
                na_row(task, lang, tk.proxy, src, "t_out", out_method(tk), f"tokenizer unavailable: {tk.error}")
                continue
            vals = [d["c"][tk.proxy] for d in g]
            nt = [f"empty_content={sum(d['empty'] for d in g)}", f"hit_num_predict={sum(d['trunc'] for d in g)}"]
            if src == "pooled":
                nt.append("models=" + ",".join(sorted({d["model"] for d in g})) + "; pooled row-weighted")
                nt.append("skipped_non_ok=" + str(sum(v for (t_, l_, m_, th), v in skipped_nonok.items()
                                                      if t_ == task and l_ == lang and not th)))
            else:
                nt.append("skipped_non_ok=" + str(skipped_nonok.get((task, lang, src, False), 0)))
            sgn = subgroup_note(task, [(d["sg"], d["c"][tk.proxy]) for d in g])
            if sgn:
                nt.append(f"subgroups: {sgn}")
            out.add(task, lang, tk.proxy, src, "t_out", vals, method=out_method(tk), note="; ".join(nt))

    tgroups = defaultdict(list)
    for d in think_rows:
        tgroups[(d["task"], d["lang"], d["model"])].append(d)
        tgroups[(d["task"], d["lang"], "pooled")].append(d)

    def th_method(tk):
        return (f"local-model output, re-tokenized with proxy {tk.label}; think=true, status ok; "
                "mean = sum(tok(thinking)+tok(content))/sum(tok(content)) (aggregate); median/p90 = per-row ratio; "
                "zero-length content skipped")

    for (task, lang, src) in sorted(tgroups, key=lambda k: (k[0], lang_sort([k[1]]), k[2] != "pooled", k[2])):
        g = tgroups[(task, lang, src)]
        for tk in api_toks:
            if not tk.ok:
                na_row(task, lang, tk.proxy, src, "t_think_multiplier", th_method(tk),
                       f"tokenizer unavailable: {tk.error}")
                continue
            use = [d for d in g if d["c"][tk.proxy] > 0]
            skipped = len(g) - len(use)
            nt = [f"skipped_zero_content={skipped} of {len(g)} think rows",
                  f"thinking_empty={sum(1 for d in use if d['t'][tk.proxy] == 0)}",
                  f"hit_num_predict={sum(d['trunc'] for d in g)}"]
            if src == "pooled":
                nt.append("models=" + ",".join(sorted({d["model"] for d in g})))
            if use:
                ratios = [(d["t"][tk.proxy] + d["c"][tk.proxy]) / d["c"][tk.proxy] for d in use]
                sc = sum(d["c"][tk.proxy] for d in use)
                agg = (sum(d["t"][tk.proxy] for d in use) + sc) / sc
                _, pr_mean, pr_med, pr_p90 = describe(ratios)
                nt.append(f"per_row_mean={pr_mean:.3f}")
                nt.append(f"mean_tok_thinking={np.mean([d['t'][tk.proxy] for d in use]):.1f}; "
                          f"mean_tok_content={np.mean([d['c'][tk.proxy] for d in use]):.1f}")
                out.add(task, lang, tk.proxy, src, "t_think_multiplier", stats=(len(use), agg, pr_med, pr_p90),
                        method=th_method(tk), note="; ".join(nt))
            else:
                out.add(task, lang, tk.proxy, src, "t_think_multiplier", stats=(0, None, None, None),
                        method=th_method(tk), note="; ".join(nt) + "; no usable rows")

    # ---- bn/en ratios
    def ratio_rows(quantity_src, qty_out, source, proxies):
        for task in TASKS:
            # T12 `language` is a translation direction: ratio = Bangla-text tokens / English-text tokens of the same
            # sentences (input: bn2en source / en2bn source; output: en2bn target / bn2en target).
            if task == "t12":
                bl_, el_ = ("bn2en", "en2bn") if quantity_src == "t_in" else ("en2bn", "bn2en")
            else:
                bl_, el_ = "bn", "en"
            for proxy in proxies:
                e = out.S.get((task, el_, proxy, source, quantity_src))
                b = out.S.get((task, bl_, proxy, source, quantity_src))
                if not e or not b:
                    continue
                if not e[0] or not b[0] or e[1] in (None, 0) or b[1] is None:
                    na_row(task, "bn/en", proxy, source, qty_out, f"ratio of bn mean to en mean ({quantity_src})",
                           "proxy unavailable or no data")
                    continue
                med = b[2] / e[2] if e[2] else None
                p90 = b[3] / e[3] if e[3] else None
                out.add(task, "bn/en", proxy, source, qty_out, stats=(min(e[0], b[0]), b[1] / e[1], med, p90),
                        method=f"proxy ratio: bn mean / en mean of {quantity_src}; median and p90 columns are "
                               "ratios of the per-language medians / p90s",
                        note=f"en mean={e[1]:.1f} (n={e[0]}); bn mean={b[1]:.1f} (n={b[0]})"
                             + (f"; language keys: bn side={bl_}, en side={el_} (translation directions, same sentences)"
                                if task == "t12" else "")
                             + ("; tokens of local-model output, pooled over models" if qty_out.endswith("out") else ""))

    ratio_rows("t_in", "bn_en_ratio_in", "prompt", [t.proxy for t in toks.values() if t.ok])
    ratio_rows("t_out", "bn_en_ratio_out", "pooled", [t.proxy for t in api_toks if t.ok])

    out.write_csv(Path(a.out_csv))

    # ---- console summary (aggregates only)
    print(f"[data] requests.csv rows={rq_stats['rows_total']} L3 measure unique={rq_stats['l3_measure_unique']} "
          f"dup_replaced={rq_stats.get('duplicate_key_replaced', 0)} partial={rq_stats.get('partial_row_skipped', 0)}")
    print(f"[data] responses.jsonl L3 measure records={rs_stats['l3_measure_records']} "
          f"unmatched={rs_stats.get('no_matching_request_row', 0)} bad_json={rs_stats.get('bad_json_line_skipped', 0)} "
          f"requests_without_response={no_resp}")
    print("[check] rebuilt prompt chars vs logged input_chars (rows): "
          + "; ".join(f"{t}: match={chk[t]['match']} mismatch={chk[t]['mismatch']} unchecked={chk[t]['unchecked']} "
                      f"no_item={chk[t]['no_item']}" for t in TASKS))
    for t, w in cache_note.items():
        print(f"[warn] {t}: {w}")
    print("task lang    | o200k t_in mean (n) | gemma t_in mean | o200k t_out pooled mean (n) | gemma t_out pooled")
    for task in TASKS:
        for lang in langs_by_task[task]:
            g = lambda p, s, q: out.S.get((task, lang, p, s, q))  # noqa: E731
            f = lambda x: "NA" if not x or x[1] is None else f"{x[1]:.1f}({x[0]})"  # noqa: E731
            print(f"{task}   {lang:<7} | {f(g('o200k', 'prompt', 't_in')):>12} | {f(g('gemma', 'prompt', 't_in')):>10} | "
                  f"{f(g('o200k', 'pooled', 't_out')):>12} | {f(g('gemma', 'pooled', 't_out')):>10}")
    for q in ("bn_en_ratio_in", "bn_en_ratio_out"):
        for (task, lang, proxy, src, qq), v in sorted(out.S.items()):
            if qq == q and v[1] is not None:
                print(f"{q} {task} {proxy}: {v[1]:.3f}")
    for (lk, task, lang), s in sorted(sanity.items()):
        print(f"[sanity] local_{lk} {task} {lang}: sum_local/sum_pec={s['loc'] / s['pec']:.3f} n={s['n']} "
              f"mean(pec-local)={np.mean(s['d']):.1f}")
    for lk in local_keys:
        ss = [s for (k, t, l), s in sanity.items() if k == lk]
        if ss:
            L, P = sum(s["loc"] for s in ss), sum(s["pec"] for s in ss)
            print(f"[sanity] local_{lk} all text tasks: sum_local/sum_pec={L / P:.3f} n={sum(s['n'] for s in ss)}")

    write_notes(Path(a.out_notes), cfg, out, toks, api_toks, local_keys, sanity, chk, rq_stats, rs_stats, no_resp,
                skipped_nonok, think_rows, tout_rows, langs_by_task, img_conflict, cache_note, model_pop)
    print(f"[done] {len(out.rows)} rows -> {a.out_csv}; notes -> {a.out_notes}; {time.time() - t0:.0f}s")


# --------------------------------------------------------------------------- notes
def write_notes(path, cfg, out, toks, api_toks, local_keys, sanity, chk, rq, rs, no_resp, skipped_nonok, think_rows,
                tout_rows, langs_by_task, img_conflict, cache_note, model_pop) -> None:
    S = out.S
    L = []
    w = L.append
    w("# API token counts for Model A1 (offshore API): offline proxy estimates\n")
    w(f"Generated by `api_token_counts.py` on {time.strftime('%Y-%m-%d %H:%M')}. Output: `results/api_token_counts.csv` "
      "(columns: task, language, proxy, source_model, quantity, n, mean, median, p90, method, note).\n")
    w("**Every number here is a proxy.** No hosted model or token-count API was called (config "
      "`anthropic_count_tokens` is false and untouched). Tokenizers are offline only.\n")
    w("## Proxies and labels\n")
    for t in toks.values():
        w(f"- `{t.proxy}`: {t.label}. " + ("Loaded." if t.ok else f"**NA: {t.error}.**"))
    w("- `NA` (images): image rows carry no tokenizer; image tokens are NA.\n")
    w("Label used in the CSV `method` column for `t_out` and `t_think_multiplier`: "
      "**local-model output, re-tokenized**.\n")
    w("## Method\n")
    w("Population: Layer 3 rows (`layer=L3`, `phase=measure`) of `results/raw/requests.csv` and `responses.jsonl`, "
      "opened read-only and streamed. Sampled data only (`hf_slice_cache/` read via `load_public_datasets.read_cache`; "
      "no network, no full split). Keys are de-duplicated on (layer, model, task, language, sample_id, think, "
      "concurrency, repeat), last occurrence wins.\n")
    w("**t_in.** Prompt text is rebuilt with the benchmark's own `run_tasks.build_items` and `prompts.render`, for "
      "each (task, language, sample_id, think) that has an L3 measure row (think-on runs use a smaller prefix of the "
      "same sample, and T3 multi-passage items are rebuilt per think setting). L3 sends a single user message and no "
      "system message (`session.Session.messages`), so the counted text is that user message. **Not counted:** the "
      "chat template, the JSON schema passed as Ollama `format` (T1, T5, T6, T6b, T8-T11, T13; its approximate size "
      "is given in each row's `note`), and image tokens. The rebuilt text length is checked against the logged "
      "`input_chars`; rows that do not match are dropped (reported below). The unit is the unique prompt, so `n` is the "
      "number of distinct prompts, not requests. The standard prompt is what an API would receive; the glm_ocr "
      "`ocr_prompt` override (T4, T4b, T7) is reported separately under `source_model=glm_ocr`. Task set: legacy "
      "T1-T6 plus the Bangladesh set T4b, T6b, T7, T8, T9, T10, T11, T12, T13 (added 1 Nov 2026; same loaders and "
      "`prompts.render` path as the suite). Language codes: `bl` = Banglish (Bangla in Latin script; T9, T10), "
      "`bn_latn` = romanized Bangla (T1), `en2bn` / `bn2en` = translation direction (T12).\n")
    w("**Images (T4, T4b, T5, T6, T6b, T7, T8).** API image-token formulas are not configured "
      "(`api_image_token_formulas: null`), so "
      "image tokens are NA. `image_count`, `image_w_mean` and `image_h_mean` come from `requests.csv` (sent dimensions "
      "after the `max_image_side` downscale), one value per unique item; the value is in the `mean` column.\n")
    w("**t_out.** `content` of L3 measure rows with `think=false` and `status=ok`, re-tokenized with o200k and gemma "
      "(no chat-template or EOS tokens). Reported per source model and pooled (row-weighted over all rows, so models "
      "that emit more rows or longer text weigh more). Empty answers count as 0 tokens and are listed in `note`, as "
      "are rows that hit `num_predict`.\n")
    w("**t_think_multiplier.** `think=true`, `status=ok` rows: (tokens of `thinking` + tokens of `content`) / tokens "
      "of `content`. The `mean` column is the aggregate ratio sum(thinking+content)/sum(content); `median` and `p90` "
      "are per-row ratios (the per-row mean is in `note` and is inflated by short answers). Rows whose content is "
      "zero-length are skipped and counted in `note`. Thinking runs are few (a stratified prefix of the sample), so "
      "`n` is small.\n")
    w("**bn_en_ratio_in / bn_en_ratio_out.** Bangla mean divided by English mean (`language` = `bn/en`). In: unique "
      "prompt means. Out: pooled `t_out` means. `median`/`p90` columns hold the ratios of the per-language medians/p90s. "
      "T1, T2, T6, T6b use the same underlying items in both languages (T6/T6b: same images, translated instruction). "
      "T3, T8 and T9 use different items per language/stratum, so their ratio mixes script effect and content "
      "difference. T12 `language` is a translation direction over the same sentences: input ratio = bn2en / en2bn "
      "(Bangla-source / English-source text), output ratio = en2bn / bn2en (Bangla / English translation). Tasks "
      "without both languages (T4, T4b, T5, T7, T10, T11, T13) have no ratio.\n")
    w("**Statistics.** n, mean, median and p90 (numpy linear-interpolated 90th percentile).\n")
    w("## Reconstruction check (rebuilt prompt length vs logged `input_chars`)\n")
    w("| task | match | mismatch (dropped) | unchecked | no item found |")
    w("|---|---|---|---|---|")
    for t in TASKS:
        c = chk[t]
        w(f"| {t} | {c['match']} | {c['mismatch']} | {c['unchecked']} | {c['no_item']} |")
    w("")
    w(f"Raw log snapshot read: requests.csv rows (all layers) {rq['rows_total']}; L3 measure unique {rq['l3_measure_unique']}; "
      f"responses.jsonl L3 measure records {rs['l3_measure_records']}; request rows without a response record {no_resp}; "
      f"partial/bad lines skipped {rq.get('partial_row_skipped', 0) + rs.get('bad_json_line_skipped', 0)}. "
      "L2 rows in the same files are ignored here.\n")
    ns = Counter()
    for (t, l, m, th), v in skipped_nonok.items():
        ns[th] += v
    w(f"Rows with status other than ok (excluded from t_out / think multiplier): think=false {ns[False]}, think=true {ns[True]}.\n")
    for t, why in cache_note.items():
        w(f"Cache warning for {t}: {why}.\n")
    w("## Local-tokenizer sanity check\n")
    w("Same rebuilt prompts, tokenized with the model's own HF tokenizer, vs the measured Ollama `prompt_eval_count` "
      "of that model (`think=false`, `status=ok`, text-only tasks T1, T2, T3, T9-T13 where that model ran; for the "
      "image tasks `prompt_eval_count` includes image tokens, so NA). Ratio = sum(local tokens) / "
      "sum(prompt_eval_count). `prompt_eval_count` includes chat-template tokens (ratio below 1) and may exclude "
      "prefix-cached tokens such as a shared instruction prefix (ratio above 1); the ratio is therefore a "
      "consistency check only.\n")
    any_s = False
    w("| local tokenizer | task | language | n | sum_local / sum_pec | mean(pec - local) |")
    w("|---|---|---|---|---|---|")
    for lk in local_keys:
        for (k, t, l), s in sorted(sanity.items()):
            if k == lk:
                any_s = True
                w(f"| {lk} | {t} | {l} | {s['n']} | {s['loc'] / s['pec']:.3f} | {np.mean(s['d']):.1f} |")
        ss = [s for (k, t, l), s in sanity.items() if k == lk]
        if ss:
            Lc, P = sum(s["loc"] for s in ss), sum(s["pec"] for s in ss)
            w(f"| {lk} | all text tasks | all | {sum(s['n'] for s in ss)} | {Lc / P:.3f} | "
              f"{np.mean([d for s in ss for d in s['d']]):.1f} |")
    if not any_s:
        w("| NA | NA | NA | 0 | NA | NA |")
    w("")
    w("The gap mean(pec - local) is the chat-template/special-token overhead plus any tokenizer-implementation "
      "differences between Ollama and Hugging Face. Cells where it departs from the ~11-token typical value (see "
      "table) were not investigated.\n")
    w("## Headline numbers (proxy; see CSV for full detail)\n")
    w("Mean tokens per task and language. `t_in` = mean unique-prompt length; `t_out` = pooled mean length of "
      "local-model outputs. NA where a tokenizer could not be loaded.\n")
    w("| task | lang | o200k t_in | gemma t_in | o200k t_out (pooled) | gemma t_out (pooled) |")
    w("|---|---|---|---|---|---|")
    f = lambda x: "NA" if not x or x[1] is None else f"{x[1]:.1f}"  # noqa: E731
    for t in TASKS:
        for l in langs_by_task[t]:
            w(f"| {t} | {l} | {f(S.get((t, l, 'o200k', 'prompt', 't_in')))} | {f(S.get((t, l, 'gemma', 'prompt', 't_in')))} | "
              f"{f(S.get((t, l, 'o200k', 'pooled', 't_out')))} | {f(S.get((t, l, 'gemma', 'pooled', 't_out')))} |")
    w("")
    w("| task | bn/en input (o200k) | bn/en input (gemma) | bn/en output (o200k) | bn/en output (gemma) |")
    w("|---|---|---|---|---|")
    r3 = lambda x: "NA" if not x or x[1] is None else f"{x[1]:.3f}"  # noqa: E731
    for t in TASKS:
        row = [S.get((t, "bn/en", p, s, q)) for q, s in (("bn_en_ratio_in", "prompt"), ("bn_en_ratio_out", "pooled"))
               for p in API_PROXIES]
        if any(row):
            w(f"| {t} | {r3(row[0])} | {r3(row[1])} | {r3(row[2])} | {r3(row[3])} |")
    w("")
    w("## Limitations\n")
    w("- **Local outputs as a proxy for API output length.** `t_out` re-tokenizes what small local models wrote "
      "(LFM3, Qwen3.5, Gemma 4, GLM-OCR). A hosted model will answer with different verbosity, formatting and "
      "refusal/repetition behaviour. Some local models restate the question (T2), emit empty answers or hit "
      "`num_predict` (counts in `note`); pooled means weight every row equally. Pooled T2 `t_out` is strongly "
      "skewed (most models answer with 1 token, the LFM3 models write ~150-200), so its median is far below its mean.")
    w("- **Tokenizers are proxies.** o200k_base approximates OpenAI models only; the Gemma tokenizer approximates "
      "Gemini only. Anthropic and other vendors tokenize differently; the Anthropic count_tokens endpoint was not used.")
    w("- **Image tokens are NA** for T4, T4b, T5, T6, T6b, T7, T8 (no formulas configured). `t_in` for those tasks is "
      "the text instruction only and understates the API input. T8 pages are sent near full size (long side up to "
      "`max_image_side`), so its image cost is likely the largest.")
    w("- **Structured-output schema and chat template excluded.** The JSON schema sent as Ollama `format` (T1, T5, "
      "T6, T6b, T8-T11, T13) and any API system/role framing add tokens that are not in `t_in`; schema size is noted "
      "per row. For label tasks (T6b, T9, T10) the label list is inside the prompt text and is counted.")
    w("- **Thinking-model billing.** API providers bill reasoning tokens as output, and reasoning effort/budget "
      "differs by provider. The multiplier here is from local Qwen3.5/LFM3 thinking text (small n, capped by "
      "`num_predict_think`) and is indicative only; rows truncated before any answer have empty content and are "
      "skipped (counted in `note`), which biases the multiplier downward. Where the visible answer is tiny "
      "(T2: 1 token) the ratio is in the thousands and is not meaningful as a scalar; use the absolute "
      "`mean_tok_thinking` in `note` instead.")
    w("- **Small samples.** Items per task and language are small (the `n` of each `t_in` row: 15-60 unique prompts); "
      "thinking-on runs exist only for the legacy tasks and use 4 items (12 for T2). Treat medians/p90 as indicative.")
    w("- **T3 mixes** single articles and ~1200-token multi-passage items; the per-subgroup means are in `note`. "
      "T4 mixes single-line and full-page transcriptions (subgroup means in `note`).")
    w("- **Synthetic / sampled content.** T9 (bank intents) is template-generated and T11/T13/T12 come from small "
      "seeded samples; their lengths may differ from production traffic.")
    w("- **Snapshot.** Rerunning the script re-reads the raw logs as they are at that moment.")
    w("")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

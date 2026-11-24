"""Layer 1: cross-lingual token fertility (CPU only, offline after the sampled caches exist).

phi = tokens(X) / tokens(EN) per aligned row, X in {ben_Beng, ben_Latn}. Raw text only: no chat template,
no special tokens. Also the fixed English overhead of each task's prompt template, per tokenizer.

Outputs: results/token_fertility.csv, results/template_overhead_tokens.csv, results/summary_L1.csv
"""
from __future__ import annotations

import argparse
import csv
import time

import numpy as np

import load_public_datasets as lpd
from bench_common import RESULTS_DIR, load_config, say
from metrics import bootstrap_ci
from prompts import TASK_LANGS, template_only


class Tok:
    def __init__(self, name: str, label: str, is_proxy: bool, count_fn):
        self.name, self.label, self.is_proxy, self.count = name, label, is_proxy, count_fn


def build_tokenizers(cfg: dict) -> tuple[list[Tok], list[dict]]:
    toks, log = [], []
    from transformers import AutoTokenizer

    for key, repo in cfg["tokenizer_repos"].items():
        try:
            t = AutoTokenizer.from_pretrained(repo)
            toks.append(Tok(key, f"{key} ({repo})", False, lambda s, t=t: len(t.encode(s, add_special_tokens=False))))
            log.append({"tokenizer": key, "status": "ok", "source": repo})
        except Exception as e:  # noqa: BLE001
            log.append({"tokenizer": key, "status": "skipped", "source": repo, "reason": f"{type(e).__name__}"})
    for pkey, p in cfg["proxy_tokenizers"].items():
        name = f"proxy_{pkey}"
        if p["kind"] == "tiktoken":
            import tiktoken

            enc = tiktoken.get_encoding(p["name"])
            toks.append(Tok(name, p["label"], True, lambda s, e=enc: len(e.encode(s, disallowed_special=()))))
            log.append({"tokenizer": name, "status": "ok", "source": p["name"]})
        elif p["kind"] == "hf":
            try:
                t = AutoTokenizer.from_pretrained(p["repo"])
                toks.append(Tok(name, p["label"], True, lambda s, t=t: len(t.encode(s, add_special_tokens=False))))
                log.append({"tokenizer": name, "status": "ok", "source": p["repo"]})
            except Exception as e:  # noqa: BLE001
                log.append({"tokenizer": name, "status": "skipped", "source": p["repo"],
                            "reason": f"{type(e).__name__} (possibly license-gated)"})
        elif p["kind"] == "anthropic_count":
            if cfg.get("anthropic_count_tokens") is True:
                fn = _anthropic_counter(cfg)
                if fn:
                    toks.append(Tok(name, p["label"], True, fn))
                    log.append({"tokenizer": name, "status": "ok", "source": "count_tokens endpoint"})
                    continue
                log.append({"tokenizer": name, "status": "skipped", "reason": "enabled but client/key unavailable"})
            else:
                log.append({"tokenizer": name, "status": "excluded", "reason": "anthropic_count_tokens: false"})
    return toks, log


def _anthropic_counter(cfg: dict):
    """Token COUNTING endpoint only (does not run the model). Used only when the user enabled it."""
    try:
        import anthropic

        client = anthropic.Anthropic()
        model = cfg.get("anthropic_count_model")
        if not model:
            return None
        base = client.messages.count_tokens(model=model, messages=[{"role": "user", "content": "."}]).input_tokens

        def count(s: str) -> int:
            if not s:
                return 0
            n = client.messages.count_tokens(model=model, messages=[{"role": "user", "content": s}]).input_tokens
            return max(0, n - base + 1)

        return count
    except Exception:  # noqa: BLE001
        return None


def build_corpora(cfg: dict) -> dict[str, list[dict]]:
    """corpus -> list of aligned {'en':..., 'bn':..., ['bn_latn':...]} from cached SAMPLES only."""
    corpora: dict[str, list[dict]] = {}
    fl = lpd.load("l1_flores", cfg)
    if fl:
        corpora["flores_plus"] = [{"en": r["en"], "bn": r["bn"]} for r in fl]
    bb = lpd.load("l1_belebele", cfg)
    if bb:
        def pick(r, lang, field):
            d = r.get(lang)
            if d is None:
                return None
            return "\n".join(d["options"]) if field == "options" else d[field]

        for field in ("passage", "question", "options"):
            corpora[f"belebele_{field}"] = [
                {l: pick(r, l, field) for l in ("en", "bn", "bn_latn") if r.get(l) is not None} for r in bb]
    gm = lpd.load("l1_gmmlu", cfg)
    if gm:
        corpora["gmmlu_question_options"] = [
            {l: r[l]["question"] + "\n" + "\n".join(r[l]["options"]) for l in ("en", "bn")} for r in gm]
    return corpora


def main():
    ap = argparse.ArgumentParser()
    ap.parse_args()
    cfg = load_config()
    t0 = time.time()
    corpora = build_corpora(cfg)
    toks, tlog = build_tokenizers(cfg)
    for e in tlog:
        say(f"[L1] tokenizer {e['tokenizer']}: {e['status']} {e.get('reason', '')}")
    nb = cfg["tokenizer_study"]["bootstrap_resamples"]
    out = []
    for tk in toks:
        for cname, rows in corpora.items():
            for x in ("bn", "bn_latn"):
                pairs = [r for r in rows if r.get("en") and r.get(x)]
                if not pairs:
                    continue
                ten = np.array([tk.count(r["en"]) for r in pairs], float)
                tx = np.array([tk.count(r[x]) for r in pairs], float)
                ok = ten > 0
                phi = tx[ok] / ten[ok]
                m, lo, hi, n = bootstrap_ci(phi, nb, cfg["seed"])
                med = float(np.median(phi)) if n else float("nan")
                cen = sum(len(r["en"]) for r in pairs)
                cx = sum(len(r[x]) for r in pairs)
                wen = sum(len(r["en"].split()) for r in pairs)
                wx = sum(len(r[x].split()) for r in pairs)
                out.append({
                    "tokenizer": tk.name, "tokenizer_label": tk.label, "is_proxy": int(tk.is_proxy),
                    "corpus": cname, "pair": f"{x}/en", "pair_label": ("romanized Bangla (transliterated)/English"
                                                                       if x == "bn_latn" else "Bangla/English"),
                    "n": n, "phi_mean": m, "phi_median": med, "phi_ci_lo": lo, "phi_ci_hi": hi,
                    "tokens_en_mean": ten.mean(), "tokens_x_mean": tx.mean(),
                    "chars_per_token_en": cen / ten.sum() if ten.sum() else None,
                    "chars_per_token_x": cx / tx.sum() if tx.sum() else None,
                    "words_per_token_en": wen / ten.sum() if ten.sum() else None,
                    "words_per_token_x": wx / tx.sum() if tx.sum() else None,
                })
        say(f"[L1] {tk.name}: done")
    _write(RESULTS_DIR / "token_fertility.csv", out)

    over = []
    for tk in toks:
        for task, langs in TASK_LANGS.items():
            for lang in langs:
                s = template_only(task, lang)
                over.append({"tokenizer": tk.name, "is_proxy": int(tk.is_proxy), "task": task, "language": lang,
                             "template_tokens": tk.count(s), "template_chars": len(s),
                             "note": "instructions + JSON schema, all content slots empty; no chat template"})
    _write(RESULTS_DIR / "template_overhead_tokens.csv", over)

    summ = [{"tokenizer": r["tokenizer"], "corpus": r["corpus"], "pair": r["pair"], "n": r["n"],
             "phi_mean": round(r["phi_mean"], 3), "phi_ci": f"[{r['phi_ci_lo']:.3f}, {r['phi_ci_hi']:.3f}]"}
            for r in out]
    summ += [{"tokenizer": e["tokenizer"], "corpus": "STATUS", "pair": e["status"], "n": "", "phi_mean": "",
              "phi_ci": e.get("reason", "")} for e in tlog]
    _write(RESULTS_DIR / "summary_L1.csv", summ)
    say(f"[L1] {len(toks)} tokenizers x {len(corpora)} corpora -> {len(out)} rows in {time.time() - t0:.0f}s")


def _write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    cols = list(rows[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()

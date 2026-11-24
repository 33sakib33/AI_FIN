"""Scoring (Section 8.3). Deterministic; unparseable answers count as wrong and set parse_fail=1."""
from __future__ import annotations

import json
import re
import unicodedata

import numpy as np

BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")


# --------------------------------------------------------------------------- MCQ
def parse_json(text: str):
    if text is None:
        return None
    s = text.strip()
    s = re.sub(r"^```(?:json)?\s*|\s*```$", "", s)
    try:
        return json.loads(s)
    except (json.JSONDecodeError, ValueError):
        m = re.search(r"\{.*\}", s, re.S)
        if m:
            try:
                return json.loads(m.group(0))
            except (json.JSONDecodeError, ValueError):
                return None
    return None


def score_t1(content: str, gold: int) -> dict:
    """Belebele: JSON {"answer": 1-4}. Score `answer` only."""
    obj = parse_json(content)
    json_valid = isinstance(obj, dict)
    pred = None
    if json_valid and "answer" in obj:
        try:
            pred = int(str(obj["answer"]).translate(BN_DIGITS).strip())
        except ValueError:
            pred = None
    if pred is None:
        m = re.search(r'"answer"\s*:\s*"?([1-4১-৪])', content or "")
        if m:
            pred = int(m.group(1).translate(BN_DIGITS))
    if pred not in (1, 2, 3, 4):
        return {"score": 0, "parse_fail": 1, "json_valid": int(json_valid), "pred_label": None, "gold_label": gold}
    return {"score": int(pred == int(gold)), "parse_fail": 0, "json_valid": int(json_valid),
            "pred_label": pred, "gold_label": gold}


_T2_PATTERNS = [
    re.compile(r"^\s*\**[\(\[]?([ABCD])[\)\]\.:]?\**(?:\s|$)"),           # leading letter
    re.compile(r"answer\s*(?:is|:)?\s*\**[\(\[]?([ABCD])\b", re.I),       # "answer is X" / "Answer: X"
]
_T2_LAST = re.compile(r"\b([ABCD])\b")


def extract_letter(content: str) -> str | None:
    """Deterministic: leading letter > 'answer is X' > LAST standalone A-D (a restated question can
    contain the article 'A' early on, so the first standalone letter is unreliable)."""
    s = (content or "").strip()
    for p in _T2_PATTERNS:
        m = p.search(s)
        if m:
            return m.group(1).upper()
    found = _T2_LAST.findall(s)
    return found[-1].upper() if found else None


def score_t2(content: str, gold: str) -> dict:
    pred = extract_letter(content)
    if pred is None:
        return {"score": 0, "parse_fail": 1, "pred_label": None, "gold_label": gold}
    return {"score": int(pred == str(gold).strip().upper()), "parse_fail": 0, "pred_label": pred, "gold_label": gold}


# --------------------------------------------------------------------------- Bangla CER / WER
_NUKTA_PRECOMPOSED = {"ড়": "ড়", "ঢ়": "ঢ়", "য়": "য়"}


def normalize_bn(s: str) -> str:
    s = unicodedata.normalize("NFC", s or "")
    s = s.replace("‍", "").replace("‌", "")
    for pre, dec in _NUKTA_PRECOMPOSED.items():  # unify ড় ঢ় য় to base + nukta (the NFC-stable form)
        s = s.replace(pre, dec)
    s = unicodedata.normalize("NFC", s)
    return re.sub(r"\s+", " ", s).strip()


def _edit_distance(a: list, b: list) -> int:
    try:
        from rapidfuzz.distance import Levenshtein

        return Levenshtein.distance(a, b)
    except ImportError:
        prev = list(range(len(b) + 1))
        for i, x in enumerate(a, 1):
            cur = [i]
            for j, y in enumerate(b, 1):
                cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
            prev = cur
        return prev[-1]


def graphemes(s: str) -> list[str]:
    import regex

    return regex.findall(r"\X", s)


def cer_wer(pred: str, ref: str) -> tuple[float | None, float | None]:
    p, r = normalize_bn(pred), normalize_bn(ref)
    rg, rw = graphemes(r), r.split()
    if not rg:
        return None, None
    cer = _edit_distance(graphemes(p), rg) / len(rg)
    wer = _edit_distance(p.split(), rw) / len(rw) if rw else None
    return cer, wer


# --------------------------------------------------------------------------- CORD field F1
def _norm_val(field: str, v) -> str:
    s = str(v if v is not None else "").strip().lower()
    if field.endswith("price") or field.endswith("cnt"):
        s = re.sub(r"[^0-9]", "", s)
    else:
        s = re.sub(r"\s+", " ", s)
    return s


def cord_fields(parse: dict) -> list[tuple[str, str]]:
    """Normalised (field, value) multiset over menu nm/cnt/price, subtotal, tax, total."""
    out = []
    if not isinstance(parse, dict):
        return out
    menu = parse.get("menu") or []
    if isinstance(menu, dict):
        menu = [menu]
    for item in menu if isinstance(menu, list) else []:
        if not isinstance(item, dict):
            continue
        for f in ("nm", "cnt", "price"):
            v = item.get(f)
            if isinstance(v, list):
                v = " ".join(map(str, v))
            if v not in (None, ""):
                out.append((f"menu.{f}", _norm_val(f, v)))
    st = parse.get("sub_total") or {}
    if isinstance(st, dict):
        for f in ("subtotal_price", "tax_price"):
            if st.get(f) not in (None, ""):
                out.append((f"sub_total.{f}", _norm_val(f, st[f])))
    tot = parse.get("total") or {}
    if isinstance(tot, dict) and tot.get("total_price") not in (None, ""):
        out.append(("total.total_price", _norm_val("total_price", tot["total_price"])))
    return [(k, v) for k, v in out if v != ""]


def score_t5(content: str, gt_parse: dict) -> dict:
    obj = parse_json(content)
    json_valid = isinstance(obj, dict)
    gold = cord_fields(gt_parse)
    pred = cord_fields(obj) if json_valid else []
    from collections import Counter

    cg, cp = Counter(gold), Counter(pred)
    tp = sum((cg & cp).values())
    prec = tp / len(pred) if pred else 0.0
    rec = tp / len(gold) if gold else None
    if rec is None:
        f1 = None
    else:
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
    return {"score": f1, "json_valid": int(json_valid), "parse_fail": int(not json_valid),
            "score2": prec, "score2_metric": "field_precision"}


# --------------------------------------------------------------------------- MVTec
def score_t6(content: str, gold_defect: bool) -> dict:
    obj = parse_json(content)
    json_valid = isinstance(obj, dict)
    pred = None
    if json_valid and "defect" in obj:
        v = obj["defect"]
        if isinstance(v, bool):
            pred = v
        elif str(v).strip().lower() in ("true", "false"):
            pred = str(v).strip().lower() == "true"
    if pred is None:
        return {"score": 0, "json_valid": int(json_valid), "parse_fail": 1, "pred_label": None,
                "gold_label": int(gold_defect)}
    return {"score": int(pred == bool(gold_defect)), "json_valid": int(json_valid), "parse_fail": 0,
            "pred_label": int(pred), "gold_label": int(gold_defect)}


# --------------------------------------------------------------------------- ROUGE-L
_SCORERS: dict = {}


def rouge_l(pred: str, ref: str, lang: str) -> tuple[float | None, str]:
    """ROUGE-L F. Bangla requires the XL-Sum multilingual scorer; otherwise NA (never the English tokenizer)."""
    try:
        from rouge_score import rouge_scorer
    except ImportError:
        return None, "rougeL_unavailable"
    if lang == "bn":
        if "bn" not in _SCORERS:
            try:
                _SCORERS["bn"] = rouge_scorer.RougeScorer(["rougeL"], use_stemmer=False, lang="bengali")
            except TypeError:
                _SCORERS["bn"] = None
        sc = _SCORERS["bn"]
        if sc is None:
            return None, "rougeL_bn_unavailable_needs_multilingual_rouge"
        return sc.score(ref, pred)["rougeL"].fmeasure, "rougeL_multilingual_bengali"
    if "en" not in _SCORERS:
        _SCORERS["en"] = rouge_scorer.RougeScorer(["rougeL"], use_stemmer=True)
    return _SCORERS["en"].score(ref, pred)["rougeL"].fmeasure, "rougeL_en"


# =========================================================================== Bangladesh task set (1 Nov 2026)
_BN_RANGE = re.compile(r"[ঀ-৿]")


def has_bengali(s: str) -> bool:
    return bool(_BN_RANGE.search(s or ""))


def strip_fences(s: str) -> str:
    """Remove a surrounding markdown code fence (formatting, not content)."""
    s = (s or "").strip()
    s = re.sub(r"^```[^\n]*\n?", "", s)
    return re.sub(r"\n?```\s*$", "", s).strip()


def _punct_to_space(s: str) -> str:
    return "".join(" " if unicodedata.category(ch).startswith("P") else ch for ch in s)


def ws_tokens(s: str) -> list[str]:
    """Whitespace tokens after NFC (+ ZWJ/ZWNJ removal), lowercasing and punctuation removal (incl. the Bangla
    dari '।'). Identical for English and Bangla, no stemming: the same tokenizer for both languages."""
    s = unicodedata.normalize("NFC", s or "").replace("‍", "").replace("‌", "")
    return _punct_to_space(s.lower()).split()


def _lcs_len(a: list, b: list) -> int:
    if not a or not b:
        return 0
    prev = [0] * (len(b) + 1)
    for x in a:
        cur = [0]
        for j, y in enumerate(b, 1):
            cur.append(prev[j - 1] + 1 if x == y else max(prev[j], cur[j - 1]))
        prev = cur
    return prev[-1]


def rouge_l_ws(pred: str, ref: str) -> float | None:
    """ROUGE-L F1 (beta=1, as rouge_score's fmeasure) over `ws_tokens`. None if the reference has no tokens.
    Uses rouge_score with this tokenizer when installed; otherwise an equivalent offline LCS."""
    rt, pt = ws_tokens(ref), ws_tokens(pred)
    if not rt:
        return None
    try:
        from rouge_score import rouge_scorer

        class _Tok:
            def tokenize(self, text):
                return ws_tokens(text)

        if "ws" not in _SCORERS:
            _SCORERS["ws"] = rouge_scorer.RougeScorer(["rougeL"], tokenizer=_Tok())
        return float(_SCORERS["ws"].score(ref, pred)["rougeL"].fmeasure)
    except (ImportError, TypeError):
        lcs = _lcs_len(pt, rt)
        if lcs == 0:
            return 0.0
        p, r = lcs / len(pt), lcs / len(rt)
        return 2 * p * r / (p + r)


def chrf(hyp: str, ref: str, char_order: int = 6, beta: float = 2.0) -> float | None:
    """Sentence chrF on a 0-100 scale, sacrebleu-compatible definition (chrF2: character n-grams 1..6, word order 0,
    beta=2, whitespace excluded; precision and recall averaged over the n-gram orders, then F-beta). Text is NFC-
    normalised first (an addition to sacrebleu). None if the reference is empty."""
    from collections import Counter

    h = "".join(unicodedata.normalize("NFC", hyp or "").split())
    r = "".join(unicodedata.normalize("NFC", ref or "").split())
    if not r:
        return None
    eps, factor = 1e-16, beta ** 2
    avg_p = avg_r = 0.0
    eff = 0
    for n in range(1, char_order + 1):
        hc = Counter(h[i:i + n] for i in range(len(h) - n + 1))
        rc = Counter(r[i:i + n] for i in range(len(r) - n + 1))
        n_h, n_r = sum(hc.values()), sum(rc.values())
        m = sum((hc & rc).values())
        avg_p += m / n_h if n_h > 0 else eps
        avg_r += m / n_r if n_r > 0 else eps
        eff += 1 if (n_h > 0 and n_r > 0) else 0
    if eff == 0:
        return 0.0
    avg_p, avg_r = avg_p / eff, avg_r / eff
    if avg_p + avg_r == 0:
        return 0.0
    return 100.0 * (1 + factor) * avg_p * avg_r / (factor * avg_p + avg_r)


def kv_tokens(s: str) -> list[str]:
    """Field-value tokens: ws_tokens with Bangla digits mapped to ASCII (so ১২৩ == 123)."""
    return ws_tokens(str(s if s is not None else "").translate(BN_DIGITS))


def token_f1(pred: str, ref: str) -> float | None:
    from collections import Counter

    pt, rt = kv_tokens(pred), kv_tokens(ref)
    if not rt:
        return None
    common = sum((Counter(pt) & Counter(rt)).values())
    if common == 0:
        return 0.0
    p, r = common / len(pt), common / len(rt)
    return 2 * p * r / (p + r)


def exact_match(pred: str, ref: str) -> int | None:
    rt = kv_tokens(ref)
    if not rt:
        return None
    return int(kv_tokens(pred) == rt)


def macro_f1(pred: list, gold: list, labels: list | None = None) -> float | None:
    """Macro-F1 over `labels` (default: the gold label set). Predictions outside it (incl. None = unparseable)
    count as errors for the gold class."""
    labs = list(labels) if labels is not None else sorted({g for g in gold if g is not None}, key=str)
    if not labs:
        return None
    f1s = []
    for c in labs:
        tp = sum(1 for p, g in zip(pred, gold) if p == c and g == c)
        fp = sum(1 for p, g in zip(pred, gold) if p == c and g != c)
        fn = sum(1 for p, g in zip(pred, gold) if g == c and p != c)
        f1s.append(2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else 0.0)
    return float(np.mean(f1s))


def macro_recall(pred: list, gold: list) -> float | None:
    labs = sorted({g for g in gold if g is not None}, key=str)
    if not labs:
        return None
    rec = []
    for c in labs:
        n = sum(1 for g in gold if g == c)
        rec.append(sum(1 for p, g in zip(pred, gold) if g == c and p == c) / n)
    return float(np.mean(rec))


def _norm_label(s) -> str:
    s = unicodedata.normalize("NFC", str(s if s is not None else "")).strip().lower()
    s = re.sub(r"[\s\-]+", "_", s)
    return s.strip("_\"'.:;,`")


def parse_label(content: str, key: str, labels: list[str], synonyms: dict | None = None) -> tuple[str | None, int]:
    """Tolerant label parser -> (label or None, json_valid). JSON `key` first; then any label (or synonym) found in
    the text, longest match first, earliest position wins."""
    syn = {_norm_label(k): v for k, v in (synonyms or {}).items()}
    canon = {_norm_label(l): l for l in labels}
    obj = parse_json(content)
    json_valid = int(isinstance(obj, dict))
    if json_valid and key in obj:
        v = _norm_label(obj[key])
        if v in canon:
            return canon[v], json_valid
        if v in syn:
            return syn[v], json_valid
    text = unicodedata.normalize("NFC", content or "").lower()
    text_us = re.sub(r"[\s\-]+", "_", text)
    best = None
    for form, lab in list(canon.items()) + list(syn.items()):
        for hay in (text_us, text):
            needle = form if hay is text_us else form.replace("_", " ")
            pos = hay.find(needle)
            if pos >= 0 and (best is None or (pos, -len(needle)) < (best[0], -best[1])):
                best = (pos, len(needle), lab)
    return (best[2] if best else None), json_valid


def score_label(content: str, gold: str, key: str, labels: list[str], synonyms: dict | None = None) -> dict:
    pred, jv = parse_label(content, key, labels, synonyms)
    if pred is None:
        return {"score": 0, "parse_fail": 1, "json_valid": jv, "pred_label": None, "gold_label": gold}
    return {"score": int(pred == gold), "parse_fail": 0, "json_valid": jv, "pred_label": pred, "gold_label": gold}


T10_SYNONYMS = {"ইতিবাচক": "positive", "পজিটিভ": "positive", "নেতিবাচক": "negative", "নেগেটিভ": "negative",
                "নিরপেক্ষ": "neutral", "নিউট্রাল": "neutral"}

_BN_LETTERS = "কখগঘ"
_LAT_LETTERS = "ABCD"


def _letter_index(v) -> int | None:
    """Option position 0-3 from a Bangla letter, a Latin letter or a 1-based digit (ASCII or Bangla)."""
    s = unicodedata.normalize("NFC", str(v if v is not None else "")).strip().strip("()[].:\"' ")
    if not s:
        return None
    c = s[0]
    if c in _BN_LETTERS:
        return _BN_LETTERS.index(c)
    if c.upper() in _LAT_LETTERS and (len(s) == 1 or not s[1].isalpha()):
        return _LAT_LETTERS.index(c.upper())
    d = c.translate(BN_DIGITS)
    if d in "1234":
        return int(d) - 1
    return None


def parse_option(content: str) -> tuple[int | None, int]:
    """MCQ option index 0-3 -> (index or None, json_valid). JSON `answer` > `"answer": X` in text > a leading
    option letter > the last standalone Latin letter A-D (as T2)."""
    obj = parse_json(content)
    jv = int(isinstance(obj, dict))
    if jv and "answer" in obj:
        i = _letter_index(obj["answer"])
        if i is not None:
            return i, jv
    s = unicodedata.normalize("NFC", content or "")
    m = re.search(r'(?:"?answer"?|উত্তর)\s*[:=：]?\s*"?\s*\(?([কখগঘ১-৪1-4]|[A-Da-d](?![A-Za-z]))', s, re.I)
    if m:
        return _letter_index(m.group(1)), jv
    m = re.match(r"^\s*\**[\(\[]?([কখগঘ])[\)\]\.:।]?", s)
    if m:
        return _BN_LETTERS.index(m.group(1)), jv
    let = extract_letter(s)
    return (_LAT_LETTERS.index(let), jv) if let else (None, jv)


def score_t11(content: str, gold_letter: str) -> dict:
    """Bar Council MCQ; gold is a Bangla option letter (ক-ঘ)."""
    i, jv = parse_option(content)
    if i is None:
        return {"score": 0, "parse_fail": 1, "json_valid": jv, "pred_label": None, "gold_label": gold_letter}
    pred = _BN_LETTERS[i]
    return {"score": int(pred == gold_letter), "parse_fail": 0, "json_valid": jv, "pred_label": pred,
            "gold_label": gold_letter}


def score_t13(content: str, gold_letter: str) -> dict:
    """INCLUDE MCQ; gold is a Latin letter A-D."""
    i, jv = parse_option(content)
    if i is None:
        return {"score": 0, "parse_fail": 1, "json_valid": jv, "pred_label": None, "gold_label": gold_letter}
    pred = _LAT_LETTERS[i]
    return {"score": int(pred == gold_letter), "parse_fail": 0, "json_valid": jv, "pred_label": pred,
            "gold_label": gold_letter}


def score_t8(content: str, gold_value: str) -> dict:
    """Form key -> value. score = token F1, score2 = exact match (both on kv_tokens). JSON `value` first; if the
    output is not JSON, the whole stripped output is taken as the value (tolerant; json_valid=0)."""
    obj = parse_json(content)
    jv = int(isinstance(obj, dict))
    if jv and "value" in obj:
        v = obj["value"]
        pred = " ".join(map(str, v)) if isinstance(v, list) else ("" if v is None else str(v))
    elif jv:
        pred = ""
    else:
        pred = strip_fences(content).strip("\"'")
    empty_out = not (content or "").strip()
    return {"score": token_f1(pred, gold_value), "score2": exact_match(pred, gold_value),
            "score2_metric": "exact_match", "json_valid": jv, "parse_fail": int(empty_out or (jv and "value" not in obj)),
            "pred_label": None, "gold_label": None}


_TRANSLATION_LABEL = re.compile(r"^\s*(?:translation|english translation|bangla translation|bengali translation|"
                                r"অনুবাদ|বাংলা অনুবাদ|ইংরেজি অনুবাদ)\s*[:：]\s*", re.I)


def clean_translation(content: str) -> str:
    s = strip_fences(content)
    s = _TRANSLATION_LABEL.sub("", s).strip()
    if len(s) >= 2 and s[0] in "\"'“‘" and s[-1] in "\"'”’":
        s = s[1:-1].strip()
    return re.sub(r"\s+", " ", s)


def score_t12(content: str, ref: str) -> dict:
    hyp = clean_translation(content)
    return {"score": chrf(hyp, ref), "parse_fail": int(not hyp)}


def score_ocr(content: str, ref: str) -> dict:
    """t4b / t7: CER over grapheme clusters (score) and WER (score2) on NFC-normalised text, as T4."""
    pred = strip_fences(content)
    cer, wer = cer_wer(pred, ref)
    return {"score": cer, "score2": wer, "score2_metric": "wer", "parse_fail": int(not pred.strip())}


# --------------------------------------------------------------------------- statistics
def bootstrap_ci(values, n_boot: int = 2000, seed: int = 42, stat=np.mean) -> tuple[float, float, float, int]:
    """(point, lo, hi, n) with a percentile bootstrap 95% CI. NaNs are dropped."""
    x = np.asarray([v for v in values if v is not None and v == v], dtype=float)
    n = len(x)
    if n == 0:
        return float("nan"), float("nan"), float("nan"), 0
    point = float(stat(x))
    if n == 1:
        return point, float("nan"), float("nan"), 1
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_boot, n))
    boots = stat(x[idx], axis=1) if stat in (np.mean, np.median) else np.array([stat(x[i]) for i in idx])
    return point, float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5)), n


def precision_recall(pred: list, gold: list) -> tuple[float | None, float | None]:
    tp = sum(1 for p, g in zip(pred, gold) if p == 1 and g == 1)
    fp = sum(1 for p, g in zip(pred, gold) if p == 1 and g == 0)
    fn = sum(1 for p, g in zip(pred, gold) if p in (0, None) and g == 1)
    prec = tp / (tp + fp) if (tp + fp) else None
    rec = tp / (tp + fn) if (tp + fn) else None
    return prec, rec

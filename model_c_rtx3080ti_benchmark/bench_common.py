"""Shared helpers: config, sample caps, paths, raw-log writer, Ollama client.

Physics only. Nothing in this module knows about prices, tariffs, PUE, TTI or FX.
"""
from __future__ import annotations

import base64
import csv
import hashlib
import io
import json
import os
import random
import subprocess
import sys
import time
import uuid
from pathlib import Path

os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
os.environ.setdefault("TRANSFORMERS_VERBOSITY", "error")

import requests
import yaml

ROOT = Path(__file__).resolve().parent
CONFIG_PATH = ROOT / "config.yaml"
CACHE_DIR = ROOT / "hf_slice_cache"
SAMPLE_MANIFEST = CACHE_DIR / "sample_manifest.json"
RESULTS_DIR = ROOT / "results"
RUN_MANIFEST = RESULTS_DIR / "run_manifest.json"

LANG_LABELS = {
    "en": "English",
    "bn": "Bangla",
    "bn_latn": "romanized Bangla (transliterated)",
    "bl": "Banglish (romanized / code-mixed Bangla)",
    "en2bn": "English to Bangla",
    "bn2en": "Bangla to English",
}

RAW_COLUMNS = [
    "run_id", "layer", "phase", "model", "model_digest", "quant", "task", "sector", "language", "sample_id",
    "think", "concurrency", "repeat", "num_ctx", "num_predict",
    "input_chars", "input_words", "prompt_eval_count", "eval_count", "thinking_tokens", "answer_tokens",
    "image_count", "image_w", "image_h", "t_img_est", "t_img_method",
    "load_ms", "ttft_thinking_ms", "ttft_content_ms", "prompt_eval_ms", "eval_ms", "e2e_s",
    "prefill_tps", "decode_tps",
    "energy_j_nvml", "gpu_power_mean_w", "gpu_power_peak_w", "gpu_util_pct", "gpu_temp_c",
    "sm_clock_mhz", "vram_peak_mb", "ollama_gpu_pct", "spill_flag",
    "score", "score_metric", "json_valid", "parse_fail", "status", "error_msg",
    # extras (still physics / scoring only)
    "t_think_method", "subgroup", "telemetry_source", "batch_id", "batch_wall_s", "energy_attribution",
    "t_start_unix", "t_end_unix", "score2", "score2_metric", "pred_label", "gold_label",
    "input_construction", "think_supported",
]
IDLE_COLUMNS = [
    "run_id", "layer", "model", "kind", "concurrency", "seconds", "power_mean_w", "power_peak_w",
    "energy_j_nvml", "gpu_temp_c", "vram_mb", "telemetry_source", "t_start_unix", "t_end_unix",
]
KEY_FIELDS = ("layer", "model", "task", "language", "sample_id", "think", "concurrency", "repeat")


# --------------------------------------------------------------------------- config / caps
def load_config(path: Path = CONFIG_PATH) -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def config_hash(path: Path = CONFIG_PATH) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def clamp(requested: int, cap: int, label: str) -> int:
    """N = min(requested, cap); one warning line when clamped."""
    n = min(int(requested), int(cap))
    if int(requested) > int(cap):
        print(f"[cap] {label}: requested {requested} > cap {cap}; clamped to {n}")
    return n


def task_n(cfg: dict, task: str) -> int:
    """Items per language. A per-dataset `sample_size` overrides the global one; caps always apply."""
    if task == "t2":
        return clamp(cfg["anchor_sample_size"], cfg["anchor_max_sample_size"], "anchor_sample_size")
    d = (cfg.get("datasets") or {}).get(task) or {}
    if d.get("sample_size") is not None:
        return clamp(d["sample_size"], cfg["max_sample_size"], f"datasets.{task}.sample_size")
    return clamp(cfg["sample_size"], cfg["max_sample_size"], "sample_size")


def lang_n(cfg: dict, task: str, lang: str) -> int:
    """Items for one language: task_n, optionally lowered per language by `lang_sample_size` (never raised)."""
    n = task_n(cfg, task)
    d = (cfg.get("datasets") or {}).get(task) or {}
    per = (d.get("lang_sample_size") or {}).get(lang)
    return min(n, int(per)) if per is not None else n


def tokenizer_n(cfg: dict) -> int:
    return clamp(cfg["tokenizer_sample_size"], cfg["tokenizer_max_sample_size"], "tokenizer_sample_size")


def results_dir(smoke: bool = False) -> Path:
    d = RESULTS_DIR / "smoke" if smoke else RESULTS_DIR
    (d / "raw").mkdir(parents=True, exist_ok=True)
    return d


def new_run_id(prefix: str) -> str:
    return f"{prefix}-{time.strftime('%Y%m%dT%H%M%S')}-{uuid.uuid4().hex[:6]}"


def nonce() -> str:
    """Fixed-width nonce placed at the start of L2 prompts to defeat Ollama prefix (KV) caching."""
    return uuid.uuid4().hex[:8]


def say(msg: str) -> None:
    print(msg, flush=True)


# --------------------------------------------------------------------------- resolved models
def load_run_manifest() -> dict:
    if not RUN_MANIFEST.exists():
        sys.exit("results/run_manifest.json missing: run `python verify_env.py` first.")
    return json.loads(RUN_MANIFEST.read_text(encoding="utf-8"))


def append_manifest_run(entry: dict) -> None:
    m = json.loads(RUN_MANIFEST.read_text(encoding="utf-8")) if RUN_MANIFEST.exists() else {}
    m.setdefault("runs", []).append(entry)
    RUN_MANIFEST.write_text(json.dumps(m, indent=2, ensure_ascii=False), encoding="utf-8")


def usable_models(cfg: dict, manifest: dict, only: list[str] | None = None, engine: str = "ollama",
                  require_local: bool = True, report: bool = True) -> list[dict]:
    """Model config entries whose tag resolved ok (and, by default, is pulled), with resolved tag/digest attached.

    `caps_known` is False for models not yet pulled (capabilities unknown -> plans use an upper bound).
    """
    out = []
    resolved = manifest.get("models", {})
    entries = [dict(m) for m in cfg["models"]]
    if resolved.get("moe"):
        entries.append({"key": "moe", "role": "moe", "modality": "text", "think_l3": [False], "think_l2": False,
                        "large": True})
    for m in entries:
        if only and m["key"] not in only:
            continue
        if (m.get("engine") or "ollama") != engine:
            continue
        r = resolved.get(m["key"])
        if not r or r.get("status") != "ok":
            if report:
                say(f"[skip] {m['key']}: {(r or {}).get('status', 'unresolved')} {(r or {}).get('tag', m.get('tag', ''))}")
            continue
        if engine == "ollama" and require_local and not r.get("local"):
            if report:
                say(f"[skip] {m['key']}: tag {r.get('tag')} resolves but is not pulled (run verify_env.py --pull)")
            continue
        m.update({"tag": r["tag"], "digest": r.get("digest", "NA"), "quant": r.get("quant", "NA"),
                  "capabilities": r.get("capabilities", []), "caps_known": bool(r.get("local"))})
        out.append(m)
    return out


def supports_thinking(model: dict) -> bool:
    return "thinking" in (model.get("capabilities") or [])


def think_variants(model: dict, which: str = "think_l3") -> list[bool]:
    v = model.get(which, [False])
    if v == "auto":
        return [False, True] if supports_thinking(model) else [False]
    if v is True:
        return [True] if supports_thinking(model) else []
    if v is False or v is None:
        return []
    return [bool(x) for x in v if (not x) or supports_thinking(model)]


def has_vision(model: dict) -> bool:
    return model.get("modality") in ("vision", "ocr")


# --------------------------------------------------------------------------- raw logs
def _norm(v) -> str:
    if v is None:
        return "NA"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float):
        if v != v:  # NaN
            return "NA"
        return f"{v:.6g}"
    return str(v)


def row_key(r: dict) -> tuple:
    return tuple(_norm(r.get(k)) for k in KEY_FIELDS)


class RawLog:
    """Append-only, resumable writer for results/raw/requests.csv + responses.jsonl + idle.csv."""

    def __init__(self, raw_dir: Path):
        raw_dir.mkdir(parents=True, exist_ok=True)
        self.path = raw_dir / "requests.csv"
        self.resp_path = raw_dir / "responses.jsonl"
        self.idle_path = raw_dir / "idle.csv"
        self.done: set[tuple] = set()
        if self.path.exists():
            with open(self.path, newline="", encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    if r.get("phase") == "measure":
                        self.done.add(row_key(r))

    def is_done(self, **key) -> bool:
        return row_key(key) in self.done

    @staticmethod
    def _append(path: Path, columns: list[str], row: dict) -> None:
        new = not path.exists()
        with open(path, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
            if new:
                w.writeheader()
            w.writerow({c: _norm(row.get(c)) for c in columns})

    def write(self, row: dict, content: str | None = None, thinking: str | None = None) -> None:
        self._append(self.path, RAW_COLUMNS, row)
        if row.get("phase") == "measure":
            self.done.add(row_key(row))
        if content is not None or thinking is not None:
            rec = {k: _norm(row.get(k)) for k in ("run_id", "phase") + KEY_FIELDS}
            rec.update({"content": content or "", "thinking": thinking or ""})
            with open(self.resp_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    def write_idle(self, row: dict) -> None:
        self._append(self.idle_path, IDLE_COLUMNS, row)


# --------------------------------------------------------------------------- images
def load_image_b64(path: str | Path, max_side: int) -> tuple[str, int, int]:
    from PIL import Image

    with Image.open(path) as im:
        im = im.convert("RGB")
        w, h = im.size
        if max(w, h) > max_side:
            s = max_side / max(w, h)
            im = im.resize((max(1, int(w * s)), max(1, int(h * s))))
        w, h = im.size
        buf = io.BytesIO()
        im.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii"), w, h


# --------------------------------------------------------------------------- Ollama client
class Ollama:
    def __init__(self, url: str):
        self.url = url.rstrip("/")

    def _get(self, path, **kw):
        return requests.get(self.url + path, timeout=kw.pop("timeout", 30), **kw)

    def _post(self, path, payload, **kw):
        return requests.post(self.url + path, json=payload, timeout=kw.pop("timeout", 60), **kw)

    def alive(self) -> bool:
        try:
            return self._get("/api/version", timeout=3).ok
        except requests.RequestException:
            return False

    def version(self) -> str:
        try:
            return self._get("/api/version").json().get("version", "NA")
        except requests.RequestException:
            return "NA"

    def tags(self) -> dict:
        try:
            return {m["name"]: m for m in self._get("/api/tags").json().get("models", [])}
        except requests.RequestException:
            return {}

    def show(self, tag: str) -> dict | None:
        try:
            r = self._post("/api/show", {"model": tag})
            return r.json() if r.ok else None
        except requests.RequestException:
            return None

    def ps(self) -> list[dict]:
        try:
            return self._get("/api/ps").json().get("models", [])
        except requests.RequestException:
            return []

    def gpu_split(self, tag: str) -> tuple[float | None, bool | None]:
        """Percentage of the resident model in VRAM (ollama ps), and spill flag (any CPU offload)."""
        for m in self.ps():
            if m.get("name") == tag or m.get("model") == tag:
                size, vram = m.get("size") or 0, m.get("size_vram") or 0
                if size <= 0:
                    return None, None
                pct = 100.0 * vram / size
                return round(pct, 2), pct < 99.5
        return None, None

    def unload(self, tag: str) -> None:
        try:
            self._post("/api/generate", {"model": tag, "keep_alive": 0}, timeout=120)
        except requests.RequestException:
            pass

    def unload_all(self) -> None:
        for m in self.ps():
            self.unload(m.get("name") or m.get("model"))

    def pull(self, tag: str) -> tuple[bool, str]:
        try:
            with requests.post(self.url + "/api/pull", json={"model": tag, "stream": True}, stream=True,
                               timeout=(10, 3600)) as r:
                last = ""
                for line in r.iter_lines():
                    if not line:
                        continue
                    d = json.loads(line)
                    if "error" in d:
                        return False, d["error"]
                    last = d.get("status", last)
                return last == "success", last
        except requests.RequestException as e:
            return False, str(e)[:200]

    def chat(self, tag: str, messages: list[dict], *, think: bool | None, options: dict, fmt=None,
             timeout_s: float = 120, keep_alive: str | int = "30m") -> dict:
        """Streaming /api/chat. Returns content, thinking, TTFTs and Ollama's final counters/timings.

        Thinking is controlled ONLY via the `think` API parameter (never /think tags). `think=None` omits it
        (for models without the thinking capability).
        """
        payload = {"model": tag, "messages": messages, "stream": True, "options": options, "keep_alive": keep_alive}
        if think is not None:
            payload["think"] = bool(think)
        if fmt is not None:
            payload["format"] = fmt
        out = {"content": "", "thinking": "", "ttft_thinking_ms": None, "ttft_content_ms": None,
               "status": "ok", "error_msg": None, "final": {}}
        t0 = time.perf_counter()
        out["t_start_unix"] = time.time()
        deadline = t0 + timeout_s
        content, thinking = [], []
        try:
            with requests.post(self.url + "/api/chat", json=payload, stream=True,
                               timeout=(10, max(5.0, timeout_s))) as r:
                if not r.ok:
                    out["status"] = "error"
                    out["error_msg"] = f"HTTP {r.status_code}: {r.text[:200]}"
                else:
                    for line in r.iter_lines():
                        if time.perf_counter() > deadline:
                            out["status"] = "timeout"
                            break
                        if not line:
                            continue
                        d = json.loads(line)
                        if "error" in d:
                            out["status"], out["error_msg"] = "error", str(d["error"])[:200]
                            break
                        msg = d.get("message") or {}
                        if msg.get("thinking"):
                            if out["ttft_thinking_ms"] is None:
                                out["ttft_thinking_ms"] = (time.perf_counter() - t0) * 1000
                            thinking.append(msg["thinking"])
                        if msg.get("content"):
                            if out["ttft_content_ms"] is None:
                                out["ttft_content_ms"] = (time.perf_counter() - t0) * 1000
                            content.append(msg["content"])
                        if d.get("done"):
                            out["final"] = d
                            break
        except requests.Timeout:
            out["status"] = "timeout"
        except requests.RequestException as e:
            out["status"], out["error_msg"] = "error", str(e)[:200]
        out["e2e_s"] = time.perf_counter() - t0
        out["t_end_unix"] = time.time()
        out["content"], out["thinking"] = "".join(content), "".join(thinking)
        if out["status"] == "timeout":
            out["error_msg"] = f"exceeded {timeout_s}s"
        return out

    def chat_retry(self, *a, max_retries: int = 1, **kw) -> dict:
        res = self.chat(*a, **kw)
        tries = 0
        while res["status"] != "ok" and tries < max_retries:
            tries += 1
            res = self.chat(*a, **kw)
        res["retries"] = tries
        return res


def timing_fields(res: dict) -> dict:
    """Map an Ollama final chunk to raw-log physics columns."""
    f = res.get("final") or {}
    ns = lambda k: (f.get(k) / 1e6) if f.get(k) is not None else None  # noqa: E731
    pe, ev = f.get("prompt_eval_count"), f.get("eval_count")
    pms, ems = ns("prompt_eval_duration"), ns("eval_duration")
    return {
        "prompt_eval_count": pe, "eval_count": ev,
        "load_ms": ns("load_duration"), "prompt_eval_ms": pms, "eval_ms": ems,
        "ttft_thinking_ms": res.get("ttft_thinking_ms"), "ttft_content_ms": res.get("ttft_content_ms"),
        "e2e_s": res.get("e2e_s"),
        "prefill_tps": (pe / (pms / 1000)) if pe and pms else None,
        "decode_tps": (ev / (ems / 1000)) if ev and ems else None,
        "status": res.get("status"), "error_msg": res.get("error_msg"),
        "t_start_unix": res.get("t_start_unix"), "t_end_unix": res.get("t_end_unix"),
    }


def telemetry_fields(w) -> dict:
    return {
        "energy_j_nvml": w.energy_j, "gpu_power_mean_w": w.power_mean_w, "gpu_power_peak_w": w.power_peak_w,
        "gpu_util_pct": w.util_mean, "gpu_temp_c": w.temp_max, "sm_clock_mhz": w.sm_clock_mean,
        "vram_peak_mb": w.vram_peak_mb, "telemetry_source": w.source,
    }


# --------------------------------------------------------------------------- HF tokenizers (local models)
_TOK_CACHE: dict = {}


def hf_tokenizer(repo: str | None):
    """AutoTokenizer for a repo, or None if unavailable (gated / not found / offline)."""
    if not repo:
        return None
    if repo in _TOK_CACHE:
        return _TOK_CACHE[repo]
    tok = None
    try:
        from transformers import AutoTokenizer

        tok = AutoTokenizer.from_pretrained(repo, trust_remote_code=False)
    except Exception as e:  # noqa: BLE001
        say(f"[tokenizer] {repo}: unavailable ({type(e).__name__})")
    _TOK_CACHE[repo] = tok
    return tok


def count_tokens_hf(tok, text: str) -> int | None:
    if tok is None or text is None:
        return None
    return len(tok.encode(text, add_special_tokens=False))


def thinking_token_fields(tok, thinking: str, eval_count) -> dict:
    if not thinking:
        return {"thinking_tokens": 0, "answer_tokens": eval_count, "t_think_method": "no_thinking_text"}
    n = count_tokens_hf(tok, thinking)
    if n is None or eval_count is None:
        return {"thinking_tokens": None, "answer_tokens": None, "t_think_method": "unavailable_no_hf_tokenizer"}
    return {"thinking_tokens": n, "answer_tokens": max(0, eval_count - n), "t_think_method": "hf_tokenizer_on_thinking_text"}


# --------------------------------------------------------------------------- server management
def restart_ollama(url: str, env_overrides: dict, wait_s: int = 60) -> bool:
    """Restart the local Ollama server with extra env (e.g. OLLAMA_NUM_PARALLEL). Windows + POSIX."""
    if os.name == "nt":
        for name in ("ollama app.exe", "ollama.exe"):
            subprocess.run(["taskkill", "/F", "/IM", name], capture_output=True)
    else:
        subprocess.run(["pkill", "-f", "ollama serve"], capture_output=True)
    time.sleep(3)
    env = dict(os.environ)
    env.pop("OLLAMA_NUM_PARALLEL", None)
    env.update({k: str(v) for k, v in env_overrides.items()})
    flags = 0
    if os.name == "nt":
        flags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS
    import shutil

    exe = shutil.which("ollama") or str(Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Ollama" / "ollama.exe")
    subprocess.Popen([exe, "serve"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     creationflags=flags)
    client = Ollama(url)
    t0 = time.time()
    while time.time() - t0 < wait_s:
        if client.alive():
            return True
        time.sleep(1)
    return False


def seeded_rng(cfg: dict, salt: str = "") -> random.Random:
    return random.Random(f"{cfg['seed']}:{salt}")

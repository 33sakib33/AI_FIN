"""One measured request / one model batch, shared by calibrate_energy.py (L2) and run_tasks.py (L3).

Every request: NVML energy delta across the request window + 100 ms sampler, Ollama counters/timings,
streamed TTFT (thinking vs content), `ollama ps` CPU/GPU split. Physics only.
"""
from __future__ import annotations

import statistics
import time

from bench_common import (Ollama, RawLog, count_tokens_hf, hf_tokenizer, load_image_b64, say,
                          supports_thinking, telemetry_fields, thinking_token_fields, timing_fields)
from gpu_telemetry import GpuTelemetry


class BatchStats:
    def __init__(self):
        self.tps, self.tok, self.w, self.err, self.n = [], [], [], 0, 0

    def add(self, row: dict):
        self.n += 1
        if row.get("status") != "ok":
            self.err += 1
            return
        for lst, k in ((self.tps, "decode_tps"), (self.tok, "eval_count"), (self.w, "gpu_power_mean_w")):
            if row.get(k) is not None:
                lst.append(row[k])

    def line(self, label: str) -> str:
        m = lambda x: f"{statistics.fmean(x):.1f}" if x else "NA"  # noqa: E731
        return f"{label} | n={self.n} tps={m(self.tps)} tok={m(self.tok)} W={m(self.w)} err={self.err}"


class Session:
    def __init__(self, cfg: dict, raw: RawLog, run_id: str, layer: str, idle_s: float | None = None):
        self.cfg, self.raw, self.run_id, self.layer = cfg, raw, run_id, layer
        self.client = Ollama(cfg["ollama_url"])
        self.tele = GpuTelemetry(cfg["hardware"]["gpu_index"], cfg["telemetry_interval_ms"])
        self.idle_s = cfg["idle_baseline_s"] if idle_s is None else idle_s
        if self.tele.source != "nvml" or not self.tele.energy_supported:
            say(f"[telemetry] WARNING source={self.tele.source} energy_counter={self.tele.energy_supported}: "
                "energy_j_nvml will be NA")

    # ------------------------------------------------------------------ helpers
    def tokenizer_for(self, model: dict):
        return hf_tokenizer(self.cfg["tokenizer_repos"].get(model["key"]))

    def timeout_for(self, model: dict, think: bool) -> float:
        t = self.cfg["timeouts"]
        return t["large_s"] if (model.get("large") or think) else t["default_s"]

    def idle(self, model_key: str, kind: str, concurrency: int = 1) -> dict:
        w = self.tele.idle_baseline(self.idle_s)
        row = {"run_id": self.run_id, "layer": self.layer, "model": model_key, "kind": kind,
               "concurrency": concurrency, "seconds": w.seconds, "power_mean_w": w.power_mean_w,
               "power_peak_w": w.power_peak_w, "energy_j_nvml": w.energy_j, "gpu_temp_c": w.temp_max,
               "vram_mb": w.vram_peak_mb, "telemetry_source": w.source, "t_start_unix": w.t_start_unix,
               "t_end_unix": w.t_end_unix}
        self.raw.write_idle(row)
        return row

    def begin_model(self, model: dict, num_ctx: int, concurrency: int = 1) -> None:
        """P_idle_base (nothing loaded) -> load + warm-up -> P_idle_loaded."""
        self.client.unload_all()
        time.sleep(2)
        self.idle(model["key"], "P_idle_base", concurrency)
        self.warmup(model, num_ctx, concurrency)
        self.idle(model["key"], "P_idle_loaded", concurrency)

    def warmup(self, model: dict, num_ctx: int, concurrency: int = 1) -> dict:
        row, _ = self.request(model, task="warmup", sector="NA", language="en", sample_id=f"warmup-{time.time():.0f}",
                              think=False, concurrency=concurrency, repeat=0, num_ctx=num_ctx, num_predict=8,
                              text="Reply with the single word: ready.", phase="warmup")
        self.raw.write(row)
        return row

    def end_model(self, model: dict, rest: bool = True) -> None:
        self.client.unload(model["tag"])
        if rest:
            time.sleep(self.cfg["rest_between_batches_s"])

    def messages(self, text: str, images: list[str]) -> tuple[list[dict], dict]:
        msg = {"role": "user", "content": text}
        meta = {"image_count": len(images), "image_w": None, "image_h": None}
        if images:
            enc = []
            for p in images:
                b64, w, h = load_image_b64(p, self.cfg["max_image_side"])
                enc.append(b64)
                meta["image_w"], meta["image_h"] = w, h
            msg["images"] = enc
        return [msg], meta

    # ------------------------------------------------------------------ one request
    def request(self, model: dict, *, task: str, sector: str, language: str, sample_id: str, think: bool,
                concurrency: int, repeat: int, num_ctx: int, num_predict: int, text: str,
                images: list[str] | None = None, fmt=None, phase: str = "measure",
                prebuilt: tuple | None = None, measure: bool = True) -> tuple[dict, dict]:
        images = images or []
        msgs, meta = prebuilt or self.messages(text, images)
        think_param = bool(think) if supports_thinking(model) else None
        opts = {"temperature": 0, "seed": self.cfg["seed"], "num_ctx": num_ctx, "num_predict": num_predict}
        kw = dict(think=think_param, options=opts, fmt=fmt, timeout_s=self.timeout_for(model, think),
                  max_retries=self.cfg["max_retries"])
        if measure:
            with self.tele.measure() as w:
                res = self.client.chat_retry(model["tag"], msgs, **kw)
            tel = telemetry_fields(w)
        else:
            res = self.client.chat_retry(model["tag"], msgs, **kw)
            tel = {}
        gpu_pct, spill = self.client.gpu_split(model["tag"])
        row = {
            "run_id": self.run_id, "layer": self.layer, "phase": phase, "model": model["key"],
            "model_digest": model.get("digest"), "quant": model.get("quant"), "task": task, "sector": sector,
            "language": language, "sample_id": sample_id, "think": bool(think), "concurrency": concurrency,
            "repeat": repeat, "num_ctx": num_ctx, "num_predict": num_predict,
            "input_chars": len(text), "input_words": len(text.split()),
            "ollama_gpu_pct": gpu_pct, "spill_flag": spill, "think_supported": supports_thinking(model),
            "energy_attribution": "per_request_nvml_delta" if measure else None,
        }
        row.update(meta)
        row.update(timing_fields(res))
        row.update(tel)
        if res.get("retries"):
            row["error_msg"] = (row.get("error_msg") or "") + f" retries={res['retries']}"
        row.update(thinking_token_fields(self.tokenizer_for(model) if res.get("thinking") else None,
                                         res.get("thinking"), row.get("eval_count")))
        return row, res


def count_model_tokens(session: Session, model: dict, text: str) -> int | None:
    return count_tokens_hf(session.tokenizer_for(model), text)

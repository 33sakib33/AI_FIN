"""Layer 3 classical OCR baseline: easyocr ['bn','en'] on T4, in its own process (PyTorch, not Ollama).

No token columns (NA). Same NVML energy counter. Cost unit is per page/line (subgroup), not per token.

  python easyocr_baseline.py [--smoke]
"""
from __future__ import annotations

import argparse
import time

import load_public_datasets as lpd
from bench_common import (RawLog, append_manifest_run, load_config, load_run_manifest, new_run_id, results_dir,
                          say, telemetry_fields)
from metrics import cer_wer
from run_tasks import build_items
from session import BatchStats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--idle-s", type=float, default=None, help="smoke only")
    a = ap.parse_args()
    cfg = load_config()
    manifest = load_run_manifest()
    mcfg = next(m for m in cfg["models"] if m.get("engine") == "easyocr")
    if manifest.get("models", {}).get(mcfg["key"], {}).get("status") != "ok":
        raise SystemExit("easyocr not verified ok in run_manifest.json (pip install easyocr, then verify_env.py)")
    rows = lpd.load("t4", cfg)
    if rows is None:
        raise SystemExit("T4 dataset unavailable; see hf_slice_cache/sample_manifest.json")
    items = build_items(cfg, "t4", rows, a.smoke)
    raw = RawLog(results_dir(a.smoke) / "raw")
    run_id = new_run_id("L3-easyocr")
    from gpu_telemetry import GpuTelemetry

    tele = GpuTelemetry(cfg["hardware"]["gpu_index"], cfg["telemetry_interval_ms"])
    idle_s = a.idle_s if (a.smoke and a.idle_s is not None) else cfg["idle_baseline_s"]
    started = time.strftime("%Y-%m-%dT%H:%M:%S")

    def idle(kind):
        w = tele.idle_baseline(idle_s)
        raw.write_idle({"run_id": run_id, "layer": "L3", "model": mcfg["key"], "kind": kind, "concurrency": 1,
                        "seconds": w.seconds, "power_mean_w": w.power_mean_w, "power_peak_w": w.power_peak_w,
                        "energy_j_nvml": w.energy_j, "gpu_temp_c": w.temp_max, "vram_mb": w.vram_peak_mb,
                        "telemetry_source": w.source, "t_start_unix": w.t_start_unix, "t_end_unix": w.t_end_unix})

    idle("P_idle_base")
    import easyocr

    t0 = time.perf_counter()
    reader = easyocr.Reader(mcfg.get("languages", ["bn", "en"]), gpu=True, verbose=False)
    load_ms = (time.perf_counter() - t0) * 1000
    reader.readtext(items[0]["row"]["image_path"], detail=0)  # warm-up (logged below, excluded from fits)
    raw.write({"run_id": run_id, "layer": "L3", "phase": "warmup", "model": mcfg["key"], "task": "warmup",
               "language": "bn", "sample_id": "warmup", "load_ms": load_ms, "status": "ok"})
    idle("P_idle_loaded")
    stats = {}
    for it in items:
        key = dict(layer="L3", model=mcfg["key"], task="t4", language="bn", sample_id=it["sample_id"], think=False,
                   concurrency=1, repeat=0)
        if raw.is_done(**key):
            continue
        from PIL import Image

        with Image.open(it["row"]["image_path"]) as im:
            w_img, h_img = im.size
        status, err, text = "ok", None, ""
        with tele.measure() as w:
            try:
                text = "\n".join(reader.readtext(it["row"]["image_path"], detail=0, paragraph=True))
            except Exception as e:  # noqa: BLE001
                status, err = "error", f"{type(e).__name__}: {str(e)[:150]}"
        row = dict(key, run_id=run_id, phase="measure", model_digest="NA", quant="NA",
                   sector=cfg["datasets"]["t4"]["sector"], subgroup=it["subgroup"], num_ctx="NA", num_predict="NA",
                   prompt_eval_count="NA", eval_count="NA", thinking_tokens="NA", answer_tokens="NA",
                   image_count=1, image_w=w_img, image_h=h_img, e2e_s=w.seconds, status=status, error_msg=err,
                   t_start_unix=w.t_start_unix, t_end_unix=w.t_end_unix,
                   energy_attribution="per_request_nvml_delta (cost unit: per page/line)")
        row.update(telemetry_fields(w))
        if status == "ok":
            cer, wer = cer_wer(text, it["reference"])
            row.update({"score": cer, "score_metric": "cer_grapheme", "score2": wer, "score2_metric": "wer",
                        "parse_fail": 0})
        raw.write(row, content=text)
        stats.setdefault(it["subgroup"], BatchStats()).add(row)
    for g, st in stats.items():
        say(st.line(f"L3 easyocr t4 bn[{g}] think=false"))
    append_manifest_run({"run_id": run_id, "layer": "L3", "model": "easyocr", "smoke": a.smoke, "start": started,
                         "end": time.strftime("%Y-%m-%dT%H:%M:%S"), "telemetry_source": tele.source})


if __name__ == "__main__":
    main()

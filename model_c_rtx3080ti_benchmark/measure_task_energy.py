"""Task energy by batch (Model C): joules per task and PC electricity, measured on this machine.

The NVML energy counter updates every 100 ms and frequent reads lose energy (measured 6 Nov 2026), so per-request readings
are unreliable under about 0.25 s. Here the counter is read only at the two ends of a batch of whole passes over a task's
items, and joules per task = batch joules / requests. Prompts, images, num_ctx and num_predict are those of run_tasks.py.
CPU package energy comes from the Windows "Energy Meter" counter (RAPL), integrated at 1 Hz. RAM, motherboard, fans and
PSU losses are NOT measured here: a wall meter is needed for those.

  python measure_task_energy.py --dry-run                   # cells, queries and run time, nothing is run
  python measure_task_energy.py --tail                      # GPU power after one reply (how long does it stay raised?)
  python measure_task_energy.py --validate                  # batch reading vs per-request reading on the same items
  python measure_task_energy.py --isolated [--window-s 20]  # one task at a time vs paired empty windows
  python measure_task_energy.py [--models a,b] [--tasks t1,t2] [--batches 3] [--min-batch-s 30]

Thinking off only. Appendix tasks t4 and t6 are left out by default. Resumable. Writes only to results/energy_batch/;
never touches results/raw/ or run_manifest.json. The GPU power limit is never changed.
"""
from __future__ import annotations

import argparse
import csv
import ctypes
import math
import random
import statistics
import threading
import time
from ctypes import wintypes

import load_public_datasets as lpd
from bench_common import (RESULTS_DIR, RawLog, load_config, load_run_manifest, new_run_id, restart_ollama, say,
                          seeded_rng, supports_thinking, timing_fields, usable_models)
from prompts import TASK_LANGS, render
from run_tasks import applicable_tasks, build_items
from session import Session

OUT = RESULTS_DIR / "energy_batch"
DEFAULT_TASKS = ["t1", "t2", "t3", "t5", "t4b", "t6b", "t7", "t8", "t9", "t10", "t11", "t12", "t13"]
VALIDATE_CELLS = [("gemma4_e4b", "t10", "bn"), ("lfm3_1p7b", "t9", "en"), ("gemma4_e4b", "t1", "en"),
                  ("qwen3p5_4b", "t5", "en")]
ISOLATED_CELLS = [("gemma4_e4b", "t10", "bn"), ("gemma4_e4b", "t1", "en"), ("gemma4_e4b", "t6b", "en"),
                  ("qwen3p5_4b", "t12", "en2bn")]
SETTLE_S = 30


# --------------------------------------------------------------------------- CPU package power (Windows PDH)
class _PdhValue(ctypes.Structure):
    _fields_ = [("status", wintypes.DWORD), ("value", ctypes.c_double)]


class CpuPower:
    """Integrates the RAPL package counter (reported in mW) at 1 Hz in a thread. joules() is None if unavailable."""
    PATH = r"\Energy Meter(RAPL_Package0_PKG)\Power"

    def __init__(self):
        self.total_j, self.last_w, self.ok = 0.0, None, False
        self.lock, self.stop = threading.Lock(), threading.Event()
        try:
            self.pdh = ctypes.windll.pdh
            self.query, self.counter = ctypes.c_void_p(), ctypes.c_void_p()
            if self.pdh.PdhOpenQueryW(None, None, ctypes.byref(self.query)) != 0:
                return
            if self.pdh.PdhAddEnglishCounterW(self.query, self.PATH, None, ctypes.byref(self.counter)) != 0:
                return
            self.pdh.PdhCollectQueryData(self.query)
            self.ok = True
        except (OSError, AttributeError):
            return
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()

    def _read_w(self):
        v = _PdhValue()
        if self.pdh.PdhCollectQueryData(self.query) != 0:
            return None
        if self.pdh.PdhGetFormattedCounterValue(self.counter, 0x200, None, ctypes.byref(v)) != 0:
            return None
        return v.value / 1000.0

    def _loop(self):
        t = time.perf_counter()
        while not self.stop.wait(1.0):
            w = self._read_w()
            now = time.perf_counter()
            if w is not None:
                with self.lock:
                    self.total_j += w * (now - t)
                    self.last_w = w
            t = now

    def joules(self):
        if not self.ok:
            return None
        with self.lock:
            return self.total_j


# --------------------------------------------------------------------------- helpers
def append(path, row: dict) -> None:
    new = not path.exists()
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(row))
        if new:
            w.writeheader()
        w.writerow(row)


def read_rows(path) -> list[dict]:
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def delta(a, b):
    return None if a is None or b is None else b - a


def prepare(s: Session, cfg: dict, data: dict, m: dict, task: str, lang: str) -> dict:
    """The task's items for one model and language, built as run_tasks.py builds them (thinking off)."""
    if task not in data:
        data[task] = lpd.load(task, cfg)
    if not data[task]:
        return {}
    dcfg = cfg["datasets"][task]
    items = []
    for it in build_items(cfg, task, data[task], False, False):
        if it["language"] != lang:
            continue
        p = render(task, lang, it["row"], m)
        msgs, _ = s.messages(p["text"], p["images"])
        items.append({"sample_id": it["sample_id"], "msgs": msgs, "fmt": p["format"]})
    return {"items": items, "num_ctx": dcfg["num_ctx"], "num_predict": dcfg["num_predict"], "task": task, "language": lang}


def ask(s: Session, m: dict, cell: dict, item: dict) -> dict:
    opts = {"temperature": 0, "seed": s.cfg["seed"], "num_ctx": cell["num_ctx"], "num_predict": cell["num_predict"]}
    return s.client.chat_retry(m["tag"], item["msgs"], think=False if supports_thinking(m) else None, options=opts,
                               fmt=item["fmt"], timeout_s=s.timeout_for(m, False), max_retries=s.cfg["max_retries"])


def passes(items: list[dict], rng: random.Random):
    """Endless shuffled passes; an item never follows itself, so Ollama cannot reuse the whole previous prompt."""
    last = None
    n = 0
    while True:
        order = list(items)
        rng.shuffle(order)
        if last is not None and len(order) > 1 and order[0] is last:
            order[0], order[-1] = order[-1], order[0]
        for it in order:
            last = it
            yield it, n
        n += 1


def window_fields(w, cpu_j) -> dict:
    return {"seconds": w.seconds, "gpu_j": w.energy_j, "cpu_j": cpu_j, "gpu_w_sampled": w.power_mean_w,
            "gpu_w_peak": w.power_peak_w, "gpu_util": w.util_mean, "gpu_temp_max": w.temp_max,
            "sm_clock": w.sm_clock_mean, "vram_mb": w.vram_peak_mb, "t_start_unix": w.t_start_unix,
            "t_end_unix": w.t_end_unix}


def idle_window(s: Session, cpu: CpuPower, run_id: str, kind: str, model: str, seconds: float, settle: float = SETTLE_S) -> dict:
    time.sleep(settle)
    c0 = cpu.joules()
    w = s.tele.idle_baseline(seconds)
    row = {"run_id": run_id, "kind": kind, "model": model, "settle_s": settle} | window_fields(w, delta(c0, cpu.joules()))
    append(OUT / "idle.csv", row)
    say(f"[idle] {kind} {model}: GPU {w.energy_j / w.seconds:.1f} W, CPU {(row['cpu_j'] or 0) / w.seconds:.1f} W, {w.seconds:.0f} s")
    return row


def run_batch(s: Session, cpu: CpuPower, m: dict, cell: dict, min_s: float, rng: random.Random, read_each: bool = False):
    """Whole passes until at least min_s. read_each=True reads the counter around every request, as the L3 run did."""
    order = passes(cell["items"], rng)
    primer, _ = next(order)
    ask(s, m, cell, primer)  # outside the window: model and clocks in their working state
    rows, per_req_j = [], 0.0
    n_items = len(cell["items"])
    c0 = cpu.joules()
    with s.tele.measure() as w:
        t0 = time.perf_counter()
        while True:
            it, p = next(order)
            if read_each:
                with s.tele.measure() as wr:
                    res = ask(s, m, cell, it)
                per_req_j += wr.energy_j or 0.0
                s.client.gpu_split(m["tag"])  # the gap between L3 windows held this call
            else:
                res = ask(s, m, cell, it)
            rows.append({"pass": p, "sample_id": it["sample_id"]} | timing_fields(res) | {"retries": res.get("retries")})
            if len(rows) % n_items == 0 and time.perf_counter() - t0 >= min_s:
                break
    return w, delta(c0, cpu.joules()), rows, per_req_j


def summarise(rows: list[dict]) -> dict:
    ok = [r for r in rows if r["status"] == "ok"]
    tot = lambda k: sum(r[k] or 0 for r in ok)  # noqa: E731
    return {"n_requests": len(rows), "n_errors": len(rows) - len(ok), "t_in_sum": tot("prompt_eval_count"),
            "t_out_sum": tot("eval_count"), "active_s_sum": (tot("prompt_eval_ms") + tot("eval_ms")) / 1000,
            "e2e_s_sum": tot("e2e_s")}


def model_by_key(models: list[dict], key: str) -> dict:
    return next(m for m in models if m["key"] == key)


def session_for(s: Session, m: dict, cell: dict) -> None:
    s.client.unload_all()
    time.sleep(2)
    ask(s, m, cell, cell["items"][0])


# --------------------------------------------------------------------------- modes
def run_tail(s: Session, cfg: dict, models: list[dict], data: dict, run_id: str, reps: int = 3, pre: float = 15, post: float = 60):
    m = model_by_key(models, "gemma4_e4b")
    cell = prepare(s, cfg, data, m, "t10", "bn")
    session_for(s, m, cell)
    for r in range(reps):
        time.sleep(SETTLE_S)
        trace = []

        def log(until, phase, t0):
            while time.perf_counter() - t0 < until:
                x = s.tele.sample()
                if x:
                    trace.append({"run_id": run_id, "rep": r, "phase": phase, "t": time.perf_counter() - t0, "power_w": x["power_w"],
                                  "util": x["util"], "sm_clock": x["sm_clock"]})
                time.sleep(0.1)
        t0 = time.perf_counter()
        log(pre, "before", t0)
        base = statistics.fmean(x["power_w"] for x in trace)
        res = ask(s, m, cell, cell["items"][r % len(cell["items"])])
        t1 = time.perf_counter()
        log(pre + (t1 - t0 - pre) + post, "after", t0)
        for x in trace:
            append(OUT / "tail_trace.csv", x)
        after = [x for x in trace if x["phase"] == "after"]
        settled = next((x["t"] - (t1 - t0) for i, x in enumerate(after) if all(y["power_w"] <= base + 3 for y in after[i:])), None)
        ex = lambda a, b: sum((x["power_w"] - base) * 0.1 for x in after if a <= x["t"] - (t1 - t0) < b)  # noqa: E731
        say(f"[tail] rep {r}: request {timing_fields(res)['e2e_s']:.2f} s, before {base:.1f} W, peak after {max(x['power_w'] for x in after):.1f} W, "
            f"back within 3 W after {settled if settled is None else round(settled, 1)} s, "
            f"excess J in 0-5 s {ex(0, 5):.0f}, 5-20 s {ex(5, 20):.0f}, 20-60 s {ex(20, 60):.0f}")


def run_validate(s: Session, cpu: CpuPower, cfg: dict, models: list[dict], data: dict, run_id: str, min_s: float, reps: int = 3):
    rng = seeded_rng(cfg, "energy-validate")
    for key, task, lang in VALIDATE_CELLS:
        m = model_by_key(models, key)
        cell = prepare(s, cfg, data, m, task, lang)
        session_for(s, m, cell)
        out = {"batch": [], "per_request": []}
        for r in range(reps):
            for mode in ("batch", "per_request") if r % 2 == 0 else ("per_request", "batch"):
                w, c, rows, per = run_batch(s, cpu, m, cell, min_s, rng, read_each=mode == "per_request")
                j = per if mode == "per_request" else w.energy_j
                sm = summarise(rows)
                out[mode].append(j / sm["n_requests"])
                append(OUT / "validate.csv", {"run_id": run_id, "model": key, "task": task, "language": lang, "rep": r, "mode": mode,
                                              "j_per_task": j / sm["n_requests"], "batch_counter_j": w.energy_j,
                                              "per_request_sum_j": per or None} | sm | window_fields(w, c))
        a, b = statistics.fmean(out["batch"]), statistics.fmean(out["per_request"])
        say(f"[validate] {key} {task} {lang}: batch {a:.1f} J/task, per-request {b:.1f} J/task, per-request/batch {b / a:.3f}; "
            f"batch runs {[round(x, 1) for x in out['batch']]}")


def run_isolated(s: Session, cpu: CpuPower, cfg: dict, models: list[dict], data: dict, run_id: str, window_s: float, pairs: int):
    """Windows in A-B-B-A order, each window_s long: A = one request at its start, B = nothing. Paired differences remove drift."""
    done = {(r["model"], r["task"], r["language"]) for r in read_rows(OUT / "isolated.csv")}
    for key, task, lang in ISOLATED_CELLS:
        if (key, task, lang) in done:
            continue
        m = model_by_key(models, key)
        cell = prepare(s, cfg, data, m, task, lang)
        session_for(s, m, cell)
        time.sleep(SETTLE_S)
        rng = seeded_rng(cfg, f"energy-isolated-{key}-{task}-{lang}")
        order = passes(cell["items"], rng)
        seq = ["task", "empty", "empty", "task"] * math.ceil(pairs / 2)
        res_gpu, res_cpu = {"task": [], "empty": []}, {"task": [], "empty": []}
        for i, kind in enumerate(seq):
            c0 = cpu.joules()
            with s.tele.measure() as w:
                t0 = time.perf_counter()
                row = {}
                if kind == "task":
                    it, _ = next(order)
                    row = timing_fields(ask(s, m, cell, it))
                time.sleep(max(0.0, window_s - (time.perf_counter() - t0)))
            c = delta(c0, cpu.joules())
            res_gpu[kind].append(w.energy_j)
            res_cpu[kind].append(c or 0.0)
            append(OUT / "isolated.csv", {"run_id": run_id, "model": key, "task": task, "language": lang, "i": i, "kind": kind,
                                          "e2e_s": row.get("e2e_s"), "status": row.get("status")} | window_fields(w, c))
        g = statistics.fmean(res_gpu["task"]) - statistics.fmean(res_gpu["empty"])
        h = statistics.fmean(res_cpu["task"]) - statistics.fmean(res_cpu["empty"])
        say(f"[isolated] {key} {task} {lang}: GPU +{g:.0f} J per task, CPU +{h:.0f} J per task (window {window_s:.0f} s, {len(seq)} windows)")


def all_cells(cfg: dict, m: dict, tasks: list[str]) -> list[tuple]:
    return [(t, lang) for t in applicable_tasks(cfg, m) if t in tasks for lang in TASK_LANGS[t]]


def run_full(s: Session, cpu: CpuPower, cfg: dict, models: list[dict], tasks: list[str], data: dict, run_id: str, a) -> None:
    done = {(int(r["round"]), r["model"], r["task"], r["language"]) for r in read_rows(OUT / "batches.csv")}
    rng = seeded_rng(cfg, "energy-batch-order")
    s.client.unload_all()
    if not read_rows(OUT / "idle.csv") or not any(r["kind"] == "pc_on_start" for r in read_rows(OUT / "idle.csv")):
        idle_window(s, cpu, run_id, "pc_on_start", "none", a.pc_idle_s)
    for rnd in range(a.batches):
        order = list(models)
        rng.shuffle(order)
        for m in order:
            cells = all_cells(cfg, m, tasks)
            rng.shuffle(cells)
            cells.sort(key=lambda c: cfg["datasets"][c[0]]["num_ctx"])  # fewer reloads inside a session
            todo = [c for c in cells if (rnd, m["key"], c[0], c[1]) not in done]
            if not todo:
                continue
            s.client.unload_all()
            idle_window(s, cpu, run_id, "no_model", m["key"], a.idle_s)
            cur_ctx = None
            for task, lang in todo:
                cell = prepare(s, cfg, data, m, task, lang)
                if not cell or not cell["items"]:
                    say(f"[batch] {m['key']} {task} {lang}: no items, skipped")
                    continue
                if cell["num_ctx"] != cur_ctx:
                    ask(s, m, cell, cell["items"][0])  # num_ctx change reloads the model
                    if cur_ctx is None:
                        idle_window(s, cpu, run_id, "model_loaded", m["key"], a.idle_s)
                    cur_ctx = cell["num_ctx"]
                w, c, rows, _ = run_batch(s, cpu, m, cell, a.min_batch_s, rng)
                gpu_pct, spill = s.client.gpu_split(m["tag"])
                sm = summarise(rows)
                append(OUT / "batches.csv", {"run_id": run_id, "round": rnd, "model": m["key"], "task": task, "language": lang,
                                             "n_items": len(cell["items"]), "gpu_pct": gpu_pct, "spill": spill} | sm | window_fields(w, c))
                for r in rows:
                    append(OUT / "requests.csv", {"round": rnd, "model": m["key"], "task": task, "language": lang} |
                           {k: r.get(k) for k in ("pass", "sample_id", "status", "prompt_eval_count", "eval_count", "prompt_eval_ms",
                                                  "eval_ms", "e2e_s", "retries", "t_start_unix", "t_end_unix")})
                say(f"[batch] r{rnd} {m['key']} {task} {lang}: {w.energy_j / sm['n_requests']:.1f} J/task GPU, "
                    f"{(c or 0) / sm['n_requests']:.1f} J/task CPU, {w.seconds / sm['n_requests']:.3f} s/task, "
                    f"n={sm['n_requests']} err={sm['n_errors']} {w.energy_j / w.seconds:.0f} W")
            s.client.unload(m["tag"])
    s.client.unload_all()
    idle_window(s, cpu, run_id, "pc_on_end", "none", a.pc_idle_s)


def dry_run(cfg: dict, models: list[dict], tasks: list[str], a) -> None:
    import pandas as pd

    req = pd.read_csv(RESULTS_DIR / "raw" / "requests.csv", low_memory=False)
    req = req[(req.phase == "measure") & (req.status == "ok") & (req.concurrency == 1) & (req.layer == "L3")
              & (req.think.astype(str).str.lower() == "false")]
    post = req.run_id.str.contains("L3-20261101")
    total_s, total_q, n_cells = 0.0, 0, 0
    data: dict = {}
    for m in models:
        for task, lang in all_cells(cfg, m, tasks):
            data.setdefault(task, lpd.load(task, cfg))
            n = sum(1 for it in build_items(cfg, task, data[task] or [], False, False) if it["language"] == lang)
            g = req[(req.model == m["key"]) & (req.task == task) & (req.language == lang)]
            gp = g[post.loc[g.index]]
            sec = gp.e2e_s.mean() if len(gp) else (g.e2e_s.mean() - 2.05 if len(g) else 3.0)
            pass_s = max(n * max(sec, 0.05), 0.1)
            k = max(1, math.ceil(a.min_batch_s / pass_s))
            total_s += k * pass_s * a.batches
            total_q += k * n * a.batches
            n_cells += 1
    overhead = a.batches * len(models) * (2 * (a.idle_s + SETTLE_S) + 20) + 2 * (a.pc_idle_s + SETTLE_S)
    say(f"[dry-run] {n_cells} cells x {a.batches} batches, about {total_q} requests; batches {total_s / 3600:.1f} h + "
        f"idle/reloads {overhead / 3600:.1f} h = about {(total_s + overhead) / 3600:.1f} h")


def main() -> None:
    global OUT
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--tail", action="store_true")
    ap.add_argument("--validate", action="store_true")
    ap.add_argument("--isolated", action="store_true")
    ap.add_argument("--models", default="")
    ap.add_argument("--tasks", default=",".join(DEFAULT_TASKS))
    ap.add_argument("--batches", type=int, default=3)
    ap.add_argument("--min-batch-s", type=float, default=30)
    ap.add_argument("--idle-s", type=float, default=60)
    ap.add_argument("--pc-idle-s", type=float, default=300)
    ap.add_argument("--window-s", type=float, default=20)
    ap.add_argument("--pairs", type=int, default=10)
    ap.add_argument("--out", default=OUT.name, help="folder under results/")
    a = ap.parse_args()
    OUT = RESULTS_DIR / a.out
    cfg = load_config()
    manifest = load_run_manifest()
    only = [x for x in a.models.split(",") if x] or None
    models = usable_models(cfg, manifest, only)
    tasks = [t for t in a.tasks.split(",") if t]
    if a.dry_run:
        dry_run(cfg, models, tasks, a)
        return
    OUT.mkdir(parents=True, exist_ok=True)
    run_id = new_run_id("E")
    s = Session(cfg, RawLog(OUT / "raw"), run_id, "E")
    if not s.client.alive() and not restart_ollama(cfg["ollama_url"], {}):
        raise SystemExit("could not start the Ollama server")
    if s.tele.source != "nvml" or not s.tele.energy_supported:
        raise SystemExit("NVML energy counter unavailable: nothing to measure")
    cpu = CpuPower()
    say(f"[energy] run {run_id}; CPU package counter {'on' if cpu.ok else 'UNAVAILABLE'}")
    data: dict = {}
    if a.tail:
        run_tail(s, cfg, models, data, run_id)
    elif a.validate:
        run_validate(s, cpu, cfg, models, data, run_id, min(a.min_batch_s, 20))
    elif a.isolated:
        run_isolated(s, cpu, cfg, models, data, run_id, a.window_s, a.pairs)
    else:
        run_full(s, cpu, cfg, models, tasks, data, run_id, a)
    say("[energy] done")


if __name__ == "__main__":
    main()

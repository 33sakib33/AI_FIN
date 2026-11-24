"""Layer 2: energy & throughput calibration (Section 7) -- the Model C cost source.

Parts (default: length,thinking,vl,context; concurrency runs separately because it needs a server restart):
  length      T_in {256,1200,4096} x T_out {64,400} x {en,bn}; 3 repeats, 5 for the headline cell
  thinking    headline cell with think=true for thinking-capable models (thinking tokens recorded separately)
  vl          T_img by subtraction (no image vs two fixed resolutions), fresh model load per request (no KV reuse)
  context     num_ctx = T in {2048, 8192, 32768}, T_out=64; stop at the first context that spills to CPU
  concurrency k in {1,4,8} parallel requests at the headline cell; requires OLLAMA_NUM_PARALLEL=k

  python calibrate_energy.py [--parts length,thinking,vl,context] [--models a,b] [--smoke]
  python calibrate_energy.py --parts concurrency --manage-ollama      # restarts `ollama serve` per k
  python calibrate_energy.py --parts concurrency --k 4                # you restarted the server with k=4

Prompts are built from the cached T3 (XL-Sum) sample, truncated with the model's own HF tokenizer to T_in
(fallback: chars/token ratio probed through Ollama, logged as input_construction). A fixed-width nonce at
the start of every prompt prevents prefix-cache reuse. Fits always use actual prompt_eval_count/eval_count.
"""
from __future__ import annotations

import argparse
import itertools
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import load_public_datasets as lpd
from bench_common import (CACHE_DIR, RawLog, append_manifest_run, load_config, load_run_manifest, new_run_id,
                          nonce, restart_ollama, results_dir, say, seeded_rng, telemetry_fields, think_variants,
                          usable_models)
from prompts import L2_TEMPLATE
from session import BatchStats, Session

DEFAULT_PARTS = ["length", "thinking", "vl", "context"]


# --------------------------------------------------------------------------- plan
def _thinks_l2(m: dict) -> bool:
    if not m.get("caps_known", True):
        return m.get("think_l2") not in (False, None, [False])  # capabilities unknown (not pulled): upper bound
    return True in think_variants(m, "think_l2")


def plan_l2(cfg: dict, models: list[dict], parts: list[str], smoke: bool = False, ks: list[int] | None = None) -> list[dict]:
    c = cfg["calibration"]
    plan = []
    text_models = [m for m in models if m.get("modality") in ("text", "vision")]
    if smoke:
        for m in text_models[:1]:
            plan.append({"layer": "L2", "part": "length", "model": m["key"], "task": "L2_len_in1200_out400",
                         "language": "bn", "n": 1, "repeats": 1, "concurrency": 1, "think": False})
        return plan
    hl = c["headline"]
    for m in models:
        if "length" in parts and m in text_models:
            for t_in, t_out in itertools.product(c["t_in"], c["t_out"]):
                head = (t_in, t_out) == (hl["t_in"], hl["t_out"])
                for lang in c["languages"]:
                    plan.append({"layer": "L2", "part": "length", "model": m["key"],
                                 "task": f"L2_len_in{t_in}_out{t_out}", "language": lang, "n": 1,
                                 "repeats": hl["repeats"] if head else c["repeats"], "concurrency": 1, "think": False})
        if "thinking" in parts and m in text_models and _thinks_l2(m):
            for lang in c["thinking"]["languages"]:
                plan.append({"layer": "L2", "part": "thinking", "model": m["key"],
                             "task": f"L2_think_in{hl['t_in']}_out{hl['t_out']}", "language": lang, "n": 1,
                             "repeats": c["thinking"]["repeats"], "concurrency": 1, "think": True})
        if "vl" in parts and m.get("modality") in ("vision", "ocr"):
            plan.append({"layer": "L2", "part": "vl", "model": m["key"], "task": "L2_vl_img", "language": "en",
                         "n": 1 + len(c["vl_image"]["resolutions"]), "repeats": 1, "concurrency": 1, "think": False})
        if "context" in parts and m["key"] in c["context_sweep"]["models"]:
            for ctx in c["context_sweep"]["contexts"]:
                for lang in c["context_sweep"]["languages"]:
                    plan.append({"layer": "L2", "part": "context", "model": m["key"], "task": f"L2_ctx{ctx}",
                                 "language": lang, "n": 1, "repeats": c["context_sweep"]["repeats"],
                                 "concurrency": 1, "think": False})
        if "concurrency" in parts and m["key"] in c["concurrency_sweep"]["models"]:
            for k in ks or c["concurrency_sweep"]["k"]:
                for lang in c["concurrency_sweep"]["languages"]:
                    plan.append({"layer": "L2", "part": "concurrency", "model": m["key"],
                                 "task": f"L2_conc_in{hl['t_in']}_out{hl['t_out']}", "language": lang, "n": k,
                                 "repeats": c["concurrency_sweep"]["repeats"], "concurrency": k, "think": False})
    return plan


# --------------------------------------------------------------------------- prompt construction
class PromptBuilder:
    def __init__(self, cfg: dict, session: Session):
        rows = lpd.load("t3", cfg)
        if not rows:
            raise SystemExit("L2 needs the cached T3 (XL-Sum) sample; it is missing/skipped.")
        self.articles = {lang: [r["text"] for r in rows if r["language"] == lang] for lang in ("en", "bn")}
        self.session = session
        self._ratio: dict = {}

    def _concat(self, lang: str, offset: int, min_chars: int) -> str:
        arts = self.articles[lang]
        parts, n, i = [], 0, offset
        while n < min_chars:  # cyclic concatenation of already-sampled rows only
            a = arts[i % len(arts)]
            parts.append(a)
            n += len(a)
            i += 1
        return "\n\n".join(parts)

    def content(self, model: dict, lang: str, t_in: int, offset: int) -> tuple[str, str]:
        tok = self.session.tokenizer_for(model)
        if tok is not None:
            text = self._concat(lang, offset, t_in * 6)
            ids = tok.encode(text, add_special_tokens=False)
            while len(ids) < t_in:
                text = self._concat(lang, offset, len(text) * 2)
                ids = tok.encode(text, add_special_tokens=False)
            return tok.decode(ids[:t_in], skip_special_tokens=True), "hf_tokenizer_truncation"
        ratio = self._probe_ratio(model, lang)
        if ratio is None:
            return self._concat(lang, offset, t_in * 3)[: t_in * 3], "fixed_3_chars_per_token_unverified"
        return self._concat(lang, offset, int(t_in * ratio) + 1)[: int(t_in * ratio)], "ollama_probe_chars_per_token"

    def _probe_ratio(self, model: dict, lang: str) -> float | None:
        key = (model["key"], lang)
        if key in self._ratio:
            return self._ratio[key]
        s = self.session
        sample = self._concat(lang, 0, 4000)[:4000]
        counts = []
        for txt in ("", sample):
            row, _ = s.request(model, task="probe", sector="NA", language=lang, sample_id=f"probe-{len(txt)}",
                               think=False, concurrency=1, repeat=0, num_ctx=self.session.cfg["calibration"]["length_num_ctx"],
                               num_predict=1, text=L2_TEMPLATE.format(nonce=nonce(), text=txt), phase="probe",
                               measure=False)
            s.raw.write(row)
            counts.append(row.get("prompt_eval_count"))
        if None in counts or counts[1] <= counts[0]:
            self._ratio[key] = None
        else:
            self._ratio[key] = len(sample) / (counts[1] - counts[0])
        return self._ratio[key]

    def prompt(self, model: dict, lang: str, t_in: int, offset: int) -> tuple[str, str]:
        body, how = self.content(model, lang, t_in, offset)
        return L2_TEMPLATE.format(nonce=nonce(), text=body), how


# --------------------------------------------------------------------------- parts
def _measure(s: Session, pb: PromptBuilder, m: dict, *, task, lang, t_in, t_out, num_ctx, repeat, offset,
             think=False, num_predict=None, stats: BatchStats, sample_id=None):
    sid = sample_id or f"{task}_{lang}"
    if s.raw.is_done(layer="L2", model=m["key"], task=task, language=lang, sample_id=sid, think=think,
                     concurrency=1, repeat=repeat):
        return None
    text, how = pb.prompt(m, lang, t_in, offset)
    row, res = s.request(m, task=task, sector="calibration", language=lang, sample_id=sid, think=think,
                         concurrency=1, repeat=repeat, num_ctx=num_ctx, num_predict=num_predict or t_out, text=text)
    row["input_construction"] = how
    s.raw.write(row, content=res.get("content"), thinking=res.get("thinking"))
    stats.add(row)
    return row


def run_length_and_thinking(s: Session, pb: PromptBuilder, m: dict, parts: list[str], smoke: bool):
    c = s.cfg["calibration"]
    num_ctx = c["length_num_ctx"]
    hl = c["headline"]
    jobs = []
    if smoke:
        jobs.append(("L2_len_in1200_out400", "bn", 1200, 400, 0, False, None))
    else:
        if "length" in parts:
            for t_in, t_out in itertools.product(c["t_in"], c["t_out"]):
                reps = hl["repeats"] if (t_in, t_out) == (hl["t_in"], hl["t_out"]) else c["repeats"]
                for lang in c["languages"]:
                    for r in range(reps):
                        jobs.append((f"L2_len_in{t_in}_out{t_out}", lang, t_in, t_out, r, False, None))
    think_jobs = []
    if not smoke and "thinking" in parts and True in think_variants(m, "think_l2"):
        for lang in c["thinking"]["languages"]:
            for r in range(c["thinking"]["repeats"]):
                think_jobs.append((f"L2_think_in{hl['t_in']}_out{hl['t_out']}", lang, hl["t_in"], hl["t_out"], r,
                                   True, c["thinking"]["num_predict"]))
    rng = seeded_rng(s.cfg, f"L2-{m['key']}")
    rng.shuffle(jobs)  # interleave cells and languages
    rng.shuffle(think_jobs)
    stats: dict = {}
    # thinking runs need a larger num_ctx (reload), so they run as a separate block after the length grid
    for block, ctx in ((jobs, num_ctx), (think_jobs, c["thinking"]["num_ctx"])):
        if not block:
            continue
        if ctx != num_ctx:
            s.warmup(m, ctx)
        for i, (task, lang, t_in, t_out, r, think, npred) in enumerate(block):
            st = stats.setdefault((task, lang, think), BatchStats())
            _measure(s, pb, m, task=task, lang=lang, t_in=t_in, t_out=t_out, num_ctx=ctx, repeat=r, offset=i,
                     think=think, num_predict=npred, stats=st)
    for (task, lang, think), st in sorted(stats.items()):
        if st.n:
            say(st.line(f"L2 {m['key']} {task} {lang} think={think}"))


def _vl_images(cfg: dict) -> list[Path]:
    from PIL import Image

    src = None
    for purpose in ("t5", "t4"):
        rows = lpd.load(purpose, cfg)
        if rows:
            src = Path(lpd.CACHE_DIR.parent / rows[0]["image_path"])
            break
    out_dir = CACHE_DIR / "l2_vl"
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for w, h in cfg["calibration"]["vl_image"]["resolutions"]:
        p = out_dir / f"fixed_{w}x{h}.png"
        if not p.exists():
            if src:
                Image.open(src).convert("RGB").resize((w, h)).save(p)
            else:  # deterministic synthetic image if no cached image exists
                im = Image.new("RGB", (w, h))
                im.putdata([((x * 255) // w, (y * 255) // h, 128) for y in range(h) for x in range(w)])
                im.save(p)
        paths.append(p)
    return paths


def run_vl(s: Session, m: dict):
    c = s.cfg["calibration"]["vl_image"]
    task = "L2_vl_img"
    if s.raw.is_done(layer="L2", model=m["key"], task=task, language="en", sample_id="noimg", think=False,
                     concurrency=1, repeat=0):
        return
    num_ctx = s.cfg["calibration"]["length_num_ctx"]
    base_pe = None
    for img in [None] + _vl_images(s.cfg):
        s.client.unload(m["tag"])  # fresh load each time: no KV/prefix reuse can shrink prompt_eval_count
        time.sleep(2)
        sid = "noimg" if img is None else img.stem
        row, res = s.request(m, task=task, sector="calibration", language="en", sample_id=sid, think=False,
                             concurrency=1, repeat=0, num_ctx=num_ctx, num_predict=c["num_predict"], text=c["prompt"],
                             images=[str(img)] if img else [])
        row["t_img_method"] = "subtraction(prompt_eval_count with image - without), fresh load per request, once per model"
        if img is None:
            base_pe = row.get("prompt_eval_count")
        elif base_pe is not None and row.get("prompt_eval_count") is not None:
            row["t_img_est"] = row["prompt_eval_count"] - base_pe
        s.raw.write(row, content=res.get("content"))
        say(f"L2 {m['key']} vl {sid} | prompt_eval={row.get('prompt_eval_count')} t_img={row.get('t_img_est')} "
            f"status={row['status']}")
    s.client.unload(m["tag"])


def run_context(s: Session, pb: PromptBuilder, m: dict):
    c = s.cfg["calibration"]["context_sweep"]
    for ctx in c["contexts"]:
        s.client.unload(m["tag"])
        s.warmup(m, ctx)
        t_in = max(64, ctx - c["t_out"] - 256)
        stats = BatchStats()
        spilled = False
        jobs = [(lang, r) for r in range(c["repeats"]) for lang in c["languages"]]
        for i, (lang, r) in enumerate(jobs):
            row = _measure(s, pb, m, task=f"L2_ctx{ctx}", lang=lang, t_in=t_in, t_out=c["t_out"], num_ctx=ctx,
                           repeat=r, offset=i, stats=stats)
            if row and row.get("spill_flag"):
                spilled = True
        _, spill_now = s.client.gpu_split(m["tag"])
        spilled = spilled or bool(spill_now)
        say(stats.line(f"L2 {m['key']} ctx={ctx} spill={spilled}"))
        if spilled:
            say(f"L2 {m['key']} spill_threshold={ctx} (CPU offload observed in ollama ps); stopping sweep")
            break


def run_concurrency(s: Session, pb: PromptBuilder, m: dict, k: int):
    c = s.cfg["calibration"]
    cs, hl = c["concurrency_sweep"], c["headline"]
    task = f"L2_conc_in{hl['t_in']}_out{hl['t_out']}"
    s.begin_model(m, cs["num_ctx"], concurrency=k)
    stats = BatchStats()
    for r in range(cs["repeats"]):
        for lang in cs["languages"]:
            if all(s.raw.is_done(layer="L2", model=m["key"], task=task, language=lang, sample_id=f"slot{j}_{lang}",
                                 think=False, concurrency=k, repeat=r) for j in range(k)):
                continue
            prompts = [pb.prompt(m, lang, hl["t_in"], offset=r * k + j) for j in range(k)]
            batch_id = f"{m['key']}-k{k}-r{r}-{lang}-{int(time.time())}"
            with s.tele.measure() as w:
                with ThreadPoolExecutor(max_workers=k) as ex:
                    futs = [ex.submit(s.request, m, task=task, sector="calibration", language=lang,
                                      sample_id=f"slot{j}_{lang}", think=False, concurrency=k, repeat=r,
                                      num_ctx=cs["num_ctx"], num_predict=hl["t_out"], text=prompts[j][0], measure=False)
                            for j in range(k)]
                    results = [f.result() for f in futs]
            tel = telemetry_fields(w)
            for (row, res), (_, how) in zip(results, prompts):
                row.update(tel)
                row["energy_j_nvml"] = (w.energy_j / k) if w.energy_j is not None else None
                row["energy_attribution"] = f"batch_nvml_delta_split_equal_over_k={k}"
                row["batch_id"], row["batch_wall_s"] = batch_id, w.seconds
                row["input_construction"] = how
                s.raw.write(row, content=res.get("content"))
                stats.add(row)
    say(stats.line(f"L2 {m['key']} concurrency k={k}"))
    s.end_model(m)


# --------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--parts", default=",".join(DEFAULT_PARTS))
    ap.add_argument("--models", default="")
    ap.add_argument("--smoke", action="store_true", help="one L2 cell (headline, bn, 1 repeat), first text model")
    ap.add_argument("--k", type=int, default=0, help="concurrency level the server is ALREADY running with")
    ap.add_argument("--manage-ollama", action="store_true", help="restart `ollama serve` with OLLAMA_NUM_PARALLEL=k")
    ap.add_argument("--idle-s", type=float, default=None, help="smoke only: shorter idle baselines")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    cfg = load_config()
    manifest = load_run_manifest()
    parts = a.parts.split(",")
    only = [x for x in a.models.split(",") if x] or None
    if a.smoke:
        only = only or ["lfm3_1p7b"]
    if a.idle_s is not None and not a.smoke:
        raise SystemExit("--idle-s is only allowed with --smoke")
    models = usable_models(cfg, manifest, only, require_local=not a.dry_run)
    if a.dry_run:
        import run_tasks

        run_tasks.print_plan(cfg, plan_l2(cfg, models, parts, a.smoke), [], models=models)
        return
    rdir = results_dir(a.smoke)
    raw = RawLog(rdir / "raw")
    run_id = new_run_id("L2")
    s = Session(cfg, raw, run_id, "L2", idle_s=a.idle_s)
    pb = PromptBuilder(cfg, s)
    started = time.strftime("%Y-%m-%dT%H:%M:%S")

    if "concurrency" in parts:
        ks = cfg["calibration"]["concurrency_sweep"]["k"]
        if a.manage_ollama:
            for k in ks:
                say(f"[L2] restarting ollama with OLLAMA_NUM_PARALLEL={k}")
                if not restart_ollama(cfg["ollama_url"], {"OLLAMA_NUM_PARALLEL": k}):
                    raise SystemExit("could not restart the Ollama server; ask the user to restart it manually")
                for m in [m for m in models if m["key"] in cfg["calibration"]["concurrency_sweep"]["models"]]:
                    run_concurrency(s, pb, m, k)
            say("[L2] restoring ollama serve with default settings (OLLAMA_NUM_PARALLEL unset)")
            restart_ollama(cfg["ollama_url"], {})
        elif a.k:
            for m in [m for m in models if m["key"] in cfg["calibration"]["concurrency_sweep"]["models"]]:
                run_concurrency(s, pb, m, a.k)
        else:
            say("[L2] concurrency needs the server restarted with OLLAMA_NUM_PARALLEL=k. Either pass --manage-ollama "
                "or restart it yourself and pass --k K. STOPPING concurrency part.")
        parts = [p for p in parts if p != "concurrency"]

    if parts:
        order = list(models)
        seeded_rng(cfg, "L2-model-order").shuffle(order)
        for m in order:
            if m.get("modality") == "ocr" and "vl" not in parts:
                continue
            is_text = m.get("modality") in ("text", "vision")
            if is_text and (a.smoke or "length" in parts or "thinking" in parts):
                s.begin_model(m, cfg["calibration"]["length_num_ctx"])
                run_length_and_thinking(s, pb, m, parts, a.smoke)
            if not a.smoke and "vl" in parts and m.get("modality") in ("vision", "ocr"):
                run_vl(s, m)
            if not a.smoke and "context" in parts and m["key"] in cfg["calibration"]["context_sweep"]["models"]:
                run_context(s, pb, m)
            s.end_model(m)
    append_manifest_run({"run_id": run_id, "layer": "L2", "parts": a.parts, "smoke": a.smoke, "start": started,
                         "end": time.strftime("%Y-%m-%dT%H:%M:%S"), "telemetry_source": s.tele.source,
                         "idle_baseline_s": s.idle_s})


if __name__ == "__main__":
    main()

"""Environment verification (Sections 1.6, 3, 12.1). Writes results/run_manifest.json.

Resolves every Ollama tag (local `ollama show`, else the Ollama registry / HF API for hf.co/... tags) and every
HF dataset / tokenizer ID, marking each `ok` or `not_found` (or `gated_no_access`). Nothing not_found is ever
replaced by a "similar" model. The GPU power limit is recorded, never changed.

  python verify_env.py                # resolve + record (no downloads)
  python verify_env.py --pull         # also `ollama pull` core tags that resolve remotely but are not local
  python verify_env.py --no-load-test # skip the 1-token load test (architecture support check)
"""
from __future__ import annotations

import argparse
import importlib.metadata as md
import json
import subprocess
import sys
import time

import requests

from bench_common import (CONFIG_PATH, RESULTS_DIR, RUN_MANIFEST, Ollama, config_hash, load_config, say)

REGISTRY = "https://registry.ollama.ai/v2"
MANIFEST_ACCEPT = "application/vnd.docker.distribution.manifest.v2+json"


# --------------------------------------------------------------------------- Ollama tags
def _remote_tag_status(tag: str) -> tuple[str, str]:
    if tag.startswith("hf.co/"):
        repo, _, quant = tag[len("hf.co/"):].partition(":")
        try:
            from huggingface_hub import HfApi

            info = HfApi().model_info(repo)
            ggufs = [s.rfilename for s in (info.siblings or []) if s.rfilename.lower().endswith(".gguf")]
            if not ggufs:
                return "not_found", "repo has no .gguf files"
            if quant and not any(quant.lower() in g.lower() for g in ggufs):
                return "not_found", f"no {quant} gguf in repo"
            return "ok", "hf_api"
        except Exception as e:  # noqa: BLE001
            return "not_found", f"hf_api: {type(e).__name__}"
    name, _, t = tag.partition(":")
    t = t or "latest"
    path = name if "/" in name else f"library/{name}"
    try:
        r = requests.get(f"{REGISTRY}/{path}/manifests/{t}", headers={"Accept": MANIFEST_ACCEPT}, timeout=20)
        return ("ok", "ollama_registry") if r.status_code == 200 else ("not_found", f"registry HTTP {r.status_code}")
    except requests.RequestException as e:
        return "error", f"registry: {type(e).__name__}"


def resolve_tag(client: Ollama, tag: str, load_test: bool) -> dict:
    local_tags = client.tags()
    show = client.show(tag)
    if show:
        det = show.get("details") or {}
        info = show.get("model_info") or {}
        entry = {"tag": tag, "status": "ok", "local": True, "resolved_via": "ollama show",
                 "digest": (local_tags.get(tag) or local_tags.get(tag + ":latest") or {}).get("digest", "NA"),
                 "quant": det.get("quantization_level", "NA"), "family": det.get("family", "NA"),
                 "parameter_size": det.get("parameter_size", "NA"),
                 "architecture": info.get("general.architecture", "NA"),
                 "capabilities": show.get("capabilities", [])}
        if load_test:
            res = client.chat(tag, [{"role": "user", "content": "Hi"}], think=None,
                              options={"num_predict": 1, "temperature": 0, "seed": 42}, timeout_s=300, keep_alive=0)
            entry["load_test"] = res["status"]
            if res["status"] != "ok":
                err = (res.get("error_msg") or "").lower()
                entry["load_test_error"] = res.get("error_msg")
                if "architecture" in err:
                    entry["status"] = "unsupported_architecture"
                elif "clip" in err or "mmproj" in err or "projector" in err:
                    entry["status"] = "unsupported_vision_projector"
                else:
                    entry["status"] = "load_failed"
        return entry
    st, how = _remote_tag_status(tag)
    return {"tag": tag, "status": st, "local": False, "resolved_via": how}


def resolve_models(cfg: dict, client: Ollama, pull: bool, load_test: bool) -> dict:
    out = {}
    if not client.alive():
        say(f"[verify] Ollama server NOT reachable at {cfg['ollama_url']}")
    for m in cfg["models"]:
        key = m["key"]
        if m.get("engine") == "easyocr":
            try:
                ver = md.version("easyocr")
                out[key] = {"tag": "easyocr", "status": "ok", "local": True, "engine": "easyocr", "version": ver,
                            "languages": m.get("languages")}
            except md.PackageNotFoundError:
                out[key] = {"tag": "easyocr", "status": "not_found", "engine": "easyocr", "reason": "pip package missing"}
            continue
        e = resolve_tag(client, m["tag"], load_test=False)
        if e["status"] == "not_found" and m.get("fallback_tag"):
            fb = resolve_tag(client, m["fallback_tag"], load_test=False)
            fb["fallback_from"] = m["tag"]
            fb["fallback_reason"] = f"primary tag not_found ({e.get('resolved_via')})"
            say(f"[verify] {key}: {m['tag']} not_found -> FALLBACK {m['fallback_tag']} ({fb['status']}) [logged]")
            e = fb
        if pull and (pull is True or key in pull) and e["status"] == "ok" and not e["local"]:
            say(f"[verify] pulling {e['tag']} ...")
            ok, msg = client.pull(e["tag"])
            say(f"[verify] pull {e['tag']}: {'ok' if ok else 'FAILED ' + msg}")
        if e["status"] == "ok":
            fb = {k: e[k] for k in ("fallback_from", "fallback_reason") if k in e}
            e = resolve_tag(client, e["tag"], load_test=load_test) | fb
        out[key] = e
    if cfg.get("moe_model_tag"):
        out["moe"] = resolve_tag(client, cfg["moe_model_tag"], load_test=load_test)
    acm = cfg.get("anchor_calibration_model")
    if acm and acm not in out:
        out["anchor_calibration"] = resolve_tag(client, acm, load_test=load_test)
    return out


# --------------------------------------------------------------------------- HF ids
def resolve_hf(repo: str, repo_type: str) -> dict:
    from huggingface_hub import HfApi
    from huggingface_hub.utils import GatedRepoError, RepositoryNotFoundError

    api = HfApi()
    try:
        info = api.dataset_info(repo) if repo_type == "dataset" else api.model_info(repo)
        gated = getattr(info, "gated", False)
        try:
            api.list_repo_files(repo, repo_type=repo_type)
            # list_repo_files succeeds on gated repos; probe a real file for access when gated
            if gated:
                from huggingface_hub import hf_hub_download

                files = api.list_repo_files(repo, repo_type=repo_type)
                probe = next((f for f in files if f.endswith((".json", ".md"))), None)
                if probe:
                    hf_hub_download(repo, probe, repo_type=repo_type)
            return {"id": repo, "status": "ok", "gated": bool(gated), "sha": getattr(info, "sha", "NA")}
        except GatedRepoError:
            return {"id": repo, "status": "gated_no_access", "gated": True}
    except GatedRepoError:
        return {"id": repo, "status": "gated_no_access", "gated": True}
    except RepositoryNotFoundError:
        return {"id": repo, "status": "not_found"}
    except Exception as e:  # noqa: BLE001
        return {"id": repo, "status": "error", "reason": f"{type(e).__name__}: {str(e)[:120]}"}


def resolve_datasets(cfg: dict) -> dict:
    """Resolve every dataset `id` (and `extra_ids`, e.g. t10's second source); a failing extra id fails the entry."""
    out = {}
    for k, d in cfg["datasets"].items():
        e = resolve_hf(d["id"], "dataset")
        for extra in d.get("extra_ids") or []:
            x = resolve_hf(extra, "dataset")
            e.setdefault("extra", {})[extra] = x.get("status")
            if x.get("status") != "ok" and e.get("status") == "ok":
                e["status"] = x.get("status", "error")
        out[k] = e
    return out


def resolve_tokenizers(cfg: dict) -> dict:
    out = {k: resolve_hf(r, "model") for k, r in cfg["tokenizer_repos"].items()}
    for k, p in cfg["proxy_tokenizers"].items():
        if p["kind"] == "hf":
            out[f"proxy_{k}"] = resolve_hf(p["repo"], "model")
        elif p["kind"] == "tiktoken":
            out[f"proxy_{k}"] = {"id": p["name"], "status": "ok" if _has("tiktoken") else "not_found"}
        else:
            out[f"proxy_{k}"] = {"id": "anthropic count_tokens",
                                 "status": "enabled" if cfg.get("anthropic_count_tokens") is True else "excluded"}
    return out


def _has(pkg: str) -> bool:
    try:
        md.version(pkg)
        return True
    except md.PackageNotFoundError:
        return False


def package_versions() -> dict:
    out = {}
    for p in ("datasets", "transformers", "tiktoken", "huggingface_hub", "pyarrow", "numpy", "pandas", "scipy",
              "nvidia-ml-py", "torch", "easyocr", "rouge-score", "regex", "rapidfuzz", "Pillow"):
        try:
            out[p] = md.version(p)
        except md.PackageNotFoundError:
            out[p] = "not_installed"
    out["python"] = sys.version.split()[0]
    return out


def git_commit() -> str:
    try:
        r = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, timeout=5,
                           cwd=CONFIG_PATH.parent)
        return r.stdout.strip() or "NA (not a git repo)"
    except (OSError, subprocess.SubprocessError):
        return "NA (git not installed)"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pull", action="store_true", help="pull every resolvable core tag that is not local")
    ap.add_argument("--pull-only", default="", help="comma-separated model keys to pull (e.g. lfm3_1p7b,lfm3_vl_2b)")
    ap.add_argument("--no-load-test", action="store_true")
    a = ap.parse_args()
    cfg = load_config()
    started = time.strftime("%Y-%m-%dT%H:%M:%S")
    client = Ollama(cfg["ollama_url"])
    from gpu_telemetry import GpuTelemetry

    gpu = GpuTelemetry(cfg["hardware"]["gpu_index"]).static_info()
    pull = True if a.pull else ({k for k in a.pull_only.split(",") if k} or False)
    models = resolve_models(cfg, client, pull=pull, load_test=not a.no_load_test)
    datasets = resolve_datasets(cfg)
    toks = resolve_tokenizers(cfg)
    prev = json.loads(RUN_MANIFEST.read_text(encoding="utf-8")) if RUN_MANIFEST.exists() else {}
    manifest = {
        "verified_at_start": started, "verified_at_end": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "ollama_version": client.version(), "gpu": gpu, "packages": package_versions(),
        "git_commit": git_commit(), "config_sha256_16": config_hash(),
        "models": models, "datasets": datasets, "tokenizers": toks,
        "anthropic_count_tokens": cfg.get("anthropic_count_tokens") is True,
        "power_limit_note": "recorded only; never changed by this suite",
        "runs": prev.get("runs", []),
    }
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    RUN_MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    say(f"[verify] ollama {manifest['ollama_version']} | GPU {gpu.get('gpu_name')} | driver {gpu.get('driver_version')} "
        f"| CUDA {gpu.get('cuda_driver_version')} | power limit {gpu.get('power_limit_w')} W | VBIOS {gpu.get('vbios_version')} "
        f"| energy counter {gpu.get('nvml_energy_counter')}")
    for k, e in models.items():
        extra = f" local={e.get('local')} quant={e.get('quant', 'NA')} arch={e.get('architecture', 'NA')}" \
                f" caps={','.join(e.get('capabilities', []) or [])} load={e.get('load_test', 'NA')}"
        say(f"[verify] model {k:<14} {e['status']:<24} {e.get('tag')}{extra if e.get('local') else ''}")
    for k, e in datasets.items():
        say(f"[verify] dataset {k:<10} {e['status']:<16} {e['id']}")
    for k, e in toks.items():
        say(f"[verify] tokenizer {k:<16} {e['status']:<16} {e['id']}")
    core_missing = [k for k, e in models.items() if k not in ("moe", "anchor_calibration") and e["status"] != "ok"]
    not_local = [k for k, e in models.items() if e["status"] == "ok" and not e.get("local")]
    if not_local:
        say(f"[verify] resolvable but not pulled: {', '.join(not_local)} (run with --pull)")
    if core_missing:
        say(f"[verify] CORE MODELS NOT OK: {', '.join(core_missing)} -> confirm with the user before proceeding")
        sys.exit(2)


if __name__ == "__main__":
    main()

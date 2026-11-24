"""Streaming peek: columns, dtypes, and at most N (<=3) example rows with each value truncated to 200 chars.
Usage: python stream_peek.py "id|config|split|n" ...   (config '-' for none)
Only datasets.load_dataset(..., streaming=True) + itertools.islice. Never downloads/caches a full split."""
import sys, json, itertools, io
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from datasets import load_dataset

LIM = 200


def tr(v):
    try:
        from PIL.Image import Image as PILImage
    except Exception:  # noqa
        PILImage = ()
    if v is None:
        return "None"
    if PILImage and isinstance(v, PILImage):
        return f"<PIL image {v.size[0]}x{v.size[1]} {v.mode}>"
    if isinstance(v, (bytes, bytearray)):
        return f"<bytes len={len(v)}>"
    if isinstance(v, str):
        s = v.replace("\n", "\\n")
    elif isinstance(v, (int, float, bool)):
        s = str(v)
    elif isinstance(v, dict):
        if set(v.keys()) >= {"bytes", "path"} and isinstance(v.get("bytes"), (bytes, type(None))):
            return f"<media dict bytes={'None' if v['bytes'] is None else len(v['bytes'])} path={str(v.get('path'))[:60]}>"
        try:
            s = json.dumps({k: (f"<bytes {len(x)}>" if isinstance(x, (bytes, bytearray)) else x) for k, x in v.items()}, ensure_ascii=False, default=str)
        except Exception:  # noqa
            s = str(v)
    elif isinstance(v, (list, tuple)):
        s = f"[len={len(v)}] " + json.dumps([("<img>" if hasattr(x, 'size') else x) for x in v[:5]], ensure_ascii=False, default=str)
    else:
        s = str(type(v))
    return s if len(s) <= LIM else s[:LIM] + f"...[{len(s)} chars]"


for spec in sys.argv[1:]:
    parts = spec.split("|")
    rid, cfg, split = parts[0], parts[1], parts[2]
    n = min(int(parts[3]) if len(parts) > 3 else 1, 3)
    print(f"##### {rid} cfg={cfg} split={split} n={n}")
    try:
        kw = dict(split=split, streaming=True)
        if rid.split(":", 1)[0] in ("csv", "json", "parquet", "text") and ":" in rid:
            fmt, path = rid.split(":", 1)
            ds = load_dataset(fmt, data_files=path, split="train", streaming=True)
        elif cfg != "-":
            ds = load_dataset(rid, cfg, **kw)
        else:
            ds = load_dataset(rid, **kw)
        feats = ds.features
        if feats:
            print("  columns:", {k: (str(v)[:60]) for k, v in feats.items()})
        rows = list(itertools.islice(iter(ds), n))
        if not feats and rows:
            print("  columns (inferred):", {k: type(v).__name__ for k, v in rows[0].items()})
        for i, r in enumerate(rows):
            print(f"  row{i}:", {k: tr(v) for k, v in r.items()})
    except Exception as e:  # noqa
        print(f"  ERROR {type(e).__name__}: {str(e)[:250]}")

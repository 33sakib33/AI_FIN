"""Hub metadata verification only (no data download).
Usage: python verify_meta.py ID1 ID2 ...
Prints per dataset: exists/gated/license/langs/tasks, card-declared configs, splits(num_examples), features (name:dtype),
sizes (bytes from card), plus the repo file listing summary (extensions and count)."""
import sys, json, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from huggingface_hub import HfApi

api = HfApi()


def short(x, n=70):
    s = x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)
    return s if len(s) <= n else s[: n - 3] + "..."


def feat_list(feats):
    out = []
    for f in feats or []:
        if isinstance(f, dict):
            out.append(f"{f.get('name')}:{short(f.get('dtype', f.get('list', f.get('struct', '?'))), 40)}")
    return out


for rid in sys.argv[1:]:
    print(f"##### {rid}")
    try:
        info = api.dataset_info(rid)
    except Exception as e:  # noqa
        print(f"  ERROR dataset_info: {type(e).__name__}: {str(e)[:160]}")
        continue
    cd = info.card_data.to_dict() if info.card_data else {}
    tags = info.tags or []
    _l = cd.get('language')
    _l = (_l[:6] + ['...(%d)' % len(_l)]) if isinstance(_l, list) and len(_l) > 6 else _l
    print(f"  gated={info.gated} private={info.private} lic={cd.get('license')} langs={_l} "
          f"task_cats={cd.get('task_categories')} size_cat={cd.get('size_categories')}")
    dsi = cd.get("dataset_info")
    if isinstance(dsi, dict):
        dsi = [dsi]
    import os
    _want = set(filter(None, os.environ.get("CFG", "").split(",")))
    _sel = [c for c in (dsi or []) if c.get("config_name") in _want] or (dsi or [])[:3]
    if dsi and len(dsi) > 3 and not _want:
        print(f"  (card lists {len(dsi)} configs; showing first 3)")
    for c in _sel:
        splits = [(s.get("name"), s.get("num_examples")) for s in c.get("splits", [])]
        print(f"  cfg={c.get('config_name')} splits={splits} dl={c.get('download_size')} ds={c.get('dataset_size')}")
        print(f"    features: {feat_list(c.get('features'))[:25]}")
    cfgs = cd.get("configs")
    if cfgs:
        print("  card configs:", [(c.get("config_name"), c.get("data_files") if isinstance(c.get("data_files"), str) else (list(c.get("data_files").keys()) if isinstance(c.get("data_files"), dict) else short(c.get("data_files", ""), 60))) for c in cfgs][:3], f"(n_cfgs={len(cfgs)})")
    try:
        files = api.list_repo_files(rid, repo_type="dataset")
        ext = collections.Counter(f.rsplit(".", 1)[-1] if "." in f else "-" for f in files)
        print(f"  files={len(files)} ext={dict(ext)} first={files[:6]}")
    except Exception as e:  # noqa
        print(f"  ERROR list_repo_files: {type(e).__name__}: {str(e)[:120]}")

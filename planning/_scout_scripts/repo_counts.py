"""Repo-file-listing counts by directory prefix (metadata only) and in-memory read of up to 3 tiny text files.
Usage: python repo_counts.py REPO DEPTH [file1 file2 file3]"""
import sys, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from huggingface_hub import HfApi, HfFileSystem

repo, depth = sys.argv[1], int(sys.argv[2])
cat = sys.argv[3:6]
files = HfApi().list_repo_files(repo, repo_type="dataset")
c = collections.Counter()
for f in files:
    parts = f.split("/")
    ext = f.rsplit(".", 1)[-1].lower() if "." in parts[-1] else "-"
    key = "/".join(parts[: min(depth, len(parts) - 1)]) or "."
    c[(key, ext)] += 1
for (k, e), n in sorted(c.items()):
    print(f"  {k} [{e}] x{n}")
fs = HfFileSystem()
for p in cat:
    try:
        txt = fs.cat_file(f"datasets/{repo}/{p}")[:400].decode("utf-8", "replace")
        print(f"  --- {p}: {txt[:200]!r}")
    except Exception as e:  # noqa
        print(f"  ERR {p}: {type(e).__name__} {str(e)[:100]}")

"""File sizes (bytes) from Hub metadata only. Usage: python file_sizes.py REPO path1 path2 ...  (use REPO '-' prefix none)"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from huggingface_hub import HfApi

repo = sys.argv[1]
paths = sys.argv[2:]
api = HfApi()
try:
    infos = api.get_paths_info(repo, paths, repo_type="dataset")
    for i in infos:
        print(f"  {repo}/{i.path}: {getattr(i, 'size', None)} bytes")
except Exception as e:  # noqa
    print(f"  ERROR {repo}: {type(e).__name__} {str(e)[:150]}")

"""Parquet footer metadata only (num_rows, row groups, arrow schema) - reads the file footer via range request, no data.
Usage: python footer_rows.py "repo|revision|path" ...   (revision '-' for main)"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import pyarrow.parquet as pq
from huggingface_hub import HfFileSystem

fs = HfFileSystem()
for spec in sys.argv[1:]:
    repo, rev, path = spec.split("|")
    base = f"datasets/{repo}" + ("" if rev == "-" else f"@{rev}")
    try:
        with fs.open(f"{base}/{path}", "rb") as f:
            md = pq.ParquetFile(f).metadata
            schema = pq.ParquetFile(f).schema_arrow
            cols = [(n, str(schema.field(n).type)[:30]) for n in schema.names]
            print(f"  {repo}@{rev}/{path}: rows={md.num_rows} row_groups={md.num_row_groups} cols={cols[:14]}")
    except Exception as e:  # noqa
        print(f"  ERR {repo}/{path}: {type(e).__name__} {str(e)[:120]}")

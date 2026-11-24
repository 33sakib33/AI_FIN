"""Hub metadata search only (no data download).
Usage: python hub_search.py [--limit N] [--filter TAG] "query1" "query2" ...
Prints id, downloads, gated, license tag, language tags (trimmed), task tags for each hit."""
import sys
from huggingface_hub import HfApi

api = HfApi()
args = sys.argv[1:]
limit = 15
flt = None
queries = []
i = 0
while i < len(args):
    if args[i] == "--limit":
        limit = int(args[i + 1]); i += 2
    elif args[i] == "--filter":
        flt = args[i + 1]; i += 2
    else:
        queries.append(args[i]); i += 1
if not queries:
    queries = [None]
for q in queries:
    print(f"=== search: {q} filter={flt}")
    try:
        kw = dict(limit=limit, sort="downloads", expand=["downloads", "gated", "tags"])
        if q:
            kw["search"] = q
        if flt:
            kw["filter"] = flt
        hits = list(api.list_datasets(**kw))
    except Exception as e:  # noqa
        print("  ERROR", type(e).__name__, str(e)[:200])
        continue
    for d in hits:
        tags = d.tags or []
        lic = [t.split(":", 1)[1] for t in tags if t.startswith("license:")]
        lang = [t.split(":", 1)[1] for t in tags if t.startswith("language:")]
        task = [t.split(":", 1)[1] for t in tags if t.startswith("task_categories:") or t.startswith("task_ids:")]
        print(f"  {d.id} | dl={getattr(d,'downloads',None)} gated={getattr(d,'gated',None)} lic={lic[:2]} lang={lang[:5]} task={task[:3]}")

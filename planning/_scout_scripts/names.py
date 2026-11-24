"""Config and split names via datasets metadata functions (no data download)."""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from datasets import get_dataset_config_names, get_dataset_split_names

for rid in sys.argv[1:]:
    print(f"##### {rid}")
    try:
        cfgs = get_dataset_config_names(rid)
        print("  configs:", cfgs[:40], "(n=%d)" % len(cfgs))
        for c in cfgs[:6]:
            try:
                print("   ", c, "->", get_dataset_split_names(rid, c))
            except Exception as e:  # noqa
                print("   ", c, "ERR", type(e).__name__, str(e)[:100])
    except Exception as e:  # noqa
        print(f"  ERROR {type(e).__name__}: {str(e)[:200]}")

"""Single-row debugging helper: prints ONE row of a .jsonl or .csv file, each value truncated.

Usage: python inspect_row.py --file results/raw/requests.csv --row 3 --trunc 200
Reads the file line by line and stops at the requested row; never loads the whole file.
"""
import argparse
import csv
import itertools
import json
import sys

MAX_TRUNC = 200


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", required=True)
    ap.add_argument("--row", type=int, required=True, help="0-based data row index")
    ap.add_argument("--trunc", type=int, default=200)
    a = ap.parse_args()
    trunc = min(a.trunc, MAX_TRUNC)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    if a.file.endswith(".jsonl"):
        with open(a.file, encoding="utf-8") as f:
            line = next(itertools.islice(f, a.row, a.row + 1), None)
        if line is None:
            sys.exit(f"row {a.row} not found")
        rec = json.loads(line)
    elif a.file.endswith(".csv"):
        with open(a.file, newline="", encoding="utf-8") as f:
            rec = next(itertools.islice(csv.DictReader(f), a.row, a.row + 1), None)
        if rec is None:
            sys.exit(f"row {a.row} not found")
    else:
        sys.exit("only .jsonl and .csv are supported")

    for k, v in rec.items():
        s = json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else str(v)
        if len(s) > 1000 and s[:30].replace("+", "").replace("/", "").isalnum():
            s = f"<{len(s)} chars, likely binary/base64; not shown>"
        print(f"{k}: {s[:trunc]}")


if __name__ == "__main__":
    main()

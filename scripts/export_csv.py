"""Export data/calls.jsonl and data/runs.jsonl to flat CSV files (data/calls.csv, data/runs.csv).
Nested fields are written as JSON strings. Run: python -m scripts.export_csv"""
import csv
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def export(name, skip=()):
    src = os.path.join(ROOT, "data", f"{name}.jsonl")
    if not os.path.exists(src):
        return 0
    rows = [json.loads(x) for x in open(src) if x.strip()]
    cols = []
    for r in rows:
        for k in r:
            if k not in cols and k not in skip:
                cols.append(k)
    with open(os.path.join(ROOT, "data", f"{name}.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in rows:
            w.writerow([json.dumps(r.get(k), ensure_ascii=False) if isinstance(r.get(k), (dict, list))
                        else r.get(k) for k in cols])
    return len(rows)


if __name__ == "__main__":
    print("calls", export("calls"), "runs", export("runs"))
    sys.exit(0)

"""Add the amendment-A2 phase flag to ledger and run rows written before the flag existed (idempotent).
pre_amendment = the request's batch was submitted (calls) / the run's first request was sent (runs) before
A2_CUTOFF_UTC. Run rows written before the `tier` field existed also get `tier`, derived from the task id
(`*_breadth` -> breadth, else core). No other field is touched. Run: python -m scripts.annotate_phase"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from harness import config as C  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def fix(name, when):
    p = os.path.join(ROOT, "data", name)
    if not os.path.exists(p):
        return 0
    rows = [json.loads(x) for x in open(p) if x.strip()]
    n = 0
    for r in rows:
        if "pre_amendment" not in r:
            t = when(r) or "9"
            r["pre_amendment"] = t < C.A2_CUTOFF_UTC
            r["phase"] = "pre_A2" if r["pre_amendment"] else "post_A2"
            n += 1
        if name == "runs.jsonl" and "tier" not in r:
            r["tier"] = "breadth" if r["task_id"].endswith("_breadth") else "core"
            n += 1
    tmp = p + ".tmp"
    with open(tmp, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False, default=str) + "\n")
    os.replace(tmp, p)
    return n


if __name__ == "__main__":
    a = fix("calls.jsonl", lambda r: r.get("chunk_submitted_utc") or r.get("sent_utc") or r.get("logged_utc"))
    b = fix("runs.jsonl", lambda r: r.get("first_sent_utc"))
    print(f"annotated calls: {a}, runs: {b}")

"""Progress summary of a running or finished benchmark (reads data/ only; no API calls).
Run: python -m scripts.status"""
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from harness import config as C  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def rj(name):
    p = os.path.join(ROOT, "data", name)
    return [json.loads(x) for x in open(p) if x.strip()] if os.path.exists(p) else []


def main():
    calls, runs, ev = rj("calls.jsonl"), rj("runs.jsonl"), rj("batches.jsonl")
    pc = rj("plumbing_check/calls.jsonl")
    spent = Counter()
    for r in calls + pc:
        spent[r["provider"]] += r.get("cost_cap_usd", r.get("cost_usd")) or 0
    bill = sum(r.get("cost_usd") or 0 for r in calls + pc if r["provider"] == "anthropic")
    by_round = Counter(r["round"] for r in runs)
    chunks = {}
    for e in ev:
        chunks.setdefault(e["chunk_id"], set()).add(e["event"])
    inflight = sum(1 for v in chunks.values() if "submitted" in v and "processed" not in v)
    print(f"Anthropic cap-meter ${spent['anthropic']:.2f} of ${C.ANTHROPIC_STOP_AT:.2f} (billing est. ${bill:.2f}); "
          f"TypeSafe ${spent['typesafe']:.4f} of ${C.TYPESAFE_STOP_AT:.2f}")
    print(f"runs done by round: {dict(sorted(by_round.items()))}; chunks: {len(chunks)} ({inflight} in flight)")
    print("end status:", dict(Counter(r["end_status"] for r in runs)))
    if runs:
        print("mean score by kind:", {k: round(sum(r["score"] for r in runs if r["setup_kind"] == k) /
                                          max(1, sum(1 for r in runs if r["setup_kind"] == k)), 3)
                                      for k in ("solo", "solo+jev", "advisor", "advisor+jev")})
    errs = [r for r in calls if r.get("error")]
    print(f"errored calls: {len(errs)}", Counter(str(r["error"])[:60] for r in errs).most_common(3))


if __name__ == "__main__":
    main()

"""Validate every frozen check before any paid run (no API calls).

For each task: the gold solution must score exactly 1.0; an empty submission on the untouched workspace and every
listed plausible wrong solution must score below 1.0. Writes data/check_validation.json; exit 1 on any failure.
Run: python -m scripts.validate_checks
"""
import json
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from harness.sandbox import ensure_docker  # noqa: E402
from tasks import get_tasks  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(task, submission, edits):
    ws = tempfile.mkdtemp(prefix="val_")
    try:
        task.prepare_workspace(ws)
        for rel, text in edits.items():
            p = os.path.join(ws, rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as f:
                f.write(text)
        return task.grade(ws, submission, None)
    finally:
        shutil.rmtree(ws, ignore_errors=True)


def main():
    ensure_docker()
    hard = "--hard" in sys.argv
    results, bad = [], 0
    if hard:
        from tasks.hard import get_hard_tasks
        tasks = get_hard_tasks()
    else:
        tasks = get_tasks()
    for t in tasks:
        g_sub, g_edits = t.gold()
        g = run(t, g_sub, g_edits)
        e = run(t, None, {})
        rows = [("gold == 1", g["score"] == 1.0, g["score"],
                 [r for r in g["requirements"] if not r["pass"]][:5]),
                ("empty < 1", e["score"] < 1.0, e["score"], None)]
        for label, sub, edits in t.wrongs():
            w = run(t, sub, edits)
            rows.append((f"wrong: {label} < 1", w["score"] < 1.0, w["score"], None))
        for name, ok, score, info in rows:
            bad += not ok
            results.append({"task": t.id, "check": name, "ok": ok, "score": score, "info": info})
            print(f"{'ok ' if ok else 'BAD'} {t.id:12s} {name:45s} score={score:.3f}" + (f" {info}" if info else ""))
    os.makedirs(os.path.join(ROOT, "data", "hard_ext" if hard else ""), exist_ok=True)
    with open(os.path.join(ROOT, "data", "hard_ext" if hard else "", "check_validation.json"), "w") as f:
        json.dump({"n_checks": len(results), "n_failed": bad, "results": results}, f, indent=1)
    print(f"{len(results) - bad}/{len(results)} validations passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

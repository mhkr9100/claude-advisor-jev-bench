"""Exact input tokens of each task's first request, per executor model and set-up kind, with the free
count_tokens endpoint (https://platform.claude.com/docs/en/build-with-claude/token-counting.md, "Token counting is
free to use", read 2026-12-04). With the advisor tool, count_tokens returns the executor's first-iteration input
tokens (advisor-tool.md, "Combining with other tools"). Writes data/sizing_token_counts.json. No model is run.
"""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from harness import config as C  # noqa: E402
from harness.agent import build_system, build_tools  # noqa: E402
from harness.api import BETAS, client  # noqa: E402
from tasks import get_tasks  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KINDS = {"solo": (None, False), "solo+jev": (None, True), "advisor": ("adv", False), "advisor+jev": ("adv", True)}


def count(task, model, kind):
    adv, jev = KINDS[kind]
    setup = {"executor": model, "advisor": (C.FABLE if model == C.FABLE else model) if adv else None, "jev": jev}
    kw = dict(model=model, system=build_system(task, setup), tools=build_tools(task, setup),
              messages=[{"role": "user", "content": task.prompt}])
    for attempt in range(6):
        try:
            return client().beta.messages.count_tokens(betas=BETAS, **kw).input_tokens
        except Exception as e:  # rate limits: back off
            if attempt == 5:
                raise
            time.sleep(2 ** attempt)


def main():
    tasks = get_tasks()
    jobs = [(t, m, k) for t in tasks for m in C.MODELS for k in KINDS]
    with ThreadPoolExecutor(max_workers=4) as pool:
        res = list(pool.map(lambda j: count(*j), jobs))
    out = {}
    for (t, m, k), n in zip(jobs, res):
        out.setdefault(t.id, {}).setdefault(m, {})[k] = n
    with open(os.path.join(ROOT, "data", "sizing_token_counts.json"), "w") as f:
        json.dump(out, f, indent=1)
    for tid, d in out.items():
        print(tid, {C.SHORT[m]: v for m, v in d.items()})


if __name__ == "__main__":
    main()

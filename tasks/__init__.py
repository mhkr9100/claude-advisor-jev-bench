"""Task registry (pre-registered; see PLAN.md "Tasks").

Track 1: short hard tasks, two per lifecycle step: tier "core" (task id s<step>_core) and tier "breadth"
(s<step>_breadth). Track 2: one long multi-step task, tier "core" (d1_ops_long).
Amendment A2 (2026-12-04): rounds 1, 2 and 3 run core only; the breadth round (round 4 in the data) runs last, if
the round gate admits it. Fixed order within a round: step 1..9 core, the long task / step 1..9 breadth.
"""
from __future__ import annotations

import importlib

MICRO_MODULES = [f"tasks.micro.s{i}" for i in range(1, 10)]
DEPTH_MODULES = ["tasks.depth.d1_ops_long"]
CORE_ROUNDS = (1, 2, 3)
BREADTH_ROUNDS = (4,)


def _load(mods):
    out = []
    for m in mods:
        out.extend(importlib.import_module(m).TASKS)
    return out


def get_tasks(only: list[str] | None = None, include_depth: bool = True, all_tiers: bool = True,
              round_no: int | None = None):
    micro = _load(MICRO_MODULES)
    depth = _load(DEPTH_MODULES) if include_depth else []
    core = [t for t in micro if t.tier == "core"] + depth
    breadth = [t for t in micro if t.tier == "breadth"]
    if round_no is None:
        out = core + breadth
    else:
        out = (core if round_no in CORE_ROUNDS else []) + (breadth if round_no in BREADTH_ROUNDS else [])
    if only:
        out = [t for t in out if t.id in only]
    return out

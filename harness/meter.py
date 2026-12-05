"""Spend meters (Anthropic and TypeSafe, separate caps) and the per-call ledger, data/calls.jsonl.

Admission rule (pre-registered, PLAN.md "Caps"):
  A chunk of requests is submitted only if
      metered spend + bound(everything in flight) + bound(chunk) <= stop-at ($77.00 Anthropic).
  bound() of one request = pricing.worst_case_request() with the output side assumed to be
  PLANNING_OUTPUT_TOKENS while the remaining headroom is above WORST_CASE_ZONE_USD, and the request's full
  max_tokens (64,000) once it is not. Metered spend counts each call at its cap-meter cost (advisor iterations of
  batch requests at list price). A TypeSafe call is admitted only if TypeSafe spend + its bound <= $5.00.
Every Anthropic and TypeSafe call, including the disclosed plumbing check, counts against its cap.
"""
from __future__ import annotations

import json
import os
import threading
import time

from . import config as C

PLANNING_OUTPUT_TOKENS = 16000
WORST_CASE_ZONE_USD = 15.0


class CapReached(Exception):
    pass


def now_utc() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


class Meter:
    def __init__(self, data_dir: str, extra_ledgers: list[str] | None = None, stop_at_anthropic: float | None = None):
        self.data_dir = data_dir
        self.path = os.path.join(data_dir, "calls.jsonl")
        self.lock = threading.Lock()
        self.spent = {"anthropic": 0.0, "typesafe": 0.0}
        self.reserved = {"anthropic": 0.0, "typesafe": 0.0}
        self.stop_at = {"anthropic": C.ANTHROPIC_STOP_AT, "typesafe": C.TYPESAFE_STOP_AT}
        self.logged_keys: set[str] = set()
        if stop_at_anthropic is not None:
            self.stop_at["anthropic"] = stop_at_anthropic
        for p in [self.path, os.path.join(data_dir, "plumbing_check", "calls.jsonl")] + list(extra_ledgers or []):
            if os.path.exists(p):
                with open(p) as f:
                    for line in f:
                        if line.strip():
                            row = json.loads(line)
                            self.spent[row["provider"]] += row.get("cost_cap_usd", row.get("cost_usd")) or 0.0
                            if row.get("dedupe_key"):
                                self.logged_keys.add(row["dedupe_key"])

    def headroom(self, provider: str = "anthropic") -> float:
        with self.lock:
            return self.stop_at[provider] - self.spent[provider] - self.reserved[provider]

    def worst_zone(self) -> bool:
        return self.headroom("anthropic") <= WORST_CASE_ZONE_USD

    def try_reserve(self, provider: str, amount: float) -> bool:
        with self.lock:
            if self.spent[provider] + self.reserved[provider] + amount <= self.stop_at[provider]:
                self.reserved[provider] += amount
                return True
            return False

    def release(self, provider: str, amount: float) -> None:
        with self.lock:
            self.reserved[provider] = max(0.0, self.reserved[provider] - amount)

    def record(self, provider: str, row: dict, path: str | None = None) -> bool:
        """Append one ledger row (idempotent on row['dedupe_key']). Returns False if it was already logged."""
        with self.lock:
            key = row.get("dedupe_key")
            if key and key in self.logged_keys:
                return False
            if key:
                self.logged_keys.add(key)
            self.spent[provider] += row.get("cost_cap_usd", row.get("cost_usd")) or 0.0
            row = dict(row, provider=provider, logged_utc=now_utc())
            with open(path or self.path, "a") as f:
                f.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")
                f.flush()
                os.fsync(f.fileno())
            return True

    def snapshot(self) -> dict:
        with self.lock:
            return {"spent": {k: round(v, 6) for k, v in self.spent.items()},
                    "reserved": {k: round(v, 6) for k, v in self.reserved.items()}}

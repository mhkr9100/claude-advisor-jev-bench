"""Forward one ask_jev tool call to TypeSafe System One (POST /v1/systemone) and meter it.

Request shape per https://api.typesafe.ai/openapi.json (v0.2.0, read 2026-12-04):
  {"model": "jev-1.14.0", "state": <string|object>, "questions": {"q": {"type", "instructions", "criteria"?}}}
The model's `question` field becomes `instructions`. The tool result returned to the model is the served model
name and the answer object exactly as TypeSafe returned it.
"""
from __future__ import annotations

import json
import os
import time

import requests

from . import config as C
from .meter import Meter, now_utc
from .pricing import estimate_tokens
from .sandbox import redact


def build_body(tool_input: dict) -> dict:
    q = {"type": tool_input.get("type"), "instructions": tool_input.get("question")}
    if tool_input.get("criteria") is not None:
        q["criteria"] = tool_input["criteria"]
    return {"model": C.JEV_MODEL, "state": tool_input.get("state"), "questions": {"q": q}}


def call_jev(meter: Meter, ctx: dict, tool_input: dict, ledger_path: str | None = None) -> tuple[str, bool, dict]:
    body = build_body(tool_input)
    if os.environ.get("BENCH_FAKE_JEV") == "1":  # offline harness tests only (harness/mock.py)
        ans = {"type": "noul", "noul": 0.5}
        row = dict(ctx, role="jev", model="fake-jev", batch=False, input_tokens=0, output_tokens=0, cost_usd=0.0,
                   cost_cap_usd=0.0, latency_s=0.0, error=None, jev_request={"state": body["state"],
                   **body["questions"]["q"]}, jev_answer=ans, jev_model_served="fake-jev", sent_utc=now_utc())
        meter.record("typesafe", row, ledger_path)
        return json.dumps({"model": "fake-jev", "answer": ans}), False, row
    bound = estimate_tokens(body) * C.JEV_USD_PER_MTOK_INPUT / 1e6 * 2 + 0.0001
    if not meter.try_reserve("typesafe", bound):
        row = dict(ctx, role="jev", model=C.JEV_MODEL, batch=False, cost_usd=0.0, error="typesafe cap reached",
                   jev_request=body["questions"]["q"], jev_answer=None)
        meter.record("typesafe", row, ledger_path)
        return "Jev is unavailable (spending cap reached).", True, row
    t0 = time.time()
    resp, err, usage, retries = None, None, {}, 0
    try:
        for attempt in range(4):
            retries = attempt
            try:
                r = requests.post(C.JEV_URL, json=body, timeout=120,
                               headers={"Authorization": f"Bearer {os.environ['TYPESAFE_API_KEY']}"})
                if r.status_code in (429, 500, 502, 503, 504) and attempt < 3:
                    time.sleep(3 * 2 ** attempt)
                    continue
                if r.status_code != 200:
                    err = f"HTTP {r.status_code}: {redact(r.text)[:1000]}"
                else:
                    resp = r.json()
                    usage = resp.get("usage") or {}
                break
            except requests.RequestException as e:
                err = f"{type(e).__name__}: {redact(str(e))[:500]}"
                if attempt < 3:
                    time.sleep(3 * 2 ** attempt)
                    continue
    finally:
        meter.release("typesafe", bound)
    cost = (usage.get("input_tokens") or 0) * C.JEV_USD_PER_MTOK_INPUT / 1e6
    answer = (resp or {}).get("answers", {}).get("q")
    row = dict(ctx, role="jev", model=C.JEV_MODEL, batch=False, input_tokens=usage.get("input_tokens", 0),
               output_tokens=usage.get("output_tokens", 0), cache_read_tokens=0, cache_write_tokens=0,
               cost_list_usd=round(cost, 10), cost_usd=round(cost, 10), cost_cap_usd=round(cost, 10),
               latency_s=round(time.time() - t0, 3), retries=retries, error=err, stop_reason=None,
               jev_request={"state": body["state"], **body["questions"]["q"]}, jev_answer=answer,
               jev_model_served=(resp or {}).get("model"), sent_utc=now_utc())
    meter.record("typesafe", row, ledger_path)
    if err or answer is None:
        return f"Jev request failed: {err or 'no answer returned'}", True, row
    return json.dumps({"model": resp.get("model"), "answer": answer}), False, row

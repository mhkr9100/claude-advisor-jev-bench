"""Glue between the (unused) tau2 adapter and this repository's harness.

The adapter was written against an earlier revision of the harness whose API calls were synchronous and streamed.
This module provides the same names on top of the current harness: a synchronous, streamed Messages call priced at
standard (non-batch) rates and recorded in the same ledger, plus the tau2 run limits. NOT RUN in this benchmark.
"""
from __future__ import annotations

import time
import types

from harness import config as _C
from harness import prompts as P  # noqa: F401  (re-exported)
from harness.api import BETAS, client
from harness.jev import call_jev  # noqa: F401  (re-exported)
from harness.meter import CapReached, now_utc
from harness.pricing import estimate_tokens, price_usage, worst_case_request
from harness.sandbox import redact  # noqa: F401  (re-exported)

C = types.SimpleNamespace(**{k: getattr(_C, k) for k in dir(_C) if not k.startswith("_")})
C.TAU2_MAX_EXECUTOR_REQUESTS_PER_RUN = 80
C.TAU2_MAX_STEPS = 200      # tau2 default (src/tau2/config.py)
C.TAU2_MAX_ERRORS = 10      # tau2 default
C.USER_SIM_MODEL = _C.SONNET
C.USER_SIM_SETTINGS = {"thinking": {"type": "between_tools"}, "effort": "high", "max_tokens": 2048}


def dump_blocks(content):
    return [b.model_dump(mode="json", exclude_none=True) if hasattr(b, "model_dump") else b for b in content]


def call_claude(meter, ctx, *, model, system, messages, tools=None, advisor=None, advisor_uses_left=0,
                max_tokens=_C.EXECUTOR_MAX_TOKENS, effort=None, thinking=None, role="executor"):
    params = dict(model=model, max_tokens=max_tokens, system=system, messages=messages)
    if tools:
        params["tools"] = tools
    if thinking:
        params["thinking"] = thinking
    if effort:
        params["output_config"] = {"effort": effort}
    bound = worst_case_request(model, estimate_tokens([system, messages, tools]), max_tokens, advisor,
                               advisor_uses_left, batch=False)
    if not meter.try_reserve("anthropic", bound):
        raise CapReached("anthropic cap")
    t0 = time.time()
    try:
        with client().beta.messages.stream(betas=BETAS, **params) as s:
            final = s.get_final_message()
    finally:
        meter.release("anthropic", bound)
    usage = final.usage.model_dump(mode="json", exclude_none=True)
    iters = price_usage(model, usage, batch=False)
    adv = sum(1 for b in final.content if b.type == "server_tool_use" and b.name == "advisor")
    row = dict(ctx, role=role, model=model, advisor_model=advisor, batch=False,
               input_tokens=sum(i["input_tokens"] for i in iters), output_tokens=sum(i["output_tokens"] for i in iters),
               cost_usd=round(sum(i["cost_usd"] for i in iters), 8),
               cost_cap_usd=round(sum(i["cost_cap_usd"] for i in iters), 8), iterations=iters,
               latency_s=round(time.time() - t0, 3), stop_reason=final.stop_reason, advisor_calls=adv,
               message_id=final.id, sent_utc=now_utc())
    meter.record("anthropic", row)
    return final, row

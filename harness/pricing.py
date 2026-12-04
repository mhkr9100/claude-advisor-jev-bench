"""Price a Messages API response from its `usage`, and bound the worst case of a request before sending it.

With the advisor tool, `usage.iterations` lists executor ("message") and advisor ("advisor_message")
sub-inferences; each is billed at its own model's rates and the top-level usage covers executor tokens only
(advisor-tool.md, "Usage and billing", read 2026-12-04). When iterations are present every iteration is priced
and the top-level totals are ignored.
"""
from __future__ import annotations

from . import config as C


def rates(model: str, prompt_tokens: int):
    if model == C.HAIKU and prompt_tokens > C.HAIKU_LONG_THRESHOLD:
        return C.HAIKU_LONG
    return C.PRICES[model]


def _write_cost(it: dict, r) -> float:
    cc = it.get("cache_creation") or {}
    w5, w1 = cc.get("ephemeral_5m_input_tokens"), cc.get("ephemeral_1h_input_tokens")
    total = it.get("cache_creation_input_tokens") or 0
    if w5 is None and w1 is None:
        # no breakdown: price at the 1h rate (the higher one; the only TTL this harness requests)
        return total * r[2] / 1e6
    return ((w5 or 0) * r[1] + (w1 or 0) * r[2]) / 1e6


def price_usage(model: str, usage: dict, batch: bool) -> list[dict]:
    """One row per iteration: tokens, list-price cost, billing estimate and cap-meter cost (USD).

    cost_list_usd: at list prices.
    cost_usd:      billing estimate: list x 0.5 for every iteration of a batch request.
    cost_cap_usd:  what the cap meter counts: like cost_usd, except advisor iterations in a batch request are
                   counted at list price (the docs do not state that the batch discount covers them).
    """
    iters = usage.get("iterations") or [dict(usage, type="message")]
    rows = []
    for it in iters:
        typ = it.get("type") or "message"
        m = model if typ == "message" else (it.get("model") or model)
        inp = it.get("input_tokens") or 0
        cr = it.get("cache_read_input_tokens") or 0
        cw = it.get("cache_creation_input_tokens") or 0
        out = it.get("output_tokens") or 0
        r = rates(m, inp + cr + cw)
        lst = inp * r[0] / 1e6 + cr * r[3] / 1e6 + _write_cost(it, r) + out * r[4] / 1e6
        mult = C.BATCH_MULTIPLIER if batch else 1.0
        bill = lst * mult
        cap = lst if (batch and typ == "advisor_message") else bill
        rows.append({"type": typ, "model": m, "input_tokens": inp, "output_tokens": out, "cache_read_tokens": cr,
                     "cache_write_tokens": cw, "cost_list_usd": round(lst, 8), "cost_usd": round(bill, 8),
                     "cost_cap_usd": round(cap, 8)})
    return rows


def worst_case_request(model: str, est_prompt_tokens: int, max_tokens: int, advisor: str | None,
                       advisor_uses_left: int, batch: bool) -> float:
    """Upper bound on the cap-meter cost of one request: the prompt at the most expensive input class, every
    output token used, and every remaining advisor call reading the longest possible transcript, writing its full
    max_tokens, and forcing one more executor iteration that re-reads it."""
    mult = C.BATCH_MULTIPLIER if batch else 1.0
    longest = est_prompt_tokens + max_tokens
    r = rates(model, longest) if model != C.HAIKU else C.HAIKU_LONG
    cost = (est_prompt_tokens * max(r[0], r[2]) + max_tokens * r[4]) / 1e6 * mult
    if advisor and advisor_uses_left > 0:
        ra = C.HAIKU_LONG if advisor == C.HAIKU else C.PRICES[advisor]
        per = (longest * max(ra[0], ra[2]) + C.ADVISOR_MAX_TOKENS * ra[4]) / 1e6  # list price (cap meter)
        per += longest * max(r[0], r[2]) / 1e6 * mult                           # executor re-read
        cost += advisor_uses_left * per
    return cost


def estimate_tokens(obj) -> int:
    """Conservative token estimate for reservations only (about 3 characters per token, plus slack)."""
    import json
    return int(len(json.dumps(obj, default=str)) / 3) + 1500

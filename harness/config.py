"""Frozen benchmark configuration: models, set-ups, request settings, prices, caps.

Every third-party fact carries its source URL and the date it was read. Changing anything in this
file after the pre-registration commit requires a dated amendment commit (see PLAN.md, Amendments).
"""
from __future__ import annotations

# ---------------------------------------------------------------------------
# Models. IDs from the claude-api skill model table and the advisor-tool docs (read 2026-12-04).
# ---------------------------------------------------------------------------
HAIKU = "claude-haiku-5-5"
SONNET = "claude-sonnet-5-5"
OPUS = "claude-opus-5-5"
FABLE = "claude-fable-5-2"
MODELS = [HAIKU, SONNET, OPUS, FABLE]
SHORT = {HAIKU: "haiku", SONNET: "sonnet", OPUS: "opus", FABLE: "fable"}

# Valid executor -> advisor pairs among these four models.
# Source: https://platform.claude.com/docs/en/agents-and-tools/tool-use/advisor-tool.md, "Model compatibility"
# (read 2026-12-04): Haiku 5.5 accepts Haiku 5.5, Sonnet 5.5, Opus 5.5, Fable 5.2; Sonnet 5.5 accepts Sonnet 5.5,
# Opus 5.5, Fable 5.2; Opus 5.5 accepts Opus 5.5, Fable 5.2; Fable 5.2 accepts Fable 5.2 (and Mythos 5.2).
PAIRS = [
    (HAIKU, HAIKU), (HAIKU, SONNET), (HAIKU, OPUS), (HAIKU, FABLE),
    (SONNET, SONNET), (SONNET, OPUS), (SONNET, FABLE),
    (OPUS, OPUS), (OPUS, FABLE),
    (FABLE, FABLE),
]


def setup_id(executor: str, advisor: str | None, jev: bool) -> str:
    s = SHORT[executor]
    if advisor:
        s += "+adv-" + SHORT[advisor]
    if jev:
        s += "+jev"
    return s


def all_setups() -> list[dict]:
    """The 28 set-ups in canonical order; `code` is the short id used in batch custom_ids."""
    out = []
    for jev in (False, True):
        for m in MODELS:
            out.append({"id": setup_id(m, None, jev), "executor": m, "advisor": None, "jev": jev})
    for jev in (False, True):
        for e, a in PAIRS:
            out.append({"id": setup_id(e, a, jev), "executor": e, "advisor": a, "jev": jev})
    for i, s in enumerate(out):
        s["code"] = f"s{i:02d}"
        s["kind"] = ("advisor+jev" if s["jev"] else "advisor") if s["advisor"] else ("solo+jev" if s["jev"] else "solo")
    assert len(out) == 28 and len({s["id"] for s in out}) == 28
    return out


SETUPS = all_setups()
SETUP_BY_ID = {s["id"]: s for s in SETUPS}
SETUP_BY_CODE = {s["code"]: s for s in SETUPS}

# ---------------------------------------------------------------------------
# Executor request settings (identical for every set-up that uses the model, both tracks).
# thinking: adaptive. Opus 5.5 and Fable 5.2 cannot disable it; adaptive is the default on all four
#   (claude-api skill SKILL.md "Thinking & Effort"; effort.md read 2026-12-04).
# effort: each model's documented API default, sent explicitly. Source: https://platform.claude.com/docs/en/
#   build-with-claude/effort.md (read 2026-12-04): "Most Claude models default to high effort ... Claude Opus 5.5
#   and Claude Haiku 5.5 default to medium."
# max_tokens: 64,000 per request. Source: https://platform.claude.com/docs/en/about-claude/models/
#   optimizing-for-cost-and-intelligence.md (read 2026-12-04): "Raise max_tokens to 64,000: in Anthropic's tests
#   only 7 of about 18,000 turns were longer". All four models accept it (128K output cap).
# No temperature/top_p (rejected on these models). No server-side `fallbacks` (not allowed in batches, and a
#   fallback would swap the model under test). No task budgets, no context editing.
# ---------------------------------------------------------------------------
EFFORT = {FABLE: "high", OPUS: "medium", SONNET: "high", HAIKU: "medium"}
EXECUTOR_MAX_TOKENS = 64000
THINKING = {"type": "adaptive"}

# Executor prompt caching, per track (same for every set-up):
#  Track 1 (micro): none. Runs are 1-3 requests whose consecutive requests are separated by a batch
#   turnaround (often > 5 minutes), and no prefix of >= 512 tokens is shared across set-ups (tools and system
#   differ by set-up), so a cache write would rarely be read; see PLAN.md "Caching" for the arithmetic.
#  Track 2 (depth): automatic caching with the 1-hour TTL on every request. Source: batch-processing.md
#   (read 2026-12-04): "Because batches can take longer than 5 minutes to process, consider using the 1-hour
#   cache duration"; prompt-caching.md: automatic caching = top-level cache_control.
EXECUTOR_CACHE = {1: None, 2: {"type": "ephemeral", "ttl": "1h"}}

# Per-run request limits (a safety stop, never expected to bind on Track 1).
MAX_REQUESTS = {1: 12, 2: 40}

# ---------------------------------------------------------------------------
# Advisor tool: one configuration for all 20 advisor set-ups and both tracks.
# Source: advisor-tool.md (read 2026-12-04):
#  - max_uses: per turn; a run is one turn here (every later request ends with tool_result blocks only).
#    Set to 3: the suggested consultation prompt targets "around two to three calls for each task".
#  - max_tokens: 2048, the documented "Recommended starting point" (mean advisor output ~630-840 tokens,
#    ~0% truncated in Anthropic's test).
#  - caching: off. "Enable caching only for conversations where you expect three or more advisor calls";
#    with max_uses 3 the expected count is below 3.
# Beta header advisor-tool-2026-03-01 on every request of an advisor set-up.
# ---------------------------------------------------------------------------
ADVISOR_BETA = "advisor-tool-2026-03-01"
ADVISOR_TOOL_TYPE = "advisor_20260301"
ADVISOR_MAX_USES = 3
ADVISOR_MAX_TOKENS = 2048


def advisor_tool(advisor_model: str) -> dict:
    return {"type": ADVISOR_TOOL_TYPE, "name": "advisor", "model": advisor_model,
            "max_uses": ADVISOR_MAX_USES, "max_tokens": ADVISOR_MAX_TOKENS}


# ---------------------------------------------------------------------------
# Jev (TypeSafe System One), a client-side tool forwarded by the harness.
# Endpoint and schema: https://api.typesafe.ai/openapi.json (v0.2.0, read 2026-12-04).
# Model pinned to the versioned id: https://docs.typesafe.ai/models.md (read 2026-12-04): jev-1.14.0,
#   $0.042 per million input tokens, output tokens free, 64k per-request / 32k per-question context.
# ---------------------------------------------------------------------------
JEV_URL = "https://api.typesafe.ai/v1/systemone"
JEV_MODEL = "jev-1.14.0"
JEV_USD_PER_MTOK_INPUT = 0.042
JEV_TOOL = {
    "name": "ask_jev",
    "description": (
        "Ask Jev (TypeSafe), a fast decision model, a typed question about some state: "
        "choice, noul (yes-probability) or score. Returns calibrated probabilities."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "state": {
                "description": "The content the question is about: text, or a JSON object with named fields.",
                "anyOf": [{"type": "string"}, {"type": "object"}],
            },
            "question": {"type": "string", "description": "The question (or statement, for noul)."},
            "type": {"type": "string", "enum": ["choice", "noul", "score"]},
            "criteria": {
                "description": (
                    "choice: object mapping option names to descriptions; "
                    "score: ordered list (2-10) of level descriptions, lowest first; "
                    "noul: optional object with 'true' and 'false' descriptions."
                ),
                "anyOf": [{"type": "object"}, {"type": "array", "items": {"type": "string"}}],
            },
        },
        "required": ["state", "question", "type"],
    },
}

# ---------------------------------------------------------------------------
# Prices, USD per million tokens, list (standard) prices.
# Source: https://platform.claude.com/docs/en/about-claude/pricing.md (read 2026-12-04).
# Columns: input, 5m cache write, 1h cache write, cache read, output.
# Haiku 5.5 is priced by prompt length (input + cache read + cache write) per request (> 100k = long rates).
# Batch API: 50% off every token of a request, including cached ones (pricing.md "Batch processing";
#   optimizing-for-cost-and-intelligence.md "Batch work that can wait"). The docs do not name advisor
#   iterations explicitly, so the cap meter prices advisor iterations at list price (conservative) while the
#   billing estimate applies the batch discount to them too; both are recorded per call.
# ---------------------------------------------------------------------------
PRICES = {
    FABLE: (8.00, 10.00, 16.00, 0.20, 40.00),
    OPUS: (4.00, 5.00, 8.00, 0.20, 20.00),
    SONNET: (2.00, 2.50, 4.00, 0.10, 10.00),
    HAIKU: (0.10, 0.125, 0.20, 0.01, 0.50),
}
HAIKU_LONG = (0.50, 0.625, 1.00, 0.05, 2.50)
HAIKU_LONG_THRESHOLD = 100_000
BATCH_MULTIPLIER = 0.5

# ---------------------------------------------------------------------------
# Spend caps (separate meters), set by Hemanth 2026-12-04.
# Anthropic: the account limit is $79.00; no request is submitted unless metered spend plus the worst-case
#   cost of everything in flight stays at or below $77.00.
# TypeSafe: $5.00.
# ---------------------------------------------------------------------------
ANTHROPIC_LIMIT = 79.00
ANTHROPIC_STOP_AT = 77.00
TYPESAFE_STOP_AT = 5.00

# Round gate (harness/runner.py): round 1 starts only if the headroom covers the central round-1 estimate from
# scripts/sizing.py (cap-meter pricing); rounds 2-3 only if it covers 1.10 x the largest measured core-task cost of an
# earlier round.
ROUND1_PROJECTION_USD = 64.13
ROUND1_PROJECTION_JEV_USD = 0.05
ROUND_GATE_MARGIN = 1.10
# Amendment A2: the order changed at this time (runner stopped). Runs whose first request was sent before it, and
# calls in batches submitted before it, carry pre_amendment = true / phase = "pre_A2".
A2_CUTOFF_UTC = "2026-12-04T22:21:43Z"
# Breadth round projection: sizing central breadth cost (round-1 total minus core, scripts/sizing.py) scaled by the
# measured / estimated ratio of round-1 core cost.
SIZING_CENTRAL_CORE_USD = 35.84
SIZING_CENTRAL_BREADTH_USD = 28.29

# ---------------------------------------------------------------------------
# Run parameters.
# ---------------------------------------------------------------------------
ROUNDS = 4  # core rounds 1-3, then the breadth round 4 (amendment A2)
SHUFFLE_SEED = 20261204          # submission order of runs within a round
BATCH_MAX_REQUESTS = 400         # requests per submitted batch (chunk)
POLL_SECONDS = 30
COLLECT_SECONDS = 20             # wait this long for more ready requests before submitting a chunk
TOOL_TIMEOUT_S = 120
TOOL_WORKERS = 8
BATCH_RETRIES = 3                # re-submissions of an errored/expired batch item
STOP_SUBMITTING_UTC = "2026-12-06T19:00:00Z"  # wall-clock stop: no new requests after this (deadline 23:00 UTC)


# ---------------------------------------------------------------------------
# Hard extension (amendment A4, 2026-12-05; designed after the main results showed a ceiling).
# 14 non-Jev set-ups, 4 harder tasks (tasks/hard), up to 3 rounds, separate data dir data/hard_ext/.
# The cap meter counts ALL spend (main run + plumbing + extension). No new request is admitted unless total metered
# spend + in-flight bounds <= HARD_STOP_AT ($75.00 = the $77 stop minus a $2 margin).
# Round 1 projection (cap meter) = 3 x the main run's measured cap-meter cost of the counterpart tasks for these 14
# set-ups: 3 x (2 x s4_core $0.423 + s7_core $0.843 + d1_ops_long $0.704) = $7.18. Rounds 2-3: 1.10 x the largest
# measured round cost of the extension.
# ---------------------------------------------------------------------------
HARD_STOP_AT = 75.00
HARD_ROUNDS = 3
HARD_ROUND1_PROJECTION_USD = 7.18
PHASE_OVERRIDE = None  # set to "hard_ext" by the runner for the extension

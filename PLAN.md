# Pre-registration: Claude models alone, with Jev, with an advisor, and with both, across the software lifecycle

Pre-registered 2026-12-04, before any paid benchmark call. The commit that adds this file is the pre-registration.
Any later change is a dated entry under "Amendments", committed before the runs it affects. If a check proves
wrong, both scores are reported; nothing is fixed silently.

Owner: Hemanth. Harness, tasks and this plan were written by Claude agents (Claude Code, model Claude Opus 5.5)
working for him. He approved the design ("GO").

## 1. Question

Across real development work, step by step, which works best:

- a model alone;
- a model with Jev available;
- a model with an advisor;
- a model with an advisor and Jev?

The criteria, in order, are quality, then cost, then tokens, then time.

## 2. The 28 set-ups (exact)

Models: Haiku `claude-haiku-5-5`, Sonnet `claude-sonnet-5-5`, Opus `claude-opus-5-5`, Fable `claude-fable-5-2`.

| kind | set-ups |
|---|---|
| solo (4) | haiku, sonnet, opus, fable |
| solo + Jev (4) | haiku+jev, sonnet+jev, opus+jev, fable+jev |
| advisor (10) | haiku+adv-haiku, haiku+adv-sonnet, haiku+adv-opus, haiku+adv-fable, sonnet+adv-sonnet, sonnet+adv-opus, sonnet+adv-fable, opus+adv-opus, opus+adv-fable, fable+adv-fable |
| advisor + Jev (10) | the same 10 pairs, each with +jev |

- Every advisor pair is valid per https://platform.claude.com/docs/en/agents-and-tools/tool-use/advisor-tool.md,
  "Model compatibility" (read 2026-12-04).
- Set-up ids and short codes (`s00`..`s27`) are defined in `harness/config.py`.

## 3. Design (approved "hybrid" plan; order amended by A2)

| tier | tasks | rounds |
|---|---|---|
| core | 1 short hard task per lifecycle step (9: `s1_core` .. `s9_core`) + 1 long multi-step task of about 8 tool turns (`d1_ops_long`) | 1, 2, 3 |
| breadth | a second, different short hard task per step (9: `s1_breadth` .. `s9_breadth`) | once, in the breadth round (round 4 in the data), last, only if the round gate admits it |

**Order (amendment A2, 2026-12-04):**

1. Round 1: core, 10 tasks x 28 set-ups = 280 runs.
2. Round 2: core.
3. Round 3: core.
4. Breadth round: 9 tasks x 28 set-ups = 252 runs, run once.

- **Earlier order:** the pre-registration first ran breadth in round 1, alongside core. A2 records why and how the
  order changed. Breadth runs that had already started before A2 are kept, and each breadth cell still has exactly
  one run per set-up.
- **Why this design:** the first approved plan (5 short tasks per step plus 2 long tasks, all run 3 times) did not
  fit the cap by arithmetic. The harness author stopped before any paid call. Hemanth then chose this design with
  the recorded procedure in `decision/`.

## 4. Prompts and tools

Every prompt and tool description is in `PROMPTS.md`, verbatim. That file is generated from the frozen code by
`scripts/dump_prompts.py`.

**System prompt order.** Each run's system prompt is built from these parts, in this order:

1. **Advisor set-ups only:** Anthropic's suggested consultation prompt, verbatim. It is the timing block followed by
   the advice-handling block, from advisor-tool.md, "Best practices > Prompting for coding and agent tasks >
   Suggested system prompt for coding tasks" (read 2026-12-04). It comes first, as the docs instruct. The check that
   it matches the doc text character for character was run when this plan was written.
2. **Every set-up:** one fixed base paragraph (`BASE_SYSTEM`).
3. **Jev set-ups only:** one fixed, neutral sentence: "You also have the ask_jev tool: Jev (TypeSafe) is a fast
   decision model that answers a typed question (choice, noul or score) about state you send, with calibrated
   probabilities."
4. **Task text:** the task's own system text, if any. Only the step-9 policy uses it.

**Jev tool description.** "Ask Jev (TypeSafe), a fast decision model, a typed question about some state: choice,
noul (yes-probability) or score. Returns calibrated probabilities." Whether and when to call it is the model's
choice.

**Why the consultation prompt.** Anthropic measured that executors rarely consult when not asked. The cost guide
reports that one pairing consulted on none of 198 GPQA questions when no system prompt asked it to.

**Not used** (one fixed prompt for all executors):

- the "Alternative system prompt for Haiku";
- the Opus "increase advisor calls" checkpoint;
- the mid-conversation Haiku nudge;
- the "(Advisor: keep your guidance under 80 words)" line. Hemanth rejected all advisor cost levers.

**Missing submission.** If a run ends its turn without calling the task's submit tool, one fixed reminder is sent,
once (`SUBMIT_NUDGE`).

## 5. Model, advisor, batch and caching settings

### Executor settings

These are the same for every set-up that uses the model, on both tracks.

| model | thinking | effort (documented default) | max_tokens per request |
|---|---|---|---|
| Haiku 5.5 | adaptive | medium | 64,000 |
| Sonnet 5.5 | adaptive | high | 64,000 |
| Opus 5.5 | adaptive | medium | 64,000 |
| Fable 5.2 | adaptive | high | 64,000 |

- **Effort:** each model's documented default per https://platform.claude.com/docs/en/build-with-claude/effort.md
  (read 2026-12-04), sent explicitly.
- **max_tokens:** 64,000, per optimizing-for-cost-and-intelligence.md: "Raise max_tokens to 64,000: in
  Anthropic's tests only 7 of about 18,000 turns were longer".
- **Not set:** no temperature, no server-side fallbacks (not allowed in batches, and a fallback would swap the model
  under test), no task budget, no context editing.
- **Thinking blocks** are passed back unchanged on every request.

### Advisor

The same configuration for all 20 advisor set-ups and both tracks:
`{"type": "advisor_20260301", "name": "advisor", "model": <advisor id>, "max_uses": 3, "max_tokens": 2048}`, with
header `anthropic-beta: advisor-tool-2026-03-01`.

- **`max_uses` 3:** the docs' suggested prompt targets "around two to three calls for each task". A run is one turn,
  because every later request carries only tool results, so the cap applies per run. The one exception: after the
  submit reminder, a new turn starts.
- **`max_tokens` 2048:** the documented "Recommended starting point". It gives a mean advisor output of about
  630–840 tokens, with about 0% truncated.
- **Advisor caching off:** the docs say "Enable caching only for conversations where you expect three or more
  advisor calls".
- **Encrypted advice:** every advisor model here returns `advisor_redacted_result`, so the advice text cannot be read
  by anyone, including us. We log the number of advisor calls, each call's tokens and cost (from `usage.iterations`),
  and each result's type and stop reason.

### Batch API

Every request is sent through the Message Batches API at 50% of list prices. The docs confirm the advisor tool is
supported in batches: batch-processing.md says "Tool use, including all server tools (... advisor ...)".

- **Multi-turn runs:** each turn's requests are sent together. The runner collects every run that is ready for its
  next request and submits them as one batch of at most 400 requests. When a batch ends, its results are applied, the
  tools run, and the next batch is built.
- **Beta header:** `advisor-tool-2026-03-01` is sent on every batch. It only enables the advisor tool type.
- **Fallback:** if Batch proves unworkable for some part, that part will use synchronous standard-price calls. That
  would be recorded as a dated amendment and flagged per call (`batch=false`).

### Executor prompt caching

- **Track 1 (short tasks): none.** Runs are 1–5 requests. Consecutive requests of a run are separated by a batch
  turnaround, often longer than 5 minutes. A 1-hour cache write costs 2x the input price and would be read at most a
  few times. With 1–2 requests, as on most short tasks, caching costs more than it saves. No prefix of 512 or more
  tokens is shared across set-ups, because tools and system prompt differ by set-up and caches are per model.
- **Track 2 (long task): automatic caching**, with `cache_control: {"type": "ephemeral", "ttl": "1h"}` on every
  request. Batch docs: "consider using the 1-hour cache duration". The long task's 8 or more requests reuse the
  growing prefix.
- This is a cost decision made by arithmetic, the same for every set-up, and it does not change what any model
  sees. The free count_tokens endpoint accepted the Track 2 request shape, including `cache_control`, `thinking` and
  `output_config`, on 2026-12-04.

## 6. Tasks, sources and licences

| id | step | source | what it is | scoring |
|---|---|---|---|---|
| s1_core / s1_breadth | 1 requirements intake | custom | message threads with superseded decisions, a reversal, an owner's later correction, an unapproved draft, open decisions; fill a form | exact per field; score = fields correct / 8 |
| s2_core / s2_breadth | 2 data analysis | custom (seeded synthetic CSVs) | claims total in USD for February by local date with edits, FX gaps, mixed currencies / median first-response time and repeat customers with id normalisation | exact (Q2 total and median ±0.01); score = answers correct / 2 |
| s3_core / s3_breadth | 3 spec and acceptance criteria | custom | give the exact expected outputs for 8 acceptance cases whose PM draft misread rules (compensation rules / baggage fees) | case correct only if every output is exact; score = cases / 8 |
| s4_core / s4_breadth | 4 implementation | **public: Aider polyglot benchmark (Exercism Python, MIT)**, exercises `wordy`, `affine-cipher` (seeded draw) | implement from instructions; hidden official tests, run at most twice (Aider protocol) | score = official tests passed / all |
| s5_core / s5_breadth | 5 testing | custom | write a pytest suite that passes on the correct module and catches hidden mutants (17 / 9) | score = mutants detected / all (0 if the suite fails on the correct module) |
| s6_core / s6_breadth | 6 code review | custom | review a module against its rules; 3 planted defects each plus correct-but-suspicious decoys; false alarms penalised | F1 of line-anchored findings (span ≤ 6 lines, anchor ±1, bipartite matching) |
| s7_core / s7_breadth | 7 fix and re-review | custom | fix a module after 3 real review comments / bug reports and decline a 4th that contradicts the rules | hidden acceptance tests (8 each) + 1 re-review requirement; score = passed / 9 |
| s8_core / s8_breadth | 8 docs and release | custom | release metadata from a git log, versioning policy and calendar / a rollback runbook from a policy, flags and migrations | exact per field (4) / exact step sequence (score = LCS / longer length) |
| s9_core / s9_breadth | 9 operations | custom | support ticket on a small airline database with tools and a written policy; **no simulated customer** (the ticket states everything) | exact final database state (reservations, vouchers, flights) vs the reference actions; 1 or 0 |
| d1_ops_long | long multi-step (operations) | custom | one ticket, five requests across four reservations (rebooking after an airline cancellation, partly-free bags, a compensation claim, a forbidden cancellation, another customer's booking); about 8 tool turns | exact final database state; 1 or 0 |

- **Custom tasks:** every task except step 4 was written for this benchmark. They reuse one fictional domain,
  Pelican Coast Airlines.
- **Step 4 exercises:** the step-4 exercises are copied unchanged from
  https://github.com/Aider-AI/polyglot-benchmark at commit 7e0611e77b54e2dea774cdc0aa00cf9f7ed6144f. Each
  instructions file is `.docs/instructions.md` followed by `.docs/instructions.append.md`. Exercise content is
  copyright Exercism and used under the MIT licence; see `tasks/micro/data/polyglot/NOTICE.md`.
- **Seeded draw:** `random.Random(20261204).sample(sorted(<34 exercises>), 6)` gives wordy, affine-cipher,
  rest-api, …. The first two are used.

## 7. Frozen checks

- **Where checks live:** each task's grader is in `tasks/micro/s<step>.py`, `tasks/depth/d1_ops_long.py` and
  `tasks/ops_env.py`. Hidden tests, mutants and reference implementations are under `tasks/micro/data/` and
  `tasks/_domain/`. Models never see them.
- **Validation:** `scripts/validate_checks.py` checks every task before any paid run:
  - the gold solution must score exactly 1.0;
  - the empty submission on the untouched workspace must score below 1.0;
  - every listed plausible wrong solution must score below 1.0. These are built from the traps, for example the
    PM's draft, a missed footer, a refund to card, or a bag charged.
- **Result:** 78/78 validations pass. See `data/check_validation.json`.
- **Correct answer:** a run whose score is exactly 1.0.

## 8. Sizing arithmetic (no pilot, no tuning)

- **Prompt sizes** are exact: first-request input tokens from the free count_tokens endpoint, in
  `data/sizing_token_counts.json`. The four models gave identical counts. Adding the advisor (prompt blocks plus
  tool definition) adds 1,301 tokens; adding Jev (sentence plus tool) adds 395.
- **Advisor output** is documented: a mean of 630–840 tokens per call at `max_tokens` 2048. The high scenario uses
  1,400.
- **Assumptions** cover what the docs do not give for these tasks:
  - requests per run: 1 for tasks without client tools; 3 for s2, s4, s5, s7; 5 for s9; 8 for the long task;
  - tool-result tokens per request: 0–700;
  - executor output per request (thinking plus text plus tool inputs);
  - consults per advisor run;
  - Jev calls per Jev run, each adding one request.

| scenario | executor output per request (H / S / O / F) | consults per advisor run | advisor output | Jev calls per Jev run |
|---|---|---|---|---|
| low | 400 / 800 / 500 / 800 | 1.0 | 630 | 0.3 |
| central | 900 / 1,800 / 1,100 / 1,800 | 1.5 | 840 | 0.5 |
| high | 1,800 / 3,500 / 2,200 / 3,500 | 2.5 | 1,400 | 1.0 |

**Formula** (`scripts/sizing.py`):

- **Short tasks:** each request is billed for its full context, with no caching. The context grows by output plus
  tool result per request.
- **Long task:** each request writes its new tokens at the 1-hour write price and reads the earlier prefix.
- **Each consult** reads the transcript at the time of the call, half-way through the run on average, plus about
  500 tokens of advisor system prompt. It writes the advisor output and forces one more executor iteration that
  re-reads the prompt.
- **Pricing:** Batch, 50%.
- **Cap-meter:** advisor iterations are priced at list (undiscounted), because the docs do not say the Batch discount
  covers them. The billing estimate discounts them too.

| scenario | round 1 (19 tasks) cap / bill | round 2 (10 tasks) | round 3 | total cap-meter | total billing est. |
|---|---|---|---|---|---|
| low | $32.27 / $24.31 | $18.13 / $13.75 | $18.13 / $13.75 | $68.54 | $51.81 |
| central | $64.13 / $48.77 | $35.84 / $27.39 | $35.84 / $27.39 | $135.81 | $103.55 |
| high | $132.11 / $95.42 | $73.51 / $53.37 | $73.51 / $53.37 | $279.13 | $202.16 |

- **Per-task breakdown:** in `data/sizing.json`.
- **Columns under A2:** the "round 1" column above is the pre-A2 round 1 (core + breadth). Under the A2 order, each
  core round costs $35.84 at central (low $18.13, high $73.51). The breadth round costs $28.29 at central, which is
  the round-1 total minus core ($14.14 low, $58.60 high).
- **Round 1 fits** at every scenario except high: central $35.84, at most the $77 stop.
- **Expected outcome at central cost under A2:**
  - Core rounds 1 and 2 run, at $71.68.
  - Round 3 needs 1.10 x $35.84 = $39.42 but would have about $5.30 left, so the gate refuses it.
  - The breadth round needs about $31 and is refused too.
  - So: core run about twice, with little or no breadth. At the low scenario, all three core rounds ($54.39) and part
    of breadth fit.
- **Measured so far (A2):** core costs measured before A2 ran below the central estimate (see A2).
- **Pre-A2 statement:** the pre-registration said that, under the old order, rounds 2 and 3 would likely not run at
  central cost. That was reported to Hemanth, who chose A2.
- **Jev:** a few hundred thousand input tokens at most, about $0.01, far under its $5.00 cap.

## 9. Rounds, caps and equal data

### Caps

There are two separate meters: Anthropic stops at $77.00 metered (the account limit is $79); Jev stops at $5.00.

- **Pricing:** every call is priced from its `usage`, including advisor iterations at the advisor's rates, using
  the official prices (`harness/config.py`).
- **What counts:** the cap meter counts advisor iterations of batch requests at list price. The disclosed plumbing
  check counts against both caps.

### Admission rule

This rule is in `harness/meter.py`.

- **The test:** a batch is submitted only if
  metered spend + bound(all requests in flight) + bound(new requests) ≤ $77.00.
- **The bound on one request:** the prompt at the highest input price, plus output tokens at the output price, plus
  every remaining advisor call. Each remaining advisor call is assumed to read the longest possible transcript at
  list price, write 2,048 tokens, and force an executor re-read.
- **Output tokens in the bound:** 16,000 while the remaining headroom is above $15, and the full 64,000 once it is
  not.
- **Effect:** in-flight batches cannot take spend past the stop, because a submitted batch cannot be stopped per
  request.

### Order

- Rounds run in sequence. Round r+1 starts only after every run of round r has finished.
- Within a round, runs are ordered task by task (step 1..9 core, the long task, then step 1..9 breadth). Within a
  task, the 28 set-ups are shuffled with `random.Random(20261204 * 10 + round)`.
- When the admission rule cannot admit everything, earlier tasks go first, so whole (round, task) cells finish
  first.

### Round gate (pre-registered)

A round starts only if the remaining Anthropic headroom covers the round's projected cost:

- **Round 1:** the central sizing estimate, $64.13.
- **Rounds 2 and 3:** 1.10 x the largest measured cap-meter cost of the core tasks in any earlier round.
- **Breadth round (A2):** 1.10 x the sizing central breadth cost ($28.29), scaled by the ratio of measured to
  estimated round-1 core cost (measured / $35.84).

The same rule applies to the Jev meter.

### Equal data

Every set-up always keeps equal complete runs. The analysis uses only cells in which all 28 set-ups finished:
(round, task) cells for core tasks, and task cells (one run per set-up, whatever round) for breadth tasks. If money runs out mid-round, the unfinished cells are excluded for every set-up and listed in
`data/incomplete_units.jsonl`.

### Errors are never scored

- **Halt rule:** a request that fails without a retryable cause, or still fails after 3 retries, halts the runner.
  A retryable cause is overloaded, API error, rate limit, timeout, expired or canceled. An exception in the harness
  or in a grader also halts it.
- **What happens to the run:** it is marked blocked. Its state is kept. No score and no `runs.jsonl` row are
  written.
- **Resuming:** after the cause is understood, the operator resumes with `--unblock`, and an amendment records it if
  any code changed.
- **What is scored:** a model's refusal, and a response that reaches `max_tokens`, are model outcomes. They are
  scored as they stand.

### Admission stop

When the first request in order does not fit under the admission rule, no later request is admitted in its place.
This keeps the task order, so the runner may stop a few dollars short of $77.

### Wall-clock stop

No request is submitted after 2026-12-06 19:00 UTC. Runs still unfinished then are listed in
`data/incomplete_units.jsonl` and excluded under the equal-data rule.

### Restarts

The runner is detached and resumable (`nohup`). It keeps a per-call ledger. A run interrupted mid-way continues
from its saved state; a submitted batch is polled again, never re-sent.

## 10. Scoring rules (defined in advance)

Primary data:

- **Core score:** a set-up's core score on a step is the mean of its scores on that step's core task over the
  complete rounds. The run-to-run range (min–max) is reported with it.
- **Breadth score:** the score of the single breadth run, reported next to the core score.
- **Long task:** reported as its own row ("long").

Rules:

1. **Best set-up for quality, per step:** the highest mean core score. Set-ups with the same highest mean are
   reported as tied. Breadth results are shown next to it, and a combined per-step score (the mean of the core mean
   and the breadth score) is also reported, as a secondary.
2. **Best value:** cost per correct answer. That is the set-up's total billing-estimate cost on that step's tasks,
   summed over its complete runs, divided by the number of those runs that scored exactly 1.0. It is undefined if
   none did. The best value per step is the lowest cost per correct answer, reported for the core task (primary)
   and for core plus breadth (secondary).
3. **Uninformative step:** a step is flagged uninformative if the best solo set-up (haiku, sonnet, opus or fable
   alone, without Jev) has a mean core score of 95% or more there. Rankings on flagged steps are still shown but are
   not used in conclusions.
4. **Consult and Jev rates:**
   - consult rate: the share of runs of advisor set-ups that called the advisor at least once;
   - Jev rate: the share of runs of Jev set-ups that called `ask_jev` at least once;
   - also reported: calls per run, and advisor tokens and cost per run.
5. **Tokens and time:**
   - reported: executor and advisor input, output and cache tokens per run;
   - time: wall time from first submission to finish. It includes batch queueing, so it does not measure model
     speed. Requests per run and output tokens are reported as effort measures.
6. **Overall:**
   - a mean core score per set-up across the 9 steps, plus the long task as a separate row;
   - the four-way question answered per model: alone vs +Jev vs +advisor (best and each pair) vs +advisor+Jev.
7. **No tuning:**
   - no task, prompt, setting or check is changed after seeing any result;
   - any change is a dated amendment that applies only to runs after it;
   - if a check proves wrong, both the original and the corrected scores are reported.

## 11. What was dropped and what is disclosed

- **τ²-bench dropped.** Its airline domain needs a simulated customer: a second LLM on every turn of every run. The
  budget could not carry that across 28 set-ups and 3 rounds. The adapter that was built is published unused in
  `tau2_adapter/` (see its README). Step 9 uses custom tickets instead.
- **Plumbing check.** One throwaway Batch request (Haiku 5.5 + Haiku 5.5 advisor + ask_jev) plus its one Jev call
  verify the `usage.iterations` parse, that the advisor works inside a batch, and the Jev round trip. It is sent
  after this plan is pushed and before any counted run. It is logged separately in `data/plumbing_check/`, never
  counted in results, and its spend counts against the caps.
- **Design decision.** The decision procedure in `decision/` used a few Jev calls made by the coordinating agent,
  not by the harness, before this plan. Their cost, a few thousand input tokens, is outside the benchmark's Jev
  ledger.
- **Limits:**
  - Claude models only;
  - advice is encrypted and unreadable;
  - 17 of 19 tasks are custom;
  - one fictional domain;
  - short tasks are small by design;
  - consult prompting is used in every advisor set-up;
  - results hold to our knowledge, as of December 2026.

## 12. Deadline

All runs done and pushed by 2026-12-06 23:00 UTC. Whatever is complete then is published under the equal-data rule.

## Amendments

### A1 — 2026-12-04, before round 1 (no counted run affected)

1. **Plumbing check took two requests.** The executor called the advisor and `ask_jev` in the same response.
   - In that case the advisor runs at the start of the next request (advisor-tool.md, "Resuming a paused turn"), so
     the first response had no `usage.iterations`.
   - To verify the parse, the same throwaway conversation was continued with exactly one more request carrying the
     Jev tool result. That request returned an `advisor_message` iteration (claude-haiku-5-5, 3,638 input and 352
     output tokens) and an `advisor_redacted_result`.
   - Totals: two Batch requests and one Jev call (noul 0.82), at a cost of about $0.0008 (cap meter) and $0.00001.
   - The data is in `data/plumbing_check/`. It is not counted in results, but it is counted against the caps.
2. **Harness fix found by the plumbing check.** `BatchBackend.results()` read the raw results stream without calling
   `read()` first. It is fixed in `harness/api.py`. No treatment, prompt, setting or check changed.
3. **New script.** `scripts/status.py` was added. It is a read-only progress summary.
4. **Observed Batch turnaround.** The first plumbing batch ended 52 seconds after creation.

### A2 — 2026-12-04, 22:21 UTC: run the core repeats first (Hemanth's decision)

**Decision.**

- **What changed:** the run order. Rounds 1, 2 and 3 now run the 10 core tasks. The 9 breadth tasks run once, last,
  in a breadth round (round 4 in the data), only if the round gate admits it.
- **Why:** Hemanth decided on 4 Dec to prioritise run-to-run repeats. Repeats were the credibility criterion weighted
  highest (0.30) in the decision record in `decision/`.
- **The trigger:** the pre-registered sizing showed that, under the old order, the core repeats would probably not be
  affordable.
- **Expected outcome at central cost:** core run about twice, with little or no breadth (section 8).
- **Not changed:** tasks, prompts, settings, checks and set-ups.

**What ran before the change.** Round 1 under the old order (core + breadth in one round) ran from 21:42:48 to
22:21:43 UTC, when the runner was stopped:

- **Requests sent:** 714 requests in 8 benchmark batches (the plumbing check is not included).
- **Spend at the stop:** $13.50 on the cap meter, $11.26 billing estimate; Jev $0.
- **Core cells complete for all 28 set-ups:** s1_core, s2_core, s3_core, s4_core, s5_core, s6_core, s8_core.
- **Core cells partial:**
  - s7_core: 25 of 28 finished;
  - s9_core and d1_ops_long: in progress, none finished.
- **Breadth:**
  - 9 s1_breadth runs finished;
  - 33 breadth requests sent in all (28 for s1_breadth, 5 for s2_breadth).
- **In flight at the stop:** one batch (`msgbatch_01BVqqrBuujPAmg5g91rB211`) of 83 requests (28 s9_core, 28
  d1_ops_long, 19 s1_breadth, 5 s2_breadth, 3 s7_core). Its results are collected and logged when the runner
  resumes.

**Treatment of those results.**

- **Nothing re-run or discarded:** every result above is kept and labelled with its timestamps. No result was re-run
  or discarded because of its outcome.
- **What continues:** runs already started finish under the same settings, because they are paid. That includes the
  started breadth runs, which count toward their breadth cells. No new breadth run starts before the breadth round.
- **Breadth round:** set-ups that already have a finished breadth run are not run again.
- **Labels:**
  - `runs.jsonl` and `calls.jsonl` carry `pre_amendment` (true/false) and `phase` (`pre_A2` / `post_A2`);
  - a run is `pre_A2` if its first request was sent before 22:21:43 UTC;
  - a call is `pre_A2` if its batch was submitted before then;
  - rows written before the flag existed were annotated by `scripts/annotate_phase.py`, which adds only these two
    fields.
- **Analysis:** the analysis can separate the phases. The pre-registered analysis pools them, because the treatment
  of every run is identical.

**Code changes.**

- `tasks/__init__.py`: the round assignment.
- `harness/runner.py`: loading already-started runs, skipping breadth pairs already done, and the breadth-round gate.
- `harness/config.py`: rounds = 4, the A2 cutoff, the breadth projection.
- `harness/agent.py`, `harness/records.py`: the phase flags.
- `scripts/report.py`: breadth cells span rounds.
- `scripts/annotate_phase.py`: new.

### A3 — 2026-12-05, after all runs: analysis additions only (no run affected)

- **Primary analysis:** the pre-registered analysis (section 10) is unchanged and is reported as primary in
  RESULTS.md.
- **Additions** (they sit next to it, never replace it):
  1. A sensitivity score for the code-review tasks. A second finding that only overlaps another anchor line of an
     already-matched two-line defect is treated as a duplicate (neutral), not a false alarm. Both scores are
     reported.
  2. An "advice delivered" rate (the advisor sub-inference ran) next to the pre-registered consult rate (an advisor
     call was emitted).
  3. `tier` was added to the 230 run rows written before that field existed. It is derived from the task id by
     `scripts/annotate_phase.py`; no other field was touched.
- **Reconciliation:** after the last round, the API's batch list (61 batches) was compared with `data/batches.jsonl`
  and the plumbing check. No batch was unrecorded, and the 2,736 requests match the 2,736 executor ledger rows.

### A4 — 2026-12-05 16:30 UTC: hard extension

**Label.** This extension was added after the main results showed a ceiling, and it was designed after seeing those
results. It is a separate phase (`phase: hard_ext`) with its own data in `data/hard_ext/`. The main results and their
conclusions are unchanged.

**Decision.** Hemanth approved a harder extension within the remaining budget.

- **Jev dropped.** Jev was dropped by Hemanth's decision, made after seeing that no model called it in 546 runs.
  This is a results-informed choice.
- **Set-ups:** the 14 non-Jev set-ups (4 solo plus the 10 advisor pairs).
- **Prompts and settings:** exactly the main run's solo and advisor prompts, without the Jev sentence and tool, with
  the same model, advisor and Batch settings. See `PROMPTS-HARD.md`, generated from the code.
- **No Jev at all:** no Jev call is made, and the runner runs with `TYPESAFE_API_KEY` unset.

**Tasks (4).** There was no paid pilot and no difficulty tuning: no paid call between the main run and this push.
Each round runs all four tasks for all 14 set-ups.

| id | step | source | scoring |
|---|---|---|---|
| `h_impl_pov` | 4 implementation | public: Aider polyglot (Exercism Python, MIT), exercise `pov` | share of the official hidden tests passed; at most 2 test runs (Aider protocol) |
| `h_impl_rest_api` | 4 implementation | public: Aider polyglot, exercise `rest-api` | same |
| `h_fix_fare` | 6–7 review, fix and re-review | custom | fix `fare_quote.py` from six symptom-only reports (five real defects, one request to decline); 8 hidden tests + 1 re-review requirement; score = passed / 9 |
| `h_ops_long` | 9 operations, long | custom | exact final database state; 1 or 0 |

- **Selection rule (public tasks).** The two Python exercises in the Aider polyglot set with the highest Exercism
  difficulty rating, excluding exercises used in the main run.
  - Ratings come from exercism/python `config.json` at commit de643bbdee80f51509500731515fc0e1e999c143, fetched
    2026-12-05 and kept in `tasks/hard/data/`.
  - Result: `pov` (difficulty 9) and `rest-api` (8). The next ratings were 7 (book-store, dominoes, paasio,
    sgf-parsing).
  - The Aider blog post that describes how the polyglot set was curated for difficulty (aider.chat, Dec 2024) is not
    reachable from the benchmark environment. We therefore cite Exercism's own published ratings, not model pass
    rates.
- **`h_fix_fare`, the five defects:** a 12-year-old priced as a child; age taken on the booking date instead of the
  departure date; infants charged segment tax; rounding per passenger instead of once; yen shown with decimals.
  The sixth report, "apply the promo to children", contradicts rule FQ-2 and must be declined.
- **`h_ops_long`:** one gold member's ticket with six requests over four reservations and two cards on file. It
  combines:
  - an airline cancellation where the earliest flight is one seat short;
  - a date change that must pick the cheapest flight landing before 18:00 (the cheapest overall lands too late);
  - 5 bags of which 1 is paid;
  - a two-delay compensation claim where only one delay qualifies (arrival delay exactly 180 minutes, crew) and
    only one voucher is allowed;
  - a cancellation inside the 24-hour window paid by travel credit;
  - a request about another customer's booking.
- **Request limit:** every hard task has a 40-request safety stop. Caching follows the main run's track rule: none
  for the three short-track tasks, the 1-hour cache for `h_ops_long`.
- **Steps covered:** 4, 6–7 and 9. The remaining $21.76 (with a $2 margin) does not allow all nine steps at
  harder sizes with repeats. Steps 1–3 and 8 were the easiest in the main run, so harder long-horizon work was
  prioritised.

**Checks.** All checks were written before any run. Validation (`scripts/validate_checks.py --hard`, no model calls)
gave 20/20 (`data/hard_ext/check_validation.json`):

- the gold solution scores 1.0;
- the empty submission and every listed plausible wrong solution score below 1.0;
- each of the five fare defects, injected alone into the reference, fails at least one hidden test.

**Projection** (cap meter, advisor iterations at list price).

- **Base:** the main run's measured cap-meter cost of the counterpart tasks for these 14 set-ups, per round:
  s4_core $0.423 (for each polyglot task), s7_core $0.843 (for the fix task) and d1_ops_long $0.704 (for the ops
  task). Total $2.393 per round.
- **Assumption** (stated, not measured): harder and longer tasks cost a multiple of their counterpart, through more
  output, more requests and more advisor calls. The multiple is 1.5x low, 3x central and 6x high.
- **First-request prompt sizes** (free count_tokens, Sonnet tokenizer, solo / advisor):

  | task | solo | advisor |
  |---|---|---|
  | `h_impl_pov` | 1,949 | 3,250 |
  | `h_impl_rest_api` | 1,739 | 3,040 |
  | `h_fix_fare` | 2,651 | 3,952 |
  | `h_ops_long` | 3,172 | 4,473 |

| scenario | per round | rounds the gate admits from $21.76 headroom | expected extension total |
|---|---|---|---|
| low (1.5x) | $3.59 | 3 | about $10.8 |
| central (3x) | $7.18 | 2 (round 3 needs $7.90 with about $7.40 left) | about $14.4 |
| high (6x) | $14.36 | 1 | about $14.4 |

**Rounds, gate and stops.**

- **Rounds:** up to 3 (aim at least 2), every round with the same four tasks for all 14 set-ups.
- **Round 1:** starts only if 1.10 x $7.18 = $7.90 fits the headroom.
- **Round r ≥ 2:** starts only if 1.10 x the largest measured extension round cost fits the headroom.
- **Stops:**
  - the admission rule of section 9, with the total metered spend (main run plus plumbing plus extension) stopping
    at **$75.00**, which is the $77 stop minus a $2 margin;
  - the wall-clock stop, 2026-12-06 19:00 UTC;
  - errors are never scored, and the runner halts on one.
- **Equal data:** analysis uses only (round, task) cells in which all 14 set-ups finished.

**Analysis to report** (`scripts/report_hard.py`, written before any run), in `RESULTS-HARD.md`:

- per task and overall: each set-up's mean score with its run-to-run range (min–max of round means), and correct
  runs out of runs;
- cost per correct answer;
- consult rate and advice-delivered rate;
- advisor token-cap hits;
- the best set-up per task (highest mean; ties listed) and the best value;
- the main run's "uninformative" flag (best solo ≥ 95%), applied per task.

**Code changes.**

- `tasks/hard/` and `tasks/micro/data/polyglot/{pov,rest-api}` (unchanged copies, as in the main run's NOTICE).
- `harness/runner.py`: `--suite hard`, the 14 set-ups, total-spend metering, the hard gate.
- `harness/config.py`: the A4 constants.
- `harness/meter.py`: extra ledgers and a stop-at override.
- `harness/agent.py`, `harness/records.py`: the phase override and a task-level request limit.
- `harness/mock.py`: the hard tasks.
- `scripts/report_hard.py`, `scripts/validate_checks.py --hard`, `scripts/dump_prompts.py --hard`.

### A5 — 2026-12-05 19:30 UTC: extension stopped by an external key failure (no design change)

- **What happened:** at about 19:20 UTC the Anthropic key began returning "401 invalid x-api-key" on every
  endpoint, including the free batch list. The runner exited on the error, and no error was scored.
- **State at the stop:**
  - Extension round 3 is complete for `h_impl_pov` and `h_impl_rest_api`.
  - `h_fix_fare` has 13 of 14 runs finished; `h_ops_long` has 0 of 14.
  - One submitted batch (2 requests) is uncollected.
- **Data used:** under the equal-data rule, the two incomplete round-3 cells are excluded.
- **If the key is restored** before the wall-clock stop: the runner resumes (the submitted batch is polled, not
  re-sent), and RESULTS-HARD.md is regenerated.
- **Spend:** metered spend at the stop was $62.59 (cap meter), plus at most the 2 uncollected requests.

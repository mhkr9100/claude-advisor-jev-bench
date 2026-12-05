# Results

Claude models alone, with Jev, with an advisor, and with both, across nine software-lifecycle steps. These
results hold to our knowledge, as of December 2026.

## Summary

- **Quality is at the ceiling for every set-up kind.**
  - Core mean score: solo 99.7%, solo + Jev 98.8%, advisor 98.1%, advisor + Jev 98.7%. That is 840 core runs: 10
    tasks x 28 set-ups x 3 rounds.
  - Breadth: solo 100%, solo + Jev 100%, advisor 98.7%, advisor + Jev 100%. That is 252 runs, one per set-up.
  - Under the pre-registered rule, **every step, and the long task, is "uninformative"**: the best solo set-up scored
    95% or more there. So these tasks cannot say which set-up is best.
  - Sonnet, Opus and Fable alone were correct on all 39 of their runs (19 tasks: 10 core x 3 rounds + 9 breadth).
- **No set-up scored above its model alone, but on these tasks only Haiku had room to improve.**
  - Sonnet, Opus and Fable alone were at the ceiling, so an advisor or Jev could not show a gain for them.
  - Share of runs fully correct, by set-up kind:

    | model | solo | solo + Jev | advisor | advisor + Jev |
    |---|---|---|---|---|
    | Haiku | 92.3% | 89.7% | 90.4% | 89.7% |
    | Sonnet | 100% | 100% | 95.7% | 99.1% |
    | Opus | 100% | 100% | 100% | 98.7% |
    | Fable | 100% | 100% | 100% | 100% |

  - Haiku, the one model below the ceiling, scored about the same with or without an advisor: 89.7–92.3% of runs
    correct across its four kinds.
  - Haiku, Sonnet and Opus executors consulted on only 2–14% of runs. So in practice the advisor was exercised mainly
    when Fable advised Fable.
- **Advisor set-ups cost more per correct answer for every model.**

  | model | alone | with an advisor |
  |---|---|---|
  | Haiku | $0.0013 | $0.0048 |
  | Sonnet | $0.0177 | $0.0235 |
  | Opus | $0.0302 | $0.0496 |
  | Fable | $0.109 | $0.239 |

  - The extra cost per run in advisor set-ups (excluding +Jev) splits as follows:

    | executor | from advisor iterations | from extra executor tokens |
    |---|---|---|
    | Haiku | about 91% | about 9% |
    | Sonnet | about 51% | about 49% |
    | Opus | about 35% | about 65% |
    | Fable | about 68% | about 32% |

  - Extra executor tokens come from the advisor prompt and tool definition (+1,301 tokens per request) and from
    re-reads after a consult.
  - Descriptive only, because every step is flagged uninformative and PLAN section 10 rule 3 keeps flagged rankings
    out of conclusions: the lowest cost per correct answer on every step was a Haiku set-up.
- **Executors seldom consulted the advisor, even though they were asked to.**
  - Fable executors consulted on 100% of runs. Opus did on 12–14%, Haiku on 2–12% and Sonnet on 3–8%.
  - Advice is encrypted, so we cannot say what it contained.
  - 32 of 153 advisor results stopped at the 2,048-token cap (31 of them from a Fable advisor).
- **No model ever called Jev.** That is 0 calls in 546 runs of the 14 Jev set-ups, so there is no evidence either
  way about Jev's usefulness here.
- **Spend:**
  - Anthropic $44.52 billing estimate ($53.24 on the conservative cap meter);
  - Jev $0.00001, from the plumbing check only;
  - every number comes from 2,736 Batch API requests (plus 2 plumbing requests), reconciled against the API's batch
    list;
  - no request failed.


Every number below is computed by `scripts/report.py` and `scripts/results_md.py` from the raw data in `data/`. The rules are those pre-registered in PLAN.md section 10. Only complete (round, task) cells are used: a cell counts only if all 28 set-ups finished it.

## Data

- Runs used: 1092 in 39 complete cells; rounds with data: [1, 2, 3, 4].
- Incomplete cells excluded: none.
- Spend: Anthropic $44.52 billing estimate ($53.24 on the cap meter, which counts advisor iterations at list price), and Jev $0.000012. Both include the disclosed plumbing check.

## Best set-up per step (pre-registered rules)

| step | best quality (core mean) | best solo | best +Jev | best advisor | best advisor+Jev | best value (cost per correct, core) | flag |
|---|---|---|---|---|---|---|---|
| 1 | 19 set-ups tied (100%) | sonnet, opus, fable (100%) | sonnet+jev, opus+jev, fable+jev (100%) | haiku+adv-opus, sonnet+adv-sonnet, sonnet+adv-opus, sonnet+adv-fable, opus+adv-opus, opus+adv-fable, fable+adv-fable (100%) | sonnet+adv-sonnet+jev, sonnet+adv-opus+jev, sonnet+adv-fable+jev, opus+adv-opus+jev, opus+adv-fable+jev, fable+adv-fable+jev (100%) | haiku+adv-opus ($0.0003) | uninformative (best solo >= 95%) |
| 2 | 26 set-ups tied (100%) | haiku, sonnet, opus, fable (100%) | haiku+jev, sonnet+jev, opus+jev, fable+jev (100%) | haiku+adv-haiku, haiku+adv-sonnet, haiku+adv-opus, haiku+adv-fable, sonnet+adv-sonnet, sonnet+adv-opus, opus+adv-opus, opus+adv-fable, fable+adv-fable (100%) | haiku+adv-haiku+jev, haiku+adv-sonnet+jev, haiku+adv-opus+jev, sonnet+adv-sonnet+jev, sonnet+adv-opus+jev, sonnet+adv-fable+jev, opus+adv-opus+jev, opus+adv-fable+jev, fable+adv-fable+jev (100%) | haiku ($0.0012) | uninformative (best solo >= 95%) |
| 3 | 28 set-ups tied (100%) | haiku, sonnet, opus, fable (100%) | haiku+jev, sonnet+jev, opus+jev, fable+jev (100%) | haiku+adv-haiku, haiku+adv-sonnet, haiku+adv-opus, haiku+adv-fable, sonnet+adv-sonnet, sonnet+adv-opus, sonnet+adv-fable, opus+adv-opus, opus+adv-fable, fable+adv-fable (100%) | haiku+adv-haiku+jev, haiku+adv-sonnet+jev, haiku+adv-opus+jev, haiku+adv-fable+jev, sonnet+adv-sonnet+jev, sonnet+adv-opus+jev, sonnet+adv-fable+jev, opus+adv-opus+jev, opus+adv-fable+jev, fable+adv-fable+jev (100%) | haiku ($0.0006) | uninformative (best solo >= 95%) |
| 4 | 28 set-ups tied (100%) | haiku, sonnet, opus, fable (100%) | haiku+jev, sonnet+jev, opus+jev, fable+jev (100%) | haiku+adv-haiku, haiku+adv-sonnet, haiku+adv-opus, haiku+adv-fable, sonnet+adv-sonnet, sonnet+adv-opus, sonnet+adv-fable, opus+adv-opus, opus+adv-fable, fable+adv-fable (100%) | haiku+adv-haiku+jev, haiku+adv-sonnet+jev, haiku+adv-opus+jev, haiku+adv-fable+jev, sonnet+adv-sonnet+jev, sonnet+adv-opus+jev, sonnet+adv-fable+jev, opus+adv-opus+jev, opus+adv-fable+jev, fable+adv-fable+jev (100%) | haiku+jev ($0.0010) | uninformative (best solo >= 95%) |
| 5 | 27 set-ups tied (100%) | haiku, sonnet, opus, fable (100%) | haiku+jev, sonnet+jev, opus+jev, fable+jev (100%) | haiku+adv-haiku, haiku+adv-opus, haiku+adv-fable, sonnet+adv-sonnet, sonnet+adv-opus, sonnet+adv-fable, opus+adv-opus, opus+adv-fable, fable+adv-fable (100%) | haiku+adv-haiku+jev, haiku+adv-sonnet+jev, haiku+adv-opus+jev, haiku+adv-fable+jev, sonnet+adv-sonnet+jev, sonnet+adv-opus+jev, sonnet+adv-fable+jev, opus+adv-opus+jev, opus+adv-fable+jev, fable+adv-fable+jev (100%) | haiku+adv-fable+jev ($0.0045) | uninformative (best solo >= 95%) |
| 6 | 15 set-ups tied (100%) | sonnet, opus, fable (100%) | sonnet+jev, opus+jev, fable+jev (100%) | sonnet+adv-opus, opus+adv-opus, opus+adv-fable, fable+adv-fable (100%) | haiku+adv-sonnet+jev, sonnet+adv-sonnet+jev, sonnet+adv-fable+jev, opus+adv-fable+jev, fable+adv-fable+jev (100%) | haiku+adv-sonnet+jev ($0.0005) | uninformative (best solo >= 95%) |
| 7 | 28 set-ups tied (100%) | haiku, sonnet, opus, fable (100%) | haiku+jev, sonnet+jev, opus+jev, fable+jev (100%) | haiku+adv-haiku, haiku+adv-sonnet, haiku+adv-opus, haiku+adv-fable, sonnet+adv-sonnet, sonnet+adv-opus, sonnet+adv-fable, opus+adv-opus, opus+adv-fable, fable+adv-fable (100%) | haiku+adv-haiku+jev, haiku+adv-sonnet+jev, haiku+adv-opus+jev, haiku+adv-fable+jev, sonnet+adv-sonnet+jev, sonnet+adv-opus+jev, sonnet+adv-fable+jev, opus+adv-opus+jev, opus+adv-fable+jev, fable+adv-fable+jev (100%) | haiku+jev ($0.0009) | uninformative (best solo >= 95%) |
| 8 | 28 set-ups tied (100%) | haiku, sonnet, opus, fable (100%) | haiku+jev, sonnet+jev, opus+jev, fable+jev (100%) | haiku+adv-haiku, haiku+adv-sonnet, haiku+adv-opus, haiku+adv-fable, sonnet+adv-sonnet, sonnet+adv-opus, sonnet+adv-fable, opus+adv-opus, opus+adv-fable, fable+adv-fable (100%) | haiku+adv-haiku+jev, haiku+adv-sonnet+jev, haiku+adv-opus+jev, haiku+adv-fable+jev, sonnet+adv-sonnet+jev, sonnet+adv-opus+jev, sonnet+adv-fable+jev, opus+adv-opus+jev, opus+adv-fable+jev, fable+adv-fable+jev (100%) | haiku ($0.0003) | uninformative (best solo >= 95%) |
| 9 | 23 set-ups tied (100%) | haiku, sonnet, opus, fable (100%) | sonnet+jev, opus+jev, fable+jev (100%) | haiku+adv-fable, sonnet+adv-sonnet, sonnet+adv-opus, sonnet+adv-fable, opus+adv-opus, opus+adv-fable, fable+adv-fable (100%) | haiku+adv-sonnet+jev, haiku+adv-opus+jev, haiku+adv-fable+jev, sonnet+adv-sonnet+jev, sonnet+adv-opus+jev, sonnet+adv-fable+jev, opus+adv-opus+jev, opus+adv-fable+jev, fable+adv-fable+jev (100%) | haiku ($0.0016) | uninformative (best solo >= 95%) |
| long | 28 set-ups tied (100%) | haiku, sonnet, opus, fable (100%) | haiku+jev, sonnet+jev, opus+jev, fable+jev (100%) | haiku+adv-haiku, haiku+adv-sonnet, haiku+adv-opus, haiku+adv-fable, sonnet+adv-sonnet, sonnet+adv-opus, sonnet+adv-fable, opus+adv-opus, opus+adv-fable, fable+adv-fable (100%) | haiku+adv-haiku+jev, haiku+adv-sonnet+jev, haiku+adv-opus+jev, haiku+adv-fable+jev, sonnet+adv-sonnet+jev, sonnet+adv-opus+jev, sonnet+adv-fable+jev, opus+adv-opus+jev, opus+adv-fable+jev, fable+adv-fable+jev (100%) | haiku+adv-sonnet+jev ($0.0015) | uninformative (best solo >= 95%) |

## By model and set-up kind (all complete cells, short and long tasks)

| executor | kind | runs | mean score | correct | advisor consulted | advice delivered | Jev called | mean cost/run | cost per correct |
|---|---|---|---|---|---|---|---|---|---|
| haiku | solo | 39 | 99% | 36 | - | - | - | $0.0012 | $0.0013 |
| haiku | solo+jev | 39 | 96% | 35 | - | - | 0% | $0.0012 | $0.0013 |
| haiku | advisor | 156 | 97% | 141 | 12% | 11% | - | $0.0043 | $0.0048 |
| haiku | advisor+jev | 156 | 98% | 140 | 2% | 1% | 0% | $0.0022 | $0.0025 |
| sonnet | solo | 39 | 100% | 39 | - | - | - | $0.0177 | $0.0177 |
| sonnet | solo+jev | 39 | 100% | 39 | - | - | 0% | $0.0176 | $0.0176 |
| sonnet | advisor | 117 | 98% | 112 | 8% | 8% | - | $0.0225 | $0.0235 |
| sonnet | advisor+jev | 117 | 100% | 116 | 3% | 3% | 0% | $0.0240 | $0.0242 |
| opus | solo | 39 | 100% | 39 | - | - | - | $0.0302 | $0.0302 |
| opus | solo+jev | 39 | 100% | 39 | - | - | 0% | $0.0324 | $0.0324 |
| opus | advisor | 78 | 100% | 78 | 12% | 12% | - | $0.0496 | $0.0496 |
| opus | advisor+jev | 78 | 100% | 77 | 14% | 14% | 0% | $0.0471 | $0.0477 |
| fable | solo | 39 | 100% | 39 | - | - | - | $0.1089 | $0.1089 |
| fable | solo+jev | 39 | 100% | 39 | - | - | 0% | $0.1006 | $0.1006 |
| fable | advisor | 39 | 100% | 39 | 100% | 100% | - | $0.2392 | $0.2392 |
| fable | advisor+jev | 39 | 100% | 39 | 100% | 100% | 0% | $0.2336 | $0.2336 |



## Per-step quality by set-up kind

Each cell shows the core mean over the three rounds, the run-to-run range across rounds in brackets (min–max of the
round means), and then the breadth score after the slash (one run per set-up). Each kind pools its set-ups: solo and
solo + Jev pool 4 set-ups, advisor and advisor + Jev pool 10.

| step | solo | solo + Jev | advisor | advisor + Jev |
|---|---|---|---|---|
| 1 requirements | 99.0% (97–100) / 100% | 97.9% (97–100) / 100% | 98.3% (98–100) / 100% | 96.2% (95–98) / 100% |
| 2 data analysis | 100% (100–100) / 100% | 100% (100–100) / 100% | 96.7% (90–100) / 90% | 98.3% (95–100) / 100% |
| 3 spec and acceptance | 100% (100–100) / 100% | 100% (100–100) / 100% | 100% (100–100) / 100% | 100% (100–100) / 100% |
| 4 implementation | 100% (100–100) / 100% | 100% (100–100) / 100% | 100% (100–100) / 100% | 100% (100–100) / 100% |
| 5 testing | 100% (100–100) / 100% | 100% (100–100) / 100% | 99.8% (99–100) / 100% | 100% (100–100) / 100% |
| 6 code review | 97.6% (96–100) / 100% | 98.8% (96–100) / 100% | 95.7% (93–99) / 99% | 96.0% (96–97) / 100% |
| 7 fix and re-review | 100% (100–100) / 100% | 100% (100–100) / 100% | 100% (100–100) / 100% | 100% (100–100) / 100% |
| 8 docs and release | 100% (100–100) / 100% | 100% (100–100) / 100% | 100% (100–100) / 100% | 100% (100–100) / 100% |
| 9 operations | 100% (100–100) / 100% | 91.7% (75–100) / 100% | 90.0% (70–100) / 100% | 96.7% (90–100) / 100% |
| long task | 100% (100–100) / - | 100% (100–100) / - | 100% (100–100) / - | 100% (100–100) / - |

- **Per-set-up tables:** core mean, range, breadth, cost per correct answer, consult and Jev rates, and mean cost
  per run are in `data/report_tables.md`.
- **Also pre-registered, in `data/report.json`:** the combined per-step score (core mean averaged with breadth) and
  cost per correct answer over core plus breadth.

## How the advisor and Jev were used

- **Per-model rates:** the consult rates are in the table above. "Consulted" means the executor emitted an advisor
  call. "Delivered" means the advisor sub-inference ran. Three calls never ran, all from Haiku executors: they were
  emitted in the same response as the final submit call (s3_core twice, s2_breadth once), and the run ended.
- **Truncation:** advisor output stopped at `max_tokens` (2,048) on 31 of 120 Fable-advisor calls and 1 of 7
  Sonnet-advisor calls. No Opus or Haiku advisor call was truncated.
- **Jev:** no model called `ask_jev` in any run. The Jev set-ups therefore differ from their counterparts only by
  the tool definition and one sentence in the prompt (about 395 prompt tokens). Their score differences are run
  noise.

## Cost, tokens and time

- **Total billing estimate by set-up kind**, over 39 runs per set-up:
  - solo $6.16;
  - solo + Jev $5.92;
  - advisor $16.51;
  - advisor + Jev $15.93.
- **Requests:** mean 2.3–2.8 per run for every set-up kind.
- **Executor output tokens per run:**
  - Haiku about 2,500–2,950;
  - Sonnet about 1,600–1,800;
  - Opus about 1,500–1,750;
  - Fable about 3,000–3,400.
  - Mean advisor output per run: about 1,970 tokens for Fable executors advised by Fable, and 593 over all
    Fable-advised runs (most executors rarely consulted).
- **Wall time** includes Batch queueing (median 340–500 s per run for every set-up), so it does not measure model
  speed.

## Check notes (both scores reported)

- **Code review (s6):** one planted defect (s6_core R3: tier `none` missing from the table, which falls back to the
  gold ceiling) has two anchor lines, 4 and 26.
  - Many reviewers reported the two lines as two findings. The pre-registered F1 counts the second one as a false
    alarm, as the prompt asked for "each distinct defect once".
  - A sensitivity analysis (not pre-registered) treats such a duplicate as neutral:

    | task | pre-registered mean | alternative mean |
    |---|---|---|
    | s6_core | 96.5% | 99.6% |
    | s6_breadth | 99.5% | 100% |

  - Per-set-up values are in `data/report_tables.md`. Neither score changes any conclusion: step 6 is
    uninformative under both.
- **No other check was found wrong.** The other failures are model errors:
  - Haiku gave the launch year as 2026 instead of 2027 (s1_core);
  - Haiku charged a bag that a gold member gets free (s9_core);
  - two Sonnet runs called `submit_answers` with placeholder zeros in the same response as their analysis code
    (s2_core, s2_breadth);
  - one off-by-one count (s2_core);
  - one survived mutant (s5_core).

## Limits

- **Claude models only:** Haiku 5.5, Sonnet 5.5, Opus 5.5 and Fable 5.2, each at its documented default effort.
- **Too easy:** the tasks were meant to be hard but were near the ceiling for every model. The benchmark therefore
  cannot rank set-ups on quality. It mainly measures cost and consult behaviour.
- **Encrypted advice:** advice from every advisor model is returned encrypted, so its content cannot be read.
- **Custom tasks:** 17 of 19 tasks were custom, written for this benchmark in one fictional domain. Step 4 used two
  Aider polyglot (Exercism) exercises.
- **τ² dropped:** τ²-bench was dropped because of the cost of a simulated customer; its adapter is published unused.
- **Consult prompting:** every advisor set-up used Anthropic's suggested consultation prompt. Hemanth decided this,
  following Anthropic's finding that executors rarely consult when not asked.
- **Order change:** the order changed mid-run (amendment A2). All 313 round-1 runs had sent their first request before
  the change: 280 core and 33 breadth, of which 230 had finished. All are kept and flagged `pre_amendment`.
- **Batch API:** every request used the Batch API, so per-request latency is not observable.
- **Who wrote what:** the plan, harness, tasks, checks, analysis code and this text were written by Claude agents
  (Claude Code, Claude Opus 5.5) working for Hemanth. Hemanth approved the plan and decided the design and order
  changes (decision/, PLAN.md amendments). The numbers come only from the raw data produced by this harness.

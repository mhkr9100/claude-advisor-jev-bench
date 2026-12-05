# Results: hard extension (amendment A4)

## Summary

- **The harder tasks were also at the ceiling.** In the complete cells, 139 of 140 runs were fully correct. The
  only miss was Haiku alone on `h_ops_long` in round 2, which charged the bag fee wrongly.
- **Every task is flagged uninformative** under the pre-registered rule: the best solo set-up scored 95% or more.
  That covers the two highest-rated Python polyglot exercises, a five-defect fix-and-decline task, and a six-request
  operations case. So on these tasks, too, the data cannot rank set-ups on quality.
- **Cost per correct answer:**

  | model | alone | with an advisor |
  |---|---|---|
  | Sonnet | $0.0206 | $0.0228–$0.0269 |
  | Opus | $0.0358 | $0.0530–$0.0621 |
  | Fable | $0.1075 | $0.2431 |
  | Haiku | $0.0032 | $0.0028–$0.0269 |

  - Haiku alone missed one run. That makes Haiku advised by Haiku slightly cheaper per correct answer.
- **Consult rates rose for Haiku but not for the others.**
  - Haiku executors: 20–40%, against 2–12% in the main run.
  - Sonnet: 0%.
  - Opus: 20%.
  - Fable: 100%.
  - 5 advisor results stopped at the 2,048-token cap, all from a Fable advisor.
- **Not complete.**
  - The Anthropic key started returning "401 invalid x-api-key" at about 19:20 UTC on 5 Dec, during round 3, so the
    runner stopped.
  - Round 3 is complete for `h_impl_pov` and `h_impl_rest_api`. It is incomplete for `h_fix_fare` (13 of 14
    finished) and `h_ops_long` (0 of 14 finished).
  - Under the equal-data rule those two cells are excluded: the fix and ops tasks have 2 rounds of data, and the
    implementation tasks have 3.
  - One submitted batch of 2 requests could not be collected. No error was scored.

> Added after the main results showed a ceiling; designed after seeing those results. Jev was dropped by Hemanth's decision after no model called it in 546 runs of the main benchmark, a results-informed choice. The main benchmark's results (RESULTS.md) are unchanged.

## Data

- Set-ups: the 14 non-Jev set-ups. Tasks: h_fix_fare, h_impl_pov, h_impl_rest_api, h_ops_long. Rounds run: [1, 2, 3].
- Runs used: 140 in 10 complete (round, task) cells. Incomplete cells excluded: r3:h_fix_fare.
- Correct runs (score exactly 1.0): 139 of 140. Requests that failed: 0.
- Advisor results: 34, of which 5 stopped at the 2,048-token cap.
- Spend (extension): $7.49 billing estimate, $9.35 on the cap meter. By round (cap meter): round 1: $3.51, round 2: $3.83, round 3: $2.01.
- Total metered Anthropic spend, main run plus extension: $62.59 of the $77 stop. Jev: no calls.

## Per task (pre-registered rules)

| task | best quality | uninformative (best solo >= 95%) | best value (cost per correct) |
|---|---|---|---|
| h_fix_fare | 14 set-ups tied at 100% | yes | haiku+adv-sonnet |
| h_impl_pov | 14 set-ups tied at 100% | yes | haiku |
| h_impl_rest_api | 14 set-ups tied at 100% | yes | haiku+adv-haiku |
| h_ops_long | 13 set-ups tied at 100% | yes | haiku+adv-haiku |

## Per set-up, all hard tasks

| set-up | mean score | correct/runs | cost per correct | consult rate | advice delivered | advisor cap hits |
|---|---|---|---|---|---|---|
| haiku | 90% | 9/10 | $0.0032 | - | - | 0 |
| sonnet | 100% | 10/10 | $0.0206 | - | - | 0 |
| opus | 100% | 10/10 | $0.0358 | - | - | 0 |
| fable | 100% | 10/10 | $0.1075 | - | - | 0 |
| haiku+adv-haiku | 100% | 10/10 | $0.0028 | 20% | 20% | 0 |
| haiku+adv-sonnet | 100% | 10/10 | $0.0067 | 20% | 20% | 0 |
| haiku+adv-opus | 100% | 10/10 | $0.0163 | 40% | 40% | 0 |
| haiku+adv-fable | 100% | 10/10 | $0.0269 | 40% | 40% | 0 |
| sonnet+adv-sonnet | 100% | 10/10 | $0.0228 | 0% | 0% | 0 |
| sonnet+adv-opus | 100% | 10/10 | $0.0269 | 0% | 0% | 0 |
| sonnet+adv-fable | 100% | 10/10 | $0.0240 | 0% | 0% | 0 |
| opus+adv-opus | 100% | 10/10 | $0.0530 | 20% | 20% | 0 |
| opus+adv-fable | 100% | 10/10 | $0.0621 | 20% | 20% | 0 |
| fable+adv-fable | 100% | 10/10 | $0.2431 | 100% | 100% | 5 |

Per-task tables (with run-to-run ranges) are in `data/hard_ext/report_tables.md`.


## Limits

- **Designed after the main results:** this extension was designed after the main results showed a ceiling. Its
  task choice is results-informed. The tasks were chosen without any paid pilot or tuning.
- **Jev dropped:** Jev was dropped by Hemanth's decision after the main run showed no Jev calls.
- **Four tasks:** the tasks cover steps 4, 6–7 and 9. Two are public (Aider polyglot `pov` and `rest-api`, chosen by
  Exercism's published difficulty rating). Two are custom (`h_fix_fare`, `h_ops_long`).
- **Ceiling again:** "hard" by rating or by design did not make these tasks hard for these models.
- **Same disclosures as the main run:** Claude only, encrypted advice, consult prompting for advisor set-ups,
  Batch API (so per-request latency is not observable), and results to our knowledge as of December 2026.
- **Who wrote what:** the plan, tasks, checks and analysis were written by Claude agents (Claude Code, Claude Opus
  5.5) for Hemanth. Hemanth approved the extension and decided to drop Jev.

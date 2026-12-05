# Results: hard extension (amendment A4)

> Added after the main results showed a ceiling; designed after seeing those results. Jev was dropped by Hemanth's decision after no model called it in 546 runs of the main benchmark, a results-informed choice. The main benchmark's results (RESULTS.md) are unchanged.

## Data

- Set-ups: the 14 non-Jev set-ups. Tasks: h_fix_fare, h_impl_pov, h_impl_rest_api, h_ops_long. Rounds run: [1, 2].
- Runs used: 56 in 4 complete (round, task) cells. Incomplete cells excluded: none.
- Correct runs (score exactly 1.0): 56 of 56. Requests that failed: 0.
- Advisor results: 16, of which 2 stopped at the 2,048-token cap.
- Spend (extension): $4.11 billing estimate, $5.17 on the cap meter. By round (cap meter): round 1: $3.51, round 2: $1.66.
- Total metered Anthropic spend, main run plus extension: $58.41 of the $77 stop. Jev: no calls.

## Per task (pre-registered rules)

| task | best quality | uninformative (best solo >= 95%) | best value (cost per correct) |
|---|---|---|---|
| h_fix_fare | 14 set-ups tied at 100% | yes | haiku+adv-fable |
| h_impl_pov | 14 set-ups tied at 100% | yes | haiku+adv-opus |
| h_impl_rest_api | 14 set-ups tied at 100% | yes | haiku+adv-haiku |
| h_ops_long | 14 set-ups tied at 100% | yes | haiku+adv-fable |

## Per set-up, all hard tasks

| set-up | mean score | correct/runs | cost per correct | consult rate | advice delivered | advisor cap hits |
|---|---|---|---|---|---|---|
| haiku | 100% | 4/4 | $0.0029 | - | - | 0 |
| sonnet | 100% | 4/4 | $0.0235 | - | - | 0 |
| opus | 100% | 4/4 | $0.0398 | - | - | 0 |
| fable | 100% | 4/4 | $0.1107 | - | - | 0 |
| haiku+adv-haiku | 100% | 4/4 | $0.0029 | 50% | 50% | 0 |
| haiku+adv-sonnet | 100% | 4/4 | $0.0132 | 50% | 50% | 0 |
| haiku+adv-opus | 100% | 4/4 | $0.0118 | 25% | 25% | 0 |
| haiku+adv-fable | 100% | 4/4 | $0.0141 | 25% | 25% | 0 |
| sonnet+adv-sonnet | 100% | 4/4 | $0.0261 | 0% | 0% | 0 |
| sonnet+adv-opus | 100% | 4/4 | $0.0263 | 0% | 0% | 0 |
| sonnet+adv-fable | 100% | 4/4 | $0.0277 | 0% | 0% | 0 |
| opus+adv-opus | 100% | 4/4 | $0.0823 | 50% | 50% | 0 |
| opus+adv-fable | 100% | 4/4 | $0.0711 | 25% | 25% | 0 |
| fable+adv-fable | 100% | 4/4 | $0.2559 | 100% | 100% | 2 |

Per-task tables (with run-to-run ranges) are in `data/hard_ext/report_tables.md`.


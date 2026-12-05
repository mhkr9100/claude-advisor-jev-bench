# Results: hard extension (amendment A4)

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


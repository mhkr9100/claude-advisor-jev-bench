# Results

Every number below is computed by `scripts/report.py` and `scripts/results_md.py` from the raw data in `data/`. The rules are those pre-registered in PLAN.md section 10. Only complete (round, task) cells are used: a cell counts only if all 28 set-ups finished it.

## Data

- Runs used: 1092 in 39 complete cells; rounds with data: [1, 2, 3, 4].
- Incomplete cells excluded: none.
- Spend: Anthropic $44.52 billing estimate ($53.24 on the cap meter, which counts advisor iterations at list price), and Jev $0.0000. Both include the disclosed plumbing check.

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

## Per-step tables

The tables give the core mean and its run-to-run range, the breadth score, cost per correct answer, consult and Jev rates, and mean cost per run for every set-up. They are in `data/report_tables.md`.


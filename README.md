# claude-advisor-jev-bench

A pre-registered benchmark of 28 set-ups of Claude models across the nine steps of software development work. Each
model runs alone, with Jev available, with Anthropic's advisor tool, or with both.

- **Models:** Haiku 5.5, Sonnet 5.5, Opus 5.5, Fable 5.2.
- **Set-ups:** 4 solo, 4 solo + Jev, the 10 valid advisor pairs, and those 10 pairs + Jev.
- **Tasks:** one short hard task per step and one long multi-step operations task, run 3 times; plus a second short
  task per step, run once.
- **Checks:** every task is graded by exact automatic checks.
- **Calls:** every number comes from real API calls made by this harness. Calls go through the Message Batches API.
- **Data:** the raw data, with every call, run and transcript, is the main deliverable.

**Status (5 Dec 2026):** complete.

- **Runs:** 1,092 runs (3 core rounds plus 1 breadth round, all 28 set-ups) through the Batch API.
- **Spend:** Anthropic $44.52 billing estimate ($53.24 on the cap meter); Jev $0.00001.
- **Results:** see `RESULTS.md`. In short:
  - every step was flagged uninformative, because the models alone were at the quality ceiling on these tasks;
  - advisor set-ups cost more;
  - no model called Jev.

**Hard extension (amendment A4, 5 Dec 2026):**

- **What ran:** 14 non-Jev set-ups on 4 harder tasks.
- **Status:** stopped in round 3 when the API key was revoked.
- **Results:** see `RESULTS-HARD.md`. The harder tasks were also at the ceiling: 139 of 140 complete-cell runs were
  correct.

The documents to read:

- `PLAN.md`: the pre-registration (design, settings, sizing, scoring rules), written before any paid call;
- `PROMPTS.md`: every prompt and tool definition, verbatim;
- `RESULTS.md`: results, written after the runs;
- `DATA_DICTIONARY.md`: every field of the raw data;
- `decision/`: how the task design was chosen.

## Layout

| path | what |
|---|---|
| `harness/` | config (models, settings, prices, caps), prompts, the single agent loop (`agent.py`), the Batch / synchronous / mock back-ends (`api.py`, `mock.py`), pricing, spend meters, Jev client, sandbox, the resumable runner |
| `tasks/` | task interface (`base.py`), short tasks per step (`micro/s1.py` .. `s9.py`), the long task (`depth/d1_ops_long.py`), the airline support environment (`ops_env.py`), hidden tests / mutants / references (`micro/data/`, `_domain/`) |
| `scripts/` | `validate_checks.py` (grader validation), `count_tokens.py` (free), `sizing.py`, `plumbing_check.py`, `dump_prompts.py`, `export_csv.py`, `report.py`, `secret_scan.py`, `build_sandbox.sh` |
| `sandbox/` | Dockerfile of the network-less sandbox that runs model-written code and graders |
| `tau2_adapter/` | a τ²-bench airline adapter, built but not run (see its README) |
| `data/` | raw data (see `DATA_DICTIONARY.md`) |

## Reproduce

You need Python 3.13, `pip install anthropic requests pytest`, and Docker.

```bash
./scripts/build_sandbox.sh               # sandbox image
python -m scripts.validate_checks        # every grader: gold = 1, empty and wrong < 1
python -m harness.runner --backend mock --data-dir /tmp/d --work-dir /tmp/w   # offline harness test, no API calls
export ANTHROPIC_llm_ADVISOR_JEV_TESTING=...  TYPESAFE_API_KEY=...            # keys are read from the environment
nohup python -m harness.runner --data-dir data --work-dir work > data/runner.log 2>&1 &
python -m scripts.export_csv && python -m scripts.report
```

The key is passed explicitly from `ANTHROPIC_llm_ADVISOR_JEV_TESTING`, not `ANTHROPIC_API_KEY`. Keys are never
logged or written.

Fictional data only. Exercism exercises are used under the MIT licence (see `tasks/micro/data/polyglot/NOTICE.md`).
Code in this repository was written by Claude agents (Claude Code) for Hemanth.

# tau2-bench airline adapter (built, NOT run)

Step 9 was first planned as tau2-bench's airline domain (https://github.com/sierra-research/tau2-bench, MIT licence,
commit 1447b68ea2632622250e458d305a331bd64185aa). It was dropped before any paid run. tau2 needs a simulated
customer: a second LLM that plays the user for every turn of every run. That would have added an extra model's cost
to each of the 28 set-ups x 3 rounds, and the budget could not carry it. Step 9 uses custom support tickets on a
small airline database instead (tasks/ops_env.py): the ticket states everything the customer wants, so no customer
needs to be simulated.

This adapter is published so others can run tau2 with the same set-ups. Neither the adapter nor its replay test was
run for this benchmark.

## What the adapter does

- `tau2_step.py`: `ClaudeAgent` is the agent under test. It uses tau2's default agent system prompt and the airline
  policy, prefixed with the advisor blocks in advisor set-ups. It has tau2's airline tools, plus ask_jev in Jev
  set-ups and the advisor server tool in advisor set-ups.
- `ClaudeUser`: tau2's user simulator, running on a fixed Claude Sonnet 5.5 for every set-up.
- tau2's own Orchestrator, environment, database and evaluator are used unchanged.
- Scoring uses `EvaluationType.ALL` with the substring communicate-scorer, so there is no LLM judge.
- `task_selection.py`: the seeded 20-task subset of the airline test split.
- `tau2_gold_replay.py`: replays the gold actions, to check the environment wiring without an LLM.
- `compat.py`: maps the names the adapter expects onto this repository's harness. Calls are synchronous and
  streamed, priced at standard rates, and recorded in the same ledger.

## Use

```bash
pip install -e /path/to/tau2-bench
```

Then call `run_tau2(meter, setup, task_id, ctx)` and `grade_tau2(record)` from `tau2_adapter.tau2_step`.

Results from this adapter are not comparable to the taubench.com leaderboard: the user simulator, the task subset
and the agents all differ.

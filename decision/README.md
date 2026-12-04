# How the task design was chosen (4 Dec 2026, before any paid benchmark call)

The first approved design had 5 short tasks per lifecycle step plus 2 long tasks, all run 3 times. The sizing
arithmetic in PLAN.md showed it could not fit the $77 Anthropic cap, so the harness author stopped before any paid
call. Hemanth's coordinating agent then chose between candidate designs with a small, recorded decision procedure.
He approved the result.

## Method

- `decide.py` (v1) and `decide_v2.py` (v2) send each candidate plan to Jev (TypeSafe System One, `jev-latest`) as
  state, together with a fixed description of the goals.
- Jev answers five Noul (yes-probability) judgments per plan:
  - credible repeats;
  - a long multi-step task fair to the advisor;
  - advisor left at default settings;
  - equal data for every set-up if costs run over;
  - more than one task per step.
- Code, not Jev, makes the decision:
  - Hard filters: all 9 steps and all 28 set-ups are covered, and the central cost estimate (the midpoint of the
    plan's cost range) is at most $77.
  - Ranking: a weighted sum of the five answers, with weights fixed before the run. The weights were 0.30, 0.25,
    0.15, 0.15 and 0.15, in the order of the judgments listed above.
- The cost ranges per plan come from the sizing tables in the harness author's blocker message (Batch prices,
  "low" and "mid" output assumptions).

## Runs

- **v1** (`jev_runs.json`): the plan descriptions did not state that the runner always keeps equal complete runs
  for every set-up.
- **v2** (`jev_runs_v2.json`): added that fact to the goals and added the hybrid candidate.

## Result (v2)

- `hybrid_three_runs_plus_breadth` scored 0.861 and was chosen. It has:
  - a core of 1 short hard task per step plus 1 long task, run 3 times;
  - a second short task per step, run once.
- The 1-task-per-step plan with a long task scored 0.846.
- The 3-steps-only plan was rejected by the coverage filter.
- The "80-word advisor guidance" variant was not chosen, and Hemanth separately rejected all advisor cost levers.

## Note added with the final sizing (4 Dec 2026)

- **Older cost ranges:** the cost ranges given to Jev ($50–101 for the hybrid) predate the final sizing in
  PLAN.md section 8. That sizing uses exact prompt sizes and prices advisor iterations at list price for the cap.
- **Final sizing:** the hybrid's central total is $135.81 at cap-meter pricing and $103.55 as a billing estimate.
  Both are above the $77 filter, which the plan would not have passed on these numbers.
- **What still fits:** round 1 alone fits ($64.13 central). The pre-registered round gate decides whether rounds 2
  and 3 run.

## Files

- `jev_runs*.json` hold the exact payloads and answers.
- No keys are stored: the scripts read `TYPESAFE_API_KEY` from the environment.
- The files were scanned with `scripts/secret_scan.py` before commit.
- These Jev calls were made by the coordinating agent, not by the benchmark harness. Their cost (a few thousand
  input tokens at $0.042 per million) is outside the benchmark's Jev ledger, and is noted in PLAN.md.

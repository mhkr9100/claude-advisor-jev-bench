# Data dictionary

All files are in `data/`. Money is in USD. Token counts come from the API's `usage` fields. Times are UTC, written
as ISO 8601.

There are three cost columns throughout:

- `cost_list_usd`: at list prices;
- `cost_usd`: the billing estimate (Batch requests at 50% for every iteration);
- `cost_cap_usd`: what the spend cap counts (like `cost_usd`, except advisor iterations of Batch requests are at list
  price, because the docs do not say the Batch discount covers them).

## calls.jsonl (and calls.csv): one row per API call

There are three kinds of row:

- one `executor` row per Messages request;
- one `advisor_iteration` row per advisor sub-inference inside that request;
- one `jev` row per TypeSafe call.

Summing `cost_usd` over the executor and advisor_iteration rows of a request gives that request's cost.

| field | meaning |
|---|---|
| provider | `anthropic` or `typesafe` (selects the cap) |
| pre_amendment, phase | true / `pre_A2` if the call's batch was submitted before amendment A2 (2026-12-04 22:21:43 UTC; see PLAN.md), else false / `post_A2` |
| setup, setup_kind | set-up id (e.g. `sonnet+adv-opus+jev`) and kind (`solo`, `solo+jev`, `advisor`, `advisor+jev`) |
| executor, advisor_model, jev_enabled | the set-up's models / Jev flag |
| track, step, task_id, round | track 1 = short tasks, 2 = long task; lifecycle step 1-9; task id; round 1-3 |
| turn | 1-based request number within the run (for jev rows: the request whose tool call it answered) |
| role | `executor`, `advisor_iteration`, `jev` |
| batch | true if sent through the Message Batches API |
| batch_id, custom_id, attempt | the batch, the request's custom id, retry attempt (0 = first) |
| chunk_submitted_utc, chunk_ended_utc | when the batch holding this request was submitted / ended |
| latency_s | for synchronous calls (Jev; any non-batch fallback) the call's duration; null for batch requests (per-request latency is not observable in a batch) |
| model, model_served | model priced / model reported in the response |
| input_tokens, output_tokens, cache_read_tokens, cache_write_tokens | executor rows: summed over the request's executor iterations; advisor rows: that iteration's tokens; jev rows: TypeSafe usage |
| n_executor_iterations | executor iterations in the request (each advisor call adds one) |
| cost_list_usd, cost_usd, cost_cap_usd | see above |
| stop_reason, stop_details | executor: the response's stop reason (`tool_use`, `end_turn`, `pause_turn`, `max_tokens`, `refusal`); advisor rows: the advisor sub-call's stop reason |
| tool_calls | names of the client tools the model called in this response |
| advisor_calls_in_request, advisor_results | advisor calls in this response and each result's `type` (`advisor_redacted_result`, `advisor_result`, `advisor_tool_result_error`), `stop_reason`, `error_code` |
| advisor_result (advisor rows) | the result matched to this iteration by order |
| usage_raw | the response's `usage` object as returned (includes `iterations`) |
| error | for failed requests: result type and error (cost 0). Retryable errors are retried up to 3 times; any other error halts the runner, and the run stays unscored |
| jev_request, jev_answer, jev_model_served, retries | jev rows: the exact question sent (state, type, instructions, criteria), the answer object, the model that answered, HTTP retries |
| dedupe_key, logged_utc | idempotency key (batch id + custom id + iteration); when the row was written |

## runs.jsonl (and runs.csv): one row per task run

| field | meaning |
|---|---|
| round, tier, track, step, step_name, task_id, task_source | what was run (tier `core` or `breadth`; breadth runs are in round 4, except those started before A2, in round 1) |
| pre_amendment, phase | true / `pre_A2` if the run's first request was sent before amendment A2, else false / `post_A2` |
| setup, setup_kind, executor, advisor, jev | set-up |
| end_status | `submitted`, `ended_without_submit`, `max_tokens`, `refusal`, `request_limit` (runs halted by API, harness or grader errors are never scored and have no row; see PLAN.md section 9) |
| score, correct | task score in [0, 1]; correct = score of exactly 1.0 |
| requirements | list of {id, pass, reason}: every check the grader made, with its reason |
| n_requirements, n_passed | counts (for s6 and s8_breadth the score is F1 / LCS, not n_passed / n) |
| grader_details | grader extras (e.g. tp/fp/fn for reviews, test-suite status) |
| final_output | {submission: the submit tool's input, final_text: the last assistant text} |
| n_requests, n_tool_calls, tool_call_names | executor requests and client tool calls |
| advisor_consulted, advisor_calls, advisor_iterations, advisor_results | whether / how often the advisor was called; result types and stop reasons |
| jev_called, n_jev_calls, jev_calls | each Jev call: turn, question, type, criteria, state, answer, error, input tokens, cost, model |
| nudged | whether the one submit reminder was sent |
| errors | failed or retried requests in this run |
| executor_*_tokens, advisor_*_tokens | token totals for the run |
| cost_executor_usd, cost_advisor_usd, cost_jev_usd, cost_anthropic_usd, cost_total_usd | billing-estimate costs |
| cost_anthropic_cap_usd, cost_anthropic_list_usd | cap-meter and list-price costs |
| wall_time_s | first submission to finish, including batch queueing (not a model-speed measure) |
| sync_api_latency_s, tool_time_s | synchronous API time (0 for batch) and time spent running tools |
| first_sent_utc, finished_utc, effort, max_tokens | timing and the request settings used |

## Other files

- `batches.jsonl`: one event per batch lifecycle step: `pending` (custom ids, run keys, admission bound),
  `submitted` (batch id), `processed` (end time, request counts), `abandoned` (never submitted).
- `transcripts/round<r>/<task_id>/<setup>.json`: for every run:
  - the system prompt and tools as sent;
  - the full message history: thinking blocks are present but empty (the models return no readable thinking), and
    advisor results stay encrypted;
  - each tool call with its timing, the Jev calls and errors;
  - the files the run changed in its workspace.
- `incomplete_units.jsonl`: runs not finished because the cap or the wall-clock stop ended the runner (excluded from analysis).
- `check_validation.json`: the gold / empty / wrong-solution validation of every grader, run before any paid call.
- `sizing_token_counts.json`, `sizing.json`: exact first-request token counts and the sizing arithmetic.
- `plumbing_check/`: the one disclosed plumbing check (request, response, report, ledger). Never counted in results.
- `runner.log`: the runner's log. `runner_log_before_A2.log` is the copy of the log taken when the runner was stopped
  for amendment A2.
- `report.json`, `report_tables.md`: output of `scripts/report.py`, the pre-registered analysis plus the A3
  sensitivity. `results_generated.md`: the data sections of RESULTS.md, from `scripts/results_md.py`.

No file contains an API key. Every commit is scanned with `scripts/secret_scan.py`.

## Hard extension (amendment A4): data/hard_ext/

The extension writes the same files, with the same fields, into `data/hard_ext/`:

- `calls.jsonl` / `calls.csv`;
- `runs.jsonl` / `runs.csv`;
- `batches.jsonl`;
- `transcripts/`;
- `runner.log`;
- `check_validation.json`;
- `report.json` / `report_tables.md`.

Differences from the main run:

- Every row has `phase: "hard_ext"` and `pre_amendment: false`, and every run row has `tier: "hard_ext"`.
- Rounds are numbered 1–3 within the extension.
- There are no Jev rows.
- The spend cap counts the main run's ledgers plus the extension's.

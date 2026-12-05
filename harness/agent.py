"""The single agent loop used by every set-up, solo included, on both tracks.

A run is a state machine driven by the runner: build_request() makes the next Messages request; the runner sends
it (in a batch); apply_result() appends the response, logs the call, executes client tools and decides whether the
run needs another request. The only differences between set-ups are the executor model (and its fixed effort),
whether the advisor tool and its system-prompt blocks are present, and whether the ask_jev tool and its sentence are
present. Tools are ordered: task tools, submit tool, [ask_jev], [advisor].
"""
from __future__ import annotations

import json
import os
import time

from . import config as C
from . import prompts as P
from .jev import call_jev
from .meter import Meter, now_utc
from .pricing import estimate_tokens, price_usage, worst_case_request
from .sandbox import redact

TOTAL_KEYS = [f"{who}_{what}" for who in ("executor", "advisor") for what in (
    "input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens", "cost_list_usd", "cost_usd",
    "cost_cap_usd")] + ["advisor_iterations", "executor_iterations"]
RETRYABLE_ERRORS = {"api_error", "overloaded_error", "rate_limit_error", "timeout_error"}


def build_system(task, setup: dict) -> list[dict]:
    parts = []
    if setup["advisor"]:
        parts.append(P.ADVISOR_BLOCK)
    parts.append(P.BASE_SYSTEM)
    if setup["jev"]:
        parts.append(P.JEV_SENTENCE)
    if task.system:
        parts.append(task.system)
    return [{"type": "text", "text": "\n\n".join(parts)}]


def build_tools(task, setup: dict) -> list[dict]:
    tools = list(task.tools) + [task.submit_tool]
    if setup["jev"]:
        tools.append(C.JEV_TOOL)
    if setup["advisor"]:
        tools.append(C.advisor_tool(setup["advisor"]))
    return tools


def new_state(task, setup: dict, rnd: int, ws: str) -> dict:
    return {
        "key": f"r{rnd}|{task.id}|{setup['id']}", "round": rnd, "task_id": task.id, "track": task.track,
        "step": task.step, "setup": setup["id"], "setup_code": setup["code"], "ws": ws,
        "status": "ready", "end_status": None, "n_requests": 0, "attempt": 0, "awaiting": None,
        "messages": [{"role": "user", "content": task.prompt}], "submission": None, "nudged": False,
        "turn_advisor_calls": 0, "advisor_calls": 0, "advisor_results": [], "jev_calls": [], "tool_state": {},
        "tool_calls": [], "errors": [], "created_utc": now_utc(), "first_sent_utc": None, "finished_utc": None,
        "sync_latency_s": 0.0, "call_keys": [],
        "totals": {k: 0 for k in TOTAL_KEYS},
    }


def custom_id(state: dict) -> str:
    t = state["task_id"].replace(".", "_")
    return f"r{state['round']}_{t}_{state['setup_code']}_t{state['n_requests'] + 1:02d}_a{state['attempt']}"


def build_request(task, setup: dict, state: dict, batch: bool, worst: bool) -> tuple[dict, float]:
    """Returns ({custom_id, params}, admission bound in USD)."""
    model = setup["executor"]
    params = {
        "model": model,
        "max_tokens": C.EXECUTOR_MAX_TOKENS,
        "system": build_system(task, setup),
        "tools": build_tools(task, setup),
        "messages": state["messages"],
        "thinking": C.THINKING,
        "output_config": {"effort": C.EFFORT[model]},
    }
    cache = C.EXECUTOR_CACHE[task.track]
    if cache:
        params["cache_control"] = cache
    est = estimate_tokens([params["system"], params["tools"], params["messages"]])
    uses_left = max(0, C.ADVISOR_MAX_USES - state["turn_advisor_calls"]) if setup["advisor"] else 0
    from .meter import PLANNING_OUTPUT_TOKENS
    out_bound = C.EXECUTOR_MAX_TOKENS if worst else PLANNING_OUTPUT_TOKENS
    bound = worst_case_request(model, est, out_bound, setup["advisor"], uses_left, batch)
    return {"custom_id": custom_id(state), "params": params}, bound


def _base_row(state: dict, setup: dict) -> dict:
    return {"setup": setup["id"], "setup_kind": setup["kind"], "executor": setup["executor"],
            "advisor_model": setup["advisor"], "jev_enabled": setup["jev"], "track": state["track"],
            "step": state["step"], "task_id": state["task_id"], "round": state["round"],
            "turn": state["n_requests"] + 1}


def apply_result(meter: Meter, task, setup: dict, state: dict, res: dict, chunk: dict) -> None:
    """Apply one batch result line to the run. Idempotent: ignored unless the run awaits this custom_id."""
    cid = res["custom_id"]
    if state["status"] != "awaiting" or state["awaiting"] != cid:
        return
    r = res["result"]
    rtype = r.get("type")
    base = _base_row(state, setup)
    pre = (chunk.get("submitted_utc") or "") < C.A2_CUTOFF_UTC and not C.PHASE_OVERRIDE
    base.update(batch=chunk["batch"], batch_id=chunk["batch_id"], custom_id=cid, attempt=state["attempt"],
                pre_amendment=pre, phase=C.PHASE_OVERRIDE or ("pre_A2" if pre else "post_A2"),
                chunk_submitted_utc=chunk.get("submitted_utc"), chunk_ended_utc=chunk.get("ended_utc"),
                latency_s=res.get("_latency_s"))
    if rtype != "succeeded":
        err = (r.get("error") or {}).get("error") or r.get("error") or {}
        etype = err.get("type") if isinstance(err, dict) else str(err)
        row = dict(base, role="executor", model=setup["executor"], input_tokens=0, output_tokens=0,
                   cache_read_tokens=0, cache_write_tokens=0, cost_list_usd=0.0, cost_usd=0.0, cost_cap_usd=0.0,
                   stop_reason=None, tool_calls=[], error=f"{rtype}: {etype}: {redact(str(err))[:600]}",
                   dedupe_key=f"{chunk['batch_id']}:{cid}:x")
        meter.record("anthropic", row)
        state["errors"].append({"custom_id": cid, "result": rtype, "error": row["error"]})
        retry = rtype in ("expired", "canceled") or etype in RETRYABLE_ERRORS
        if retry and state["attempt"] < C.BATCH_RETRIES:
            state["attempt"] += 1
            state["status"], state["awaiting"] = "ready", None
        else:
            block(state, row["error"])
        return

    msg = r["message"]
    usage = msg.get("usage") or {}
    iters = price_usage(setup["executor"], usage, chunk["batch"])
    content = msg.get("content") or []
    adv_uses = [b for b in content if b.get("type") == "server_tool_use" and b.get("name") == "advisor"]
    adv_results = []
    for b in content:
        if b.get("type") == "advisor_tool_result":
            c = b.get("content") or {}
            adv_results.append({"type": c.get("type"), "stop_reason": c.get("stop_reason"),
                                "error_code": c.get("error_code")})
    tool_uses = [b for b in content if b.get("type") == "tool_use"]
    ex = [i for i in iters if i["type"] == "message"]
    row = dict(base, role="executor", model=setup["executor"], model_served=msg.get("model"),
               message_id=msg.get("id"), n_executor_iterations=len(ex),
               input_tokens=sum(i["input_tokens"] for i in ex), output_tokens=sum(i["output_tokens"] for i in ex),
               cache_read_tokens=sum(i["cache_read_tokens"] for i in ex),
               cache_write_tokens=sum(i["cache_write_tokens"] for i in ex),
               cost_list_usd=round(sum(i["cost_list_usd"] for i in ex), 8),
               cost_usd=round(sum(i["cost_usd"] for i in ex), 8),
               cost_cap_usd=round(sum(i["cost_cap_usd"] for i in ex), 8),
               stop_reason=msg.get("stop_reason"), stop_details=msg.get("stop_details"),
               tool_calls=[b.get("name") for b in tool_uses], advisor_calls_in_request=len(adv_uses),
               advisor_results=adv_results, usage_raw=usage, error=None, dedupe_key=f"{chunk['batch_id']}:{cid}:0")
    if meter.record("anthropic", row):
        state["call_keys"].append(row["dedupe_key"])
    k = 0
    for idx, it in enumerate(iters):
        if it["type"] != "advisor_message":
            continue
        arow = dict(base, role="advisor_iteration", model=it["model"], iteration_index=idx,
                    advisor_result=adv_results[k] if k < len(adv_results) else None,
                    input_tokens=it["input_tokens"], output_tokens=it["output_tokens"],
                    cache_read_tokens=it["cache_read_tokens"], cache_write_tokens=it["cache_write_tokens"],
                    cost_list_usd=it["cost_list_usd"], cost_usd=it["cost_usd"], cost_cap_usd=it["cost_cap_usd"],
                    stop_reason=(adv_results[k] or {}).get("stop_reason") if k < len(adv_results) else None,
                    tool_calls=[], error=None, dedupe_key=f"{chunk['batch_id']}:{cid}:{idx + 1}")
        k += 1
        meter.record("anthropic", arow)

    tot = state.setdefault("totals", {k: 0 for k in TOTAL_KEYS})
    for it in iters:
        who = "advisor" if it["type"] == "advisor_message" else "executor"
        tot[f"{who}_iterations"] += 1
        for what in ("input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens", "cost_list_usd",
                     "cost_usd", "cost_cap_usd"):
            tot[f"{who}_{what}"] += it[what]
    state["n_requests"] += 1
    state["attempt"] = 0
    state["awaiting"] = None
    state["advisor_calls"] += len(adv_uses)
    state["turn_advisor_calls"] += len(adv_uses)
    state["advisor_results"].extend(adv_results)
    state["sync_latency_s"] += res.get("_latency_s") or 0.0
    state["messages"].append({"role": "assistant", "content": content})
    stop = msg.get("stop_reason")

    if stop == "pause_turn":
        _continue(state, task)
        return
    if stop == "refusal":
        finish(state, "refusal")
        return
    if stop == "max_tokens":
        finish(state, "max_tokens")
        return
    if tool_uses:
        state["_pre_amendment"] = pre
        results = run_tools(meter, task, setup, state, tool_uses)
        state["messages"].append({"role": "user", "content": results})
        if state["submission"] is not None:
            finish(state, "submitted")
        else:
            _continue(state, task)
        return
    if state["submission"] is None and not state["nudged"]:
        state["nudged"] = True
        state["turn_advisor_calls"] = 0  # a user text message starts a new turn (advisor max_uses resets)
        state["messages"].append({"role": "user", "content": P.SUBMIT_NUDGE.format(tool=task.submit_tool["name"])})
        _continue(state, task)
        return
    finish(state, "submitted" if state["submission"] is not None else "ended_without_submit")


def _continue(state: dict, task) -> None:
    if state["n_requests"] >= (getattr(task, "max_requests", None) or C.MAX_REQUESTS[task.track]):
        finish(state, "request_limit")
    else:
        state["status"] = "ready"


def block(state: dict, reason: str) -> None:
    """A non-retryable API error, exhausted retries or a harness/grader exception. The run is NOT scored: its state
    is kept, no runs.jsonl row is written, and the runner halts so the cause can be inspected (PLAN.md section 9)."""
    state["status"] = "blocked"
    state["awaiting"] = None
    state["blocked_reason"] = reason


def finish(state: dict, end_status: str) -> None:
    state["status"] = "done"
    state["end_status"] = end_status
    state["awaiting"] = None
    state["finished_utc"] = now_utc()


def run_tools(meter: Meter, task, setup: dict, state: dict, tool_uses: list[dict]) -> list[dict]:
    results = []
    ctx = {k: v for k, v in _base_row(state, setup).items()}
    ctx["turn"] = state["n_requests"]
    ctx["pre_amendment"] = bool(state.get("_pre_amendment"))
    ctx["phase"] = "pre_A2" if ctx["pre_amendment"] else "post_A2"
    for u in tool_uses:
        name, inp = u.get("name"), u.get("input") if isinstance(u.get("input"), dict) else {}
        is_err = False
        t0 = time.time()
        try:
            if name == task.submit_tool["name"]:
                if state["submission"] is None:
                    state["submission"] = inp
                    out = "Submission received. The task is complete."
                else:
                    out = "A submission was already received; this one is ignored."
            elif name == "ask_jev" and setup["jev"]:
                out, is_err, jrow = call_jev(meter, dict(ctx, dedupe_key=None), inp)
                state["jev_calls"].append({"turn": state["n_requests"], "tool_use_id": u.get("id"), "input": inp,
                                           "answer": jrow.get("jev_answer"), "error": jrow.get("error"),
                                           "input_tokens": jrow.get("input_tokens"), "cost_usd": jrow.get("cost_usd"),
                                           "model": jrow.get("jev_model_served"), "latency_s": jrow.get("latency_s")})
            else:
                known = {t["name"] for t in task.tools}
                if name not in known:
                    raise ValueError(f"unknown tool {name}")
                out = task.run_tool(name, inp, state["ws"], state["tool_state"])
        except Exception as e:  # tool errors go back to the model, never raised
            out, is_err = f"Error: {type(e).__name__}: {e}", True
        state["tool_calls"].append({"turn": state["n_requests"], "name": name, "is_error": is_err,
                                    "seconds": round(time.time() - t0, 3)})
        results.append({"type": "tool_result", "tool_use_id": u.get("id"), "content": redact(str(out)),
                        **({"is_error": True} if is_err else {})})
    return results


def save_state(path: str, state: dict) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f, ensure_ascii=False, default=str)
    os.replace(tmp, path)

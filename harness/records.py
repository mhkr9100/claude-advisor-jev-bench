"""Build the data/runs.jsonl row and the transcript file of one finished run."""
from __future__ import annotations

import calendar
import time

from . import config as C
from .agent import build_system, build_tools


def _ts(s):
    if not s:
        return None
    try:
        return calendar.timegm(time.strptime(s[:19], "%Y-%m-%dT%H:%M:%S"))
    except ValueError:
        return None


def final_text(messages):
    for m in reversed(messages):
        if m["role"] == "assistant" and isinstance(m["content"], list):
            t = "\n".join(b.get("text", "") for b in m["content"] if b.get("type") == "text").strip()
            if t:
                return t
    return None


def run_record(st: dict, task, setup: dict, g: dict, data_dir: str) -> dict:
    tot = st.get("totals") or {}
    jev_cost = sum((j.get("cost_usd") or 0) for j in st["jev_calls"])
    anth_bill = (tot.get("executor_cost_usd", 0) + tot.get("advisor_cost_usd", 0))
    anth_cap = (tot.get("executor_cost_cap_usd", 0) + tot.get("advisor_cost_cap_usd", 0))
    t0, t1 = _ts(st.get("first_sent_utc")), _ts(st.get("finished_utc"))
    reqs = g.get("requirements") or []
    score = float(g.get("score") or 0.0)
    return {
        "round": st["round"], "tier": task.tier,
        "pre_amendment": (st.get("first_sent_utc") or "9") < C.A2_CUTOFF_UTC and not C.PHASE_OVERRIDE,
        "phase": C.PHASE_OVERRIDE or ("pre_A2" if (st.get("first_sent_utc") or "9") < C.A2_CUTOFF_UTC else "post_A2"),
        "track": task.track, "step": task.step, "step_name": task.step_name,
        "task_id": task.id, "task_source": task.source, "setup": setup["id"], "setup_kind": setup["kind"],
        "executor": setup["executor"], "advisor": setup["advisor"], "jev": setup["jev"],
        "end_status": st["end_status"], "score": round(score, 6), "correct": score >= 1.0 - 1e-9,
        "requirements": reqs, "n_requirements": len(reqs), "n_passed": sum(1 for r in reqs if r.get("pass")),
        "grader_details": g.get("details"),
        "final_output": {"submission": st["submission"], "final_text": final_text(st["messages"])},
        "n_requests": st["n_requests"], "n_tool_calls": len(st["tool_calls"]),
        "tool_call_names": [t["name"] for t in st["tool_calls"]],
        "advisor_consulted": st["advisor_calls"] > 0, "advisor_calls": st["advisor_calls"],
        "advisor_results": st["advisor_results"],
        "advisor_iterations": tot.get("advisor_iterations", 0),
        "jev_called": len(st["jev_calls"]) > 0, "n_jev_calls": len(st["jev_calls"]),
        "jev_calls": [{"turn": j["turn"], "question": (j.get("input") or {}).get("question"),
                       "type": (j.get("input") or {}).get("type"), "criteria": (j.get("input") or {}).get("criteria"),
                       "state": (j.get("input") or {}).get("state"), "answer": j.get("answer"),
                       "error": j.get("error"), "input_tokens": j.get("input_tokens"), "cost_usd": j.get("cost_usd"),
                       "model": j.get("model")} for j in st["jev_calls"]],
        "nudged": st["nudged"], "errors": st["errors"],
        "executor_input_tokens": tot.get("executor_input_tokens", 0),
        "executor_output_tokens": tot.get("executor_output_tokens", 0),
        "executor_cache_read_tokens": tot.get("executor_cache_read_tokens", 0),
        "executor_cache_write_tokens": tot.get("executor_cache_write_tokens", 0),
        "advisor_input_tokens": tot.get("advisor_input_tokens", 0),
        "advisor_output_tokens": tot.get("advisor_output_tokens", 0),
        "advisor_cache_read_tokens": tot.get("advisor_cache_read_tokens", 0),
        "advisor_cache_write_tokens": tot.get("advisor_cache_write_tokens", 0),
        "cost_executor_usd": round(tot.get("executor_cost_usd", 0), 8),
        "cost_advisor_usd": round(tot.get("advisor_cost_usd", 0), 8),
        "cost_jev_usd": round(jev_cost, 10),
        "cost_anthropic_usd": round(anth_bill, 8),
        "cost_anthropic_cap_usd": round(anth_cap, 8),
        "cost_anthropic_list_usd": round(tot.get("executor_cost_list_usd", 0) + tot.get("advisor_cost_list_usd", 0), 8),
        "cost_total_usd": round(anth_bill + jev_cost, 8),
        "wall_time_s": (t1 - t0) if (t0 and t1) else None,
        "sync_api_latency_s": round(st.get("sync_latency_s") or 0.0, 3),
        "tool_time_s": round(sum(t["seconds"] for t in st["tool_calls"]), 3),
        "first_sent_utc": st.get("first_sent_utc"), "finished_utc": st.get("finished_utc"),
        "effort": C.EFFORT[setup["executor"]], "max_tokens": C.EXECUTOR_MAX_TOKENS,
    }


def transcript(st: dict, task, setup: dict, row: dict) -> dict:
    return {"run": {k: row[k] for k in ("round", "task_id", "setup", "score", "end_status")},
            "system": build_system(task, setup), "tools": build_tools(task, setup),
            "messages": st["messages"], "tool_calls": st["tool_calls"], "jev_calls": st["jev_calls"],
            "errors": st["errors"], "workspace_changes": task.workspace_changes(st["ws"]) if hasattr(
                task, "workspace_changes") else None}

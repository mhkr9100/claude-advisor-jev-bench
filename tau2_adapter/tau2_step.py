"""Step 9 adapter: tau2-bench airline (https://github.com/sierra-research/tau2-bench, MIT licence,
commit 1447b68ea2632622250e458d305a331bd64185aa).

tau2's own Orchestrator, Environment (tools + DB), user-simulator system prompt and evaluator are
used unchanged. Two thin subclasses replace only the LLM calls:
  - ClaudeAgent: the executor under test. System prompt = tau2's default LLMAgent system prompt
    (AGENT_INSTRUCTION + airline policy), prefixed with the advisor blocks in advisor set-ups.
    Tools = tau2's airline tools (+ ask_jev in Jev set-ups, + the advisor server tool in advisor
    set-ups). ask_jev calls and advisor calls are resolved inside the agent and are invisible to
    tau2 (they touch neither the DB nor the user).
  - ClaudeUser: tau2's UserSimulator with its system prompt and role flipping, generating with a
    fixed Claude model (Sonnet 5.5) for every set-up.
Scoring: tau2's evaluate_simulation with EvaluationType.ALL and CommunicateScorer.SUBSTRING (the
original string-match scorer, no LLM judge). Reward is 1.0 or 0.0.
Differences from the published leaderboard protocol: user simulator model, task subset, Claude-only
agents, no temperature setting. Results are NOT comparable to the taubench.com leaderboard.
"""
from __future__ import annotations

import json
import time
from typing import Any

from pydantic import BaseModel, ConfigDict

from tau2.agent.base_agent import HalfDuplexAgent
from tau2.agent.llm_agent import AGENT_INSTRUCTION, SYSTEM_PROMPT as TAU2_AGENT_SYSTEM_PROMPT
from tau2.data_model.message import AssistantMessage, MultiToolMessage, ToolCall, ToolMessage, UserMessage
from tau2.data_model.semantic_communication import CommunicateScorer, CommunicateScoring
from tau2.domains.airline.environment import get_environment, get_tasks
from tau2.evaluator.evaluator import EvaluationType
from tau2.orchestrator.orchestrator import Orchestrator
from tau2.runner.simulation import run_simulation
from tau2.user.user_simulator import UserSimulator




from .compat import C, P, call_claude, call_jev, dump_blocks, redact


class RequestLimit(Exception):
    pass


class AgentState(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)
    messages: list = []
    pending: list = []


def anthropic_tools(env) -> list[dict]:
    out = []
    for t in env.get_tools():
        fn = t.openai_schema["function"]
        out.append({"name": fn["name"], "description": fn.get("description", ""), "input_schema": fn["parameters"]})
    return out


class ClaudeAgent(HalfDuplexAgent):
    def __init__(self, tools, domain_policy, setup, meter, ctx, log):
        super().__init__(tools=tools, domain_policy=domain_policy)
        self.setup, self.meter, self.ctx, self.log = setup, meter, ctx, log
        text = TAU2_AGENT_SYSTEM_PROMPT.format(domain_policy=domain_policy, agent_instruction=AGENT_INSTRUCTION)
        if setup["advisor"]:
            text = P.ADVISOR_BLOCK + "\n\n" + text
        self.system = [{"type": "text", "text": text}]
        self.api_tools = list(self._tau_tools)
        if setup["jev"]:
            self.api_tools.append(C.JEV_TOOL)
        if setup["advisor"]:
            self.api_tools.append(C.advisor_tool(setup["advisor"]))

    @property
    def _tau_tools(self):
        return [{"name": t.openai_schema["function"]["name"],
                 "description": t.openai_schema["function"].get("description", ""),
                 "input_schema": t.openai_schema["function"]["parameters"]} for t in self.tools]

    def get_init_state(self, message_history=None):
        return AgentState()

    def set_seed(self, seed):
        pass

    def is_stop(self, message):
        return False

    def generate_next_message(self, message, state: AgentState):
        if isinstance(message, UserMessage):
            content = state.pending + [{"type": "text", "text": message.content or ""}] if state.pending else (message.content or "")
            state.messages.append({"role": "user", "content": content})
        else:
            tms = message.tool_messages if isinstance(message, MultiToolMessage) else [message]
            blocks = list(state.pending)
            for tm in tms:
                blocks.append({"type": "tool_result", "tool_use_id": tm.id, "content": redact(tm.content or ""),
                               **({"is_error": True} if tm.error else {})})
            state.messages.append({"role": "user", "content": blocks})
        state.pending = []
        turn_advisor_calls = 0
        while True:
            if self.log["executor_requests"] >= C.TAU2_MAX_EXECUTOR_REQUESTS_PER_RUN:
                raise RequestLimit("executor request limit reached")
            self.log["executor_requests"] += 1
            model = self.setup["executor"]
            final, row = call_claude(self.meter, dict(self.ctx, turn=self.log["executor_requests"]), model=model,
                                     system=self.system, messages=state.messages, tools=self.api_tools,
                                     advisor=self.setup["advisor"],
                                     advisor_uses_left=max(0, C.ADVISOR_MAX_USES - turn_advisor_calls),
                                     effort=C.EFFORT[model], thinking=C.THINKING)
            turn_advisor_calls += row["advisor_calls"]
            self.log["advisor_calls"] += row["advisor_calls"]
            self.log["call_rows"].append(row)
            state.messages.append({"role": "assistant", "content": dump_blocks(final.content)})
            if final.stop_reason == "pause_turn":
                continue
            if final.stop_reason in ("refusal", "max_tokens"):
                self.log["stop_events"].append(final.stop_reason)
            text = "\n".join(b.text for b in final.content if b.type == "text").strip()
            uses = [b for b in final.content if b.type == "tool_use"]
            jev_uses = [u for u in uses if u.name == "ask_jev" and self.setup["jev"]]
            env_uses = [u for u in uses if u not in jev_uses]
            jev_results = []
            for u in jev_uses:
                jin = u.input if isinstance(u.input, dict) else {}
                out, is_err, jrow = call_jev(self.meter, dict(self.ctx, turn=self.log["executor_requests"]), jin)
                self.log["jev_calls"].append({"turn": self.log["executor_requests"], "input": jin,
                                              "answer": jrow.get("jev_answer"), "error": jrow.get("error"),
                                              "cost_usd": jrow.get("cost_usd"), "model": jrow.get("jev_model_served")})
                jev_results.append({"type": "tool_result", "tool_use_id": u.id, "content": redact(out),
                                    **({"is_error": True} if is_err else {})})
            if env_uses:
                state.pending = jev_results
                calls = [ToolCall(id=u.id, name=u.name, arguments=u.input if isinstance(u.input, dict) else {},
                                  requestor="assistant") for u in env_uses]
                return AssistantMessage(role="assistant", content=text or None, tool_calls=calls), state
            if jev_results:
                state.messages.append({"role": "user", "content": jev_results})
                continue
            return AssistantMessage(role="assistant", content=text or "(no reply)"), state


class ClaudeUser(UserSimulator):
    """tau2 UserSimulator whose LLM call goes to a fixed Claude model."""

    def __init__(self, *a, meter=None, ctx=None, log=None, **kw):
        super().__init__(*a, **kw)
        self._meter, self._ctx, self._log = meter, ctx, log

    def _generate_next_message(self, message, state):
        if isinstance(message, MultiToolMessage):
            state.messages.extend(message.tool_messages)
        elif isinstance(message, ToolMessage):
            state.messages.append(message)
        elif message.has_content() or message.is_tool_call():
            state.messages.append(message)
        msgs = []
        for m in state.flip_roles():
            role = "user" if m.role == "user" else "assistant"
            text = (m.content or "").strip()
            if not text:
                continue
            if msgs and msgs[-1]["role"] == role:
                msgs[-1]["content"] += "\n\n" + text
            else:
                msgs.append({"role": role, "content": text})
        self._log["user_requests"] += 1
        s = C.USER_SIM_SETTINGS
        final, row = call_claude(self._meter, dict(self._ctx, turn=self._log["user_requests"]), model=C.USER_SIM_MODEL,
                                 system=[{"type": "text", "text": self.system_prompt}], messages=msgs,
                                 max_tokens=s["max_tokens"], effort=s["effort"], thinking=s["thinking"],
                                 role="user_simulator")
        self._log["user_call_rows"].append(row)
        text = "\n".join(b.text for b in final.content if b.type == "text").strip() or "(no reply)"
        return UserMessage(role="user", content=text)


def run_tau2(meter, setup, task_id: str, ctx: dict) -> dict:
    task = [t for t in get_tasks("base") if t.id == task_id][0]
    env = get_environment()
    log = {"executor_requests": 0, "user_requests": 0, "advisor_calls": 0, "jev_calls": [], "call_rows": [],
           "user_call_rows": [], "stop_events": []}
    agent = ClaudeAgent(env.get_tools(), env.get_policy(), setup, meter, dict(ctx, role_hint="executor"), log)
    user = ClaudeUser(llm="claude-user-sim", instructions=task.user_scenario, tools=None,
                      meter=meter, ctx=ctx, log=log)
    orch = Orchestrator(domain="airline", agent=agent, user=user, environment=env, task=task,
                        max_steps=C.TAU2_MAX_STEPS, max_errors=C.TAU2_MAX_ERRORS)
    t0 = time.time()
    status, sim, err = "completed", None, None
    try:
        sim = run_simulation(orch, evaluation_type=EvaluationType.ALL,
                             communicate_scoring=CommunicateScoring(scorer=CommunicateScorer.SUBSTRING))
    except RequestLimit as e:
        status, err = "request_limit", str(e)
    except Exception as e:  # noqa: BLE001 - recorded, run scored 0
        if type(e).__name__ == "CapReached":
            raise
        status, err = "error", f"{type(e).__name__}: {redact(str(e))[:2000]}"
    rec = {"status": status, "error": err, "wall_time_s": round(time.time() - t0, 2), "log": log,
           "agent_messages": agent_state_messages(orch)}
    if sim is not None:
        ri = sim.reward_info
        rec["tau2_termination_reason"] = sim.termination_reason.value
        rec["tau2_reward_info"] = json.loads(ri.model_dump_json()) if ri else None
        rec["tau2_messages"] = [json.loads(m.model_dump_json(exclude={"raw_data"})) for m in sim.messages]
    return rec


def agent_state_messages(orch):
    st = getattr(orch, "agent_state", None)
    return list(getattr(st, "messages", []) or [])


def grade_tau2(rec: dict) -> dict:
    ri = rec.get("tau2_reward_info") or {}
    reward = float(ri.get("reward") or 0.0) if rec.get("status") == "completed" else 0.0
    reqs = [{"id": "tau2_reward", "pass": reward == 1.0,
             "reason": f"tau2 reward {reward} (termination {rec.get('tau2_termination_reason')}, status {rec.get('status')})"}]
    db = ri.get("db_check")
    if db is not None:
        reqs.append({"id": "db_match", "pass": bool(db.get("db_match")), "reason": f"db_reward {db.get('db_reward')}"})
    for i, c in enumerate(ri.get("communicate_checks") or []):
        reqs.append({"id": f"communicate_{i}", "pass": bool(c.get("met")), "reason": str(c.get("info"))[:200]})
    return {"score": reward, "requirements": reqs}

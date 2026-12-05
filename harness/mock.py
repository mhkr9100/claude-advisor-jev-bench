"""Offline mock back-end for harness tests (no API calls, no spend). Its output is never published.

The mock model: on the first request it calls the advisor (advisor set-ups, encrypted-style result) and ask_jev
(Jev set-ups); then it calls the task's first client tool once if it has one; then it ends its turn without
submitting (to exercise the nudge); after the nudge it calls the submit tool with the task's gold submission.
Jev calls are answered locally by fake_jev when BENCH_FAKE_JEV=1 (set by this module).
"""
from __future__ import annotations

import json
import os
import random
import uuid

os.environ["BENCH_FAKE_JEV"] = "1"


SCALE = float(os.environ.get("MOCK_USAGE_SCALE", "1"))


def _usage(advisor_model, n_adv):
    u = _usage1(advisor_model, n_adv)
    for it in u.get("iterations", []) + [u]:
        for k in ("input_tokens", "output_tokens"):
            if k in it:
                it[k] = int(it[k] * SCALE)
    return u


def _usage1(advisor_model, n_adv):
    its = [{"type": "message", "input_tokens": 1200, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0,
            "output_tokens": 300}]
    for _ in range(n_adv):
        its.append({"type": "advisor_message", "model": advisor_model, "input_tokens": 1500,
                    "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0, "output_tokens": 700})
        its.append({"type": "message", "input_tokens": 1500, "cache_read_input_tokens": 0,
                    "cache_creation_input_tokens": 0, "output_tokens": 200})
    top = {"input_tokens": sum(i["input_tokens"] for i in its if i["type"] == "message"),
           "output_tokens": sum(i["output_tokens"] for i in its if i["type"] == "message"),
           "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}
    if n_adv:
        top["iterations"] = its
    return top


class MockBackend:
    batch = True

    def __init__(self, raw_dir):
        from tasks import get_tasks
        from tasks.hard import get_hard_tasks
        self.tasks = {t.id: t for t in get_tasks(include_depth=True, all_tiers=True) + get_hard_tasks()}
        self.dir = raw_dir
        os.makedirs(raw_dir, exist_ok=True)

    def _respond(self, req):
        p = req["params"]
        msgs = p["messages"]
        tools = {t.get("name"): t for t in p["tools"]}
        adv = next((t for t in p["tools"] if t.get("type") == "advisor_20260301"), None)
        import re
        task_id = re.match(r"^r\d+_(.+)_s\d\d_t\d\d_a\d+$", req["custom_id"]).group(1)
        task = self.tasks.get(task_id)
        content = [{"type": "thinking", "thinking": "", "signature": "mock"}]
        n_adv = 0
        last = msgs[-1]
        first = len(msgs) == 1
        nudged = isinstance(last["content"], str) and "You have not called" in last["content"]
        if first and adv:
            n_adv = 1
            content += [{"type": "server_tool_use", "id": "srvtoolu_" + uuid.uuid4().hex[:8], "name": "advisor",
                         "input": {}},
                        {"type": "advisor_tool_result", "tool_use_id": "x",
                         "content": {"type": "advisor_redacted_result", "encrypted_content": "mock",
                                     "stop_reason": "end_turn"}}]
        stop = "end_turn"
        if nudged:
            gold, _ = task.gold()
            content.append({"type": "tool_use", "id": "toolu_" + uuid.uuid4().hex[:8],
                            "name": task.submit_tool["name"], "input": gold})
            stop = "tool_use"
        elif first:
            uses = []
            if "ask_jev" in tools:
                uses.append({"type": "tool_use", "id": "toolu_" + uuid.uuid4().hex[:8], "name": "ask_jev",
                             "input": {"state": "x", "question": "Is x?", "type": "noul"}})
            client_tools = [t for t in task.tools if t["name"] in ("list_files", "read_file")]
            if client_tools:
                nm = client_tools[0]["name"]
                inp = {} if nm == "list_files" else {"path": next(iter(task.files), "x")}
                uses.append({"type": "tool_use", "id": "toolu_" + uuid.uuid4().hex[:8], "name": nm, "input": inp})
            if uses:
                content += uses
                stop = "tool_use"
            else:
                content.append({"type": "text", "text": "Thinking about it."})
        else:
            content.append({"type": "text", "text": "I am done."})
        msg = {"id": "msg_mock", "type": "message", "role": "assistant", "model": p["model"], "content": content,
               "stop_reason": stop, "usage": _usage(adv["model"] if adv else None, n_adv)}
        if random.random() < 0.03:
            return {"custom_id": req["custom_id"], "result": {"type": "errored", "error": {
                "type": "error", "error": {"type": "overloaded_error", "message": "mock overload"}}}}
        return {"custom_id": req["custom_id"], "result": {"type": "succeeded", "message": msg}}

    def submit(self, requests):
        bid = "mockbatch_" + uuid.uuid4().hex[:12]
        json.dumps(requests)  # params must be JSON-serialisable, as for the real API
        with open(os.path.join(self.dir, bid + ".json"), "w") as f:
            json.dump([self._respond(r) for r in requests], f)
        import time
        time.sleep(0.2)
        return bid

    def poll(self, bid):
        return {"status": "ended", "created_at": "mock", "ended_at": "mock", "request_counts": {}}

    def results(self, bid):
        return json.load(open(os.path.join(self.dir, bid + ".json")))

    def find_batch(self, custom_ids, created_after, known=None):
        return None

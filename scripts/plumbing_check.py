"""The single, disclosed plumbing check (run once, after the pre-registration push, before any counted run).

One throwaway Message Batch with one request (Haiku 5.5 executor + Haiku 5.5 advisor + ask_jev), sent through the
same Batch back-end as the benchmark, verifies: (1) the batch path accepts the advisor tool; (2) usage.iterations
is parsed and priced; (3) the ask_jev round trip to TypeSafe works. No second request is sent.
Logged to data/plumbing_check/ only; never counted in results. Its spend counts against both caps.
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from harness import config as C  # noqa: E402
from harness import prompts as P  # noqa: E402
from harness.api import BatchBackend  # noqa: E402
from harness.jev import call_jev  # noqa: E402
from harness.meter import Meter, now_utc  # noqa: E402
from harness.pricing import price_usage  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    d = os.path.join(ROOT, "data", "plumbing_check")
    os.makedirs(d, exist_ok=True)
    if os.path.exists(os.path.join(d, "report.json")):
        print("plumbing check already done; not repeating")
        return 0
    ledger = os.path.join(d, "calls.jsonl")
    meter = Meter(os.path.join(ROOT, "data"))
    params = {
        "model": C.HAIKU, "max_tokens": 4096,
        "system": [{"type": "text", "text": P.ADVISOR_BLOCK + "\n\nThis is a plumbing check of a test harness."}],
        "tools": [C.JEV_TOOL, C.advisor_tool(C.HAIKU)],
        "messages": [{"role": "user", "content": (
            "Plumbing check. First call the advisor tool once. Then call ask_jev once with state "
            "'Flight PC214 arrived 3 hours late because of a crew shortage.', question 'Was the flight late because "
            "of something under the airline's control?', type 'noul'. Do nothing else.")}],
        "thinking": C.THINKING, "output_config": {"effort": C.EFFORT[C.HAIKU]},
    }
    be = BatchBackend()
    t0 = time.time()
    bid = be.submit([{"custom_id": "plumbing_check_1", "params": params}])
    print("submitted", bid, flush=True)
    while be.poll(bid)["status"] != "ended":
        time.sleep(15)
    info = be.poll(bid)
    res = be.results(bid)[0]
    report = {"batch_id": bid, "submitted_to_ended_s": round(time.time() - t0, 1), "poll": info,
              "result_type": res["result"]["type"]}
    if res["result"]["type"] != "succeeded":
        report["error"] = res["result"]
    else:
        msg = res["result"]["message"]
        iters = price_usage(C.HAIKU, msg.get("usage") or {}, batch=True)
        row = {"setup": "plumbing_check", "role": "executor+advisor (all iterations)", "batch": True, "batch_id": bid,
               "custom_id": "plumbing_check_1", "round": 0, "usage_raw": msg.get("usage"), "iterations": iters,
               "cost_list_usd": round(sum(i["cost_list_usd"] for i in iters), 8),
               "cost_usd": round(sum(i["cost_usd"] for i in iters), 8),
               "cost_cap_usd": round(sum(i["cost_cap_usd"] for i in iters), 8), "stop_reason": msg.get("stop_reason"),
               "dedupe_key": f"{bid}:plumbing", "sent_utc": now_utc()}
        meter.record("anthropic", row, ledger)
        blocks = msg.get("content") or []
        report.update(stop_reason=msg.get("stop_reason"), block_types=[b.get("type") for b in blocks],
                      iterations=iters, cost=row["cost_usd"], cost_cap=row["cost_cap_usd"],
                      advisor_results=[(b.get("content") or {}).get("type") for b in blocks
                                       if b.get("type") == "advisor_tool_result"])
        jev = []
        for b in blocks:
            if b.get("type") == "tool_use" and b.get("name") == "ask_jev":
                out, is_err, jrow = call_jev(meter, {"setup": "plumbing_check", "round": 0}, b.get("input") or {},
                                             ledger)
                jev.append({"input": b.get("input"), "answer": jrow.get("jev_answer"), "error": jrow.get("error"),
                            "cost_usd": jrow.get("cost_usd"), "model": jrow.get("jev_model_served")})
        report["jev"] = jev
        with open(os.path.join(d, "transcript.json"), "w") as f:
            json.dump({"request": params, "response": msg}, f, indent=1)
    report["checks"] = {
        "advisor_iteration_parsed": any(i["type"] == "advisor_message" for i in report.get("iterations", [])),
        "advisor_result_types": report.get("advisor_results"),
        "jev_round_trip": any(j.get("answer") for j in report.get("jev", [])),
    }
    with open(os.path.join(d, "report.json"), "w") as f:
        json.dump(report, f, indent=1)
    print(json.dumps(report["checks"], indent=1))
    print("spent", meter.snapshot())
    return 0


if __name__ == "__main__":
    sys.exit(main())

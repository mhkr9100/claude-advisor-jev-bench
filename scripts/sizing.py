"""Pre-registered sizing arithmetic for the hybrid design (no API calls).

Inputs: exact first-request prompt sizes (data/sizing_token_counts.json, from the free count_tokens endpoint), the
official prices (harness/config.py), the documented advisor output (advisor-tool.md: mean 630-840 tokens per call at
max_tokens 2048; 1,400-1,800 on lighter workloads without a cap), and STATED ASSUMPTIONS for what the docs do not
give: requests per run, tool-result sizes, executor output per request, consults per run, Jev call rate.
Run: python -m scripts.sizing   (prints the tables used in PLAN.md)
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from harness import config as C  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H, S, O, F = C.HAIKU, C.SONNET, C.OPUS, C.FABLE

# Requests per run (no Jev call) and tool-result tokens added per request, by task (assumptions from task design:
# tasks without client tools end with the submit call in one request).
REQS = {"s1": 1, "s2": 3, "s3": 1, "s4": 3, "s5": 3, "s6": 1, "s7": 3, "s8": 1, "s9": 5, "d1": 8}
TOOL_TOKENS = {"s1": 0, "s2": 700, "s3": 0, "s4": 500, "s5": 300, "s6": 0, "s7": 400, "s8": 0, "s9": 500, "d1": 600}
SCEN = {
    #             executor output tokens per request         consults/advisor run  advisor out  Jev calls/Jev run
    "low": dict(out={H: 400, S: 800, O: 500, F: 800}, consults=1.0, adv_out=630, jev=0.3),
    "central": dict(out={H: 900, S: 1800, O: 1100, F: 1800}, consults=1.5, adv_out=840, jev=0.5),
    "high": dict(out={H: 1800, S: 3500, O: 2200, F: 3500}, consults=2.5, adv_out=1400, jev=1.0),
}
ADV_SYS = 500  # advisor's own system prompt (not published; assumption)


def run_cost(task, setup, p0, sc, adv_at_list=True):
    """(cap-meter cost, billing estimate) of one run at batch prices."""
    key = task[:2]
    track2 = task.startswith("d1")
    e, a, jev = setup["executor"], setup["advisor"], setup["jev"]
    n = REQS[key] + (sc["jev"] if jev else 0)
    tool = TOOL_TOKENS[key] + (150 if jev else 0)
    out = sc["out"][e]
    pi, p5, p1, pr, po = C.PRICES[e]
    exec_cost, ctx, prev = 0.0, p0, 0
    nn = int(n) + (1 if n % 1 >= 0.5 else 0)
    for i in range(max(1, nn)):
        if track2:  # automatic 1h caching: new tokens written at 1h price, earlier prefix read
            exec_cost += ((ctx - prev) * p1 + prev * pr) / 1e6
            prev = ctx
        else:
            exec_cost += ctx * pi / 1e6
        exec_cost += out * po / 1e6
        ctx += out + tool
    exec_cost *= C.BATCH_MULTIPLIER
    adv_cap = adv_bill = 0.0
    if a:
        ai, _, _, _, ao = C.PRICES[a]
        k = sc["consults"]
        adv_ctx = (p0 + ctx) / 2 + ADV_SYS
        list_cost = k * (adv_ctx * ai + sc["adv_out"] * ao) / 1e6
        reread = k * ((p0 + ctx) / 2) * (pr if track2 else pi) / 1e6 * C.BATCH_MULTIPLIER
        adv_cap = list_cost + reread
        adv_bill = list_cost * C.BATCH_MULTIPLIER + reread
    return exec_cost + adv_cap, exec_cost + adv_bill


def main():
    tc = json.load(open(os.path.join(ROOT, "data", "sizing_token_counts.json")))
    from tasks import get_tasks
    core = [t.id for t in get_tasks(round_no=2)]
    allr1 = [t.id for t in get_tasks(round_no=1)]
    lines = ["| scenario | round 1 (19 tasks) cap / bill | round 2 (10 tasks) | round 3 | total cap-meter | total billing est. |",
             "|---|---|---|---|---|---|"]
    detail = {}
    for name, sc in SCEN.items():
        per_task = {}
        for tid in allr1:
            cap = bill = 0.0
            for s in C.SETUPS:
                p0 = tc[tid][s["executor"]][s["kind"]]
                c, b = run_cost(tid, s, p0, sc)
                cap += c
                bill += b
            per_task[tid] = (cap, bill)
        r1 = [sum(per_task[t][i] for t in allr1) for i in (0, 1)]
        r2 = [sum(per_task[t][i] for t in core) for i in (0, 1)]
        tot = [r1[i] + 2 * r2[i] for i in (0, 1)]
        detail[name] = {t: [round(v, 3) for v in per_task[t]] for t in allr1}
        lines.append(f"| {name} | ${r1[0]:.2f} / ${r1[1]:.2f} | ${r2[0]:.2f} / ${r2[1]:.2f} | ${r2[0]:.2f} / "
                     f"${r2[1]:.2f} | ${tot[0]:.2f} | ${tot[1]:.2f} |")
    print("\n".join(lines))
    print("\nper task, all 28 set-ups, one round (cap-meter $, billing $):")
    for t in allr1:
        print(f"  {t:12s} " + "  ".join(f"{n}: {detail[n][t][0]:.2f}/{detail[n][t][1]:.2f}" for n in SCEN))
    with open(os.path.join(ROOT, "data", "sizing.json"), "w") as f:
        json.dump({"assumptions": {"requests": REQS, "tool_tokens": TOOL_TOKENS,
                                   "scenarios": {k: dict(v, out={C.SHORT[m]: x for m, x in v["out"].items()})
                                                 for k, v in SCEN.items()}, "advisor_system_tokens": ADV_SYS},
                   "per_task": detail, "table_markdown": "\n".join(lines)}, f, indent=1)


if __name__ == "__main__":
    main()

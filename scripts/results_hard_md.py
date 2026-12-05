"""Write RESULTS-HARD.md from data/hard_ext/report.json and the extension ledgers (run scripts/report_hard.py first).
Every number is computed from the data. Run: python -m scripts.results_hard_md"""
import json
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from harness import config as C  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data", "hard_ext")


def rj(p):
    return [json.loads(x) for x in open(p) if x.strip()] if os.path.exists(p) else []


def pct(x):
    return "-" if x is None else f"{100 * x:.0f}%"


def money(x):
    return "-" if x is None else f"${x:.4f}"


def main():
    rep = json.load(open(os.path.join(D, "report.json")))
    calls = rj(os.path.join(D, "calls.jsonl"))
    runs = rj(os.path.join(D, "runs.jsonl"))
    main_calls = rj(os.path.join(ROOT, "data", "calls.jsonl")) + rj(os.path.join(ROOT, "data", "plumbing_check",
                                                                                  "calls.jsonl"))
    cap = sum(c.get("cost_cap_usd", c.get("cost_usd")) or 0 for c in calls if c["provider"] == "anthropic")
    bill = sum(c.get("cost_usd") or 0 for c in calls if c["provider"] == "anthropic")
    tot_cap = cap + sum(c.get("cost_cap_usd", c.get("cost_usd")) or 0 for c in main_calls
                        if c["provider"] == "anthropic")
    rounds = sorted({r["round"] for r in runs})
    keep = set(rep["complete_cells"])
    use = [r for r in runs if f"r{r['round']}:{r['task_id']}" in keep]
    by_round = defaultdict(float)
    for c in calls:
        by_round[c.get("round")] += c.get("cost_cap_usd", c.get("cost_usd")) or 0
    n_correct = sum(r["correct"] for r in use)
    errs = sum(1 for c in calls if c.get("error"))
    adv_res = [a for r in use for a in r["advisor_results"]]
    caps = sum(1 for a in adv_res if a.get("stop_reason") == "max_tokens")
    L = ["# Results: hard extension (amendment A4)", "",
         "> Added after the main results showed a ceiling; designed after seeing those results. Jev was dropped by "
         "Hemanth's decision after no model called it in 546 runs of the main benchmark, a results-informed choice. "
         "The main benchmark's results (RESULTS.md) are unchanged.", "",
         "## Data", "",
         f"- Set-ups: the 14 non-Jev set-ups. Tasks: {', '.join(sorted(rep['tasks']))}. Rounds run: {rounds}.",
         f"- Runs used: {len(use)} in {len(keep)} complete (round, task) cells. Incomplete cells excluded: "
         f"{', '.join(rep['incomplete_cells']) or 'none'}.",
         f"- Correct runs (score exactly 1.0): {n_correct} of {len(use)}. Requests that failed: {errs}.",
         f"- Advisor results: {len(adv_res)}, of which {caps} stopped at the 2,048-token cap.",
         f"- Spend (extension): ${bill:.2f} billing estimate, ${cap:.2f} on the cap meter. By round (cap meter): "
         + ", ".join(f"round {k}: ${v:.2f}" for k, v in sorted(by_round.items())) + ".",
         f"- Total metered Anthropic spend, main run plus extension: ${tot_cap:.2f} of the $77 stop. Jev: no calls.",
         "", "## Per task (pre-registered rules)", "",
         "| task | best quality | uninformative (best solo >= 95%) | best value (cost per correct) |",
         "|---|---|---|---|"]
    for t, v in rep["tasks"].items():
        bq = v["best_quality"]
        L.append(f"| {t} | {len(bq)} set-ups tied at {pct(v['best_quality_score'])}" if len(bq) > 3 else
                 f"| {t} | {', '.join(bq)} ({pct(v['best_quality_score'])})")
        L[-1] += f" | {'yes' if v['uninformative'] else 'no'} | {v['best_value'] or '-'} |"
    L += ["", "## Per set-up, all hard tasks", "",
          "| set-up | mean score | correct/runs | cost per correct | consult rate | advice delivered | advisor cap hits |",
          "|---|---|---|---|---|---|---|"]
    for s in [x["id"] for x in C.SETUPS if not x["jev"]]:
        o = rep["overall"][s]
        L.append(f"| {s} | {pct(o['mean'])} | {o['correct']}/{o['runs']} | {money(o['cost_per_correct'])} | "
                 f"{pct(o['consult_rate'])} | {pct(o['delivered_rate'])} | {o['advisor_cap_hits']} |")
    L += ["", "Per-task tables (with run-to-run ranges) are in `data/hard_ext/report_tables.md`.", ""]
    with open(os.path.join(D, "results_generated.md"), "w") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L[:14]))


if __name__ == "__main__":
    main()

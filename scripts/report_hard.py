"""Pre-registered analysis of the hard extension (PLAN.md amendment A4). Reads data/hard_ext/runs.jsonl, keeps only
complete (round, task) cells (all 14 set-ups finished), and writes data/hard_ext/report.json and report_tables.md.
Run: python -m scripts.report_hard"""
import json
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from harness import config as C  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data", "hard_ext")
SOLO = {"haiku", "sonnet", "opus", "fable"}


def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else None


def pct(x):
    return "-" if x is None else f"{100 * x:.0f}%"


def money(x):
    return "-" if x is None else f"${x:.4f}"


def main():
    p = os.path.join(D, "runs.jsonl")
    runs = [json.loads(x) for x in open(p) if x.strip()] if os.path.exists(p) else []
    ids = [s["id"] for s in C.SETUPS if not s["jev"]]
    cells = defaultdict(dict)
    for r in runs:
        cells[(r["round"], r["task_id"])][r["setup"]] = r
    complete = {k: v for k, v in cells.items() if set(v) >= set(ids)}
    use = [r for v in complete.values() for r in v.values()]
    tasks = sorted({r["task_id"] for r in use})
    out = {"n_runs_used": len(use), "complete_cells": sorted(f"r{a}:{b}" for a, b in complete),
           "incomplete_cells": sorted(f"r{a}:{b}" for a, b in cells if (a, b) not in complete), "tasks": {}}
    md = [f"Runs used: {len(use)} in {len(complete)} complete cells (14 set-ups each); incomplete cells excluded: "
          f"{', '.join(out['incomplete_cells']) or 'none'}\n"]
    for t in tasks:
        st = {}
        for s in ids:
            rs = [r for r in use if r["task_id"] == t and r["setup"] == s]
            byr = defaultdict(list)
            for r in rs:
                byr[r["round"]].append(r["score"])
            rm = [mean(v) for v in byr.values()]
            ncor = sum(r["correct"] for r in rs)
            st[s] = {"mean": mean(r["score"] for r in rs), "min_round": min(rm) if rm else None,
                     "max_round": max(rm) if rm else None, "rounds": len(rm), "correct": ncor, "runs": len(rs),
                     "cost_per_correct": (sum(r["cost_total_usd"] for r in rs) / ncor) if ncor else None,
                     "mean_cost": mean(r["cost_total_usd"] for r in rs),
                     "consult_rate": mean(1.0 if r["advisor_consulted"] else 0.0 for r in rs) if C.SETUP_BY_ID[s][
                         "advisor"] else None,
                     "delivered_rate": mean(1.0 if r["advisor_iterations"] > 0 else 0.0 for r in rs) if
                     C.SETUP_BY_ID[s]["advisor"] else None,
                     "advisor_cap_hits": sum(1 for r in rs for a in r["advisor_results"]
                                             if a.get("stop_reason") == "max_tokens"),
                     "advisor_results": sum(len(r["advisor_results"]) for r in rs),
                     "mean_output_tokens": mean(r["executor_output_tokens"] + r["advisor_output_tokens"] for r in rs),
                     "mean_requests": mean(r["n_requests"] for r in rs)}
        best_q = max((v["mean"] for v in st.values() if v["mean"] is not None), default=None)
        best = [s for s, v in st.items() if v["mean"] == best_q]
        vals = [(v["cost_per_correct"], s) for s, v in st.items() if v["cost_per_correct"] is not None]
        solo_best = max((st[s]["mean"] for s in SOLO if st[s]["mean"] is not None), default=None)
        out["tasks"][t] = {"setups": st, "best_quality": best, "best_quality_score": best_q,
                           "best_value": min(vals)[1] if vals else None,
                           "uninformative": solo_best is not None and solo_best >= 0.95}
        md.append(f"\n### {t}{' (UNINFORMATIVE: best solo >= 95%)' if out['tasks'][t]['uninformative'] else ''}\n"
                  f"Best quality: {', '.join(best)} ({pct(best_q)}); best value (cost per correct): "
                  f"{out['tasks'][t]['best_value'] or '-'}\n")
        md.append("| set-up | mean score | round range | correct/runs | cost per correct | consult | delivered | "
                  "advisor cap hits | mean cost/run |")
        md.append("|---|---|---|---|---|---|---|---|---|")
        for s in ids:
            v = st[s]
            md.append(f"| {s} | {pct(v['mean'])} | {pct(v['min_round'])}-{pct(v['max_round'])} | "
                      f"{v['correct']}/{v['runs']} | {money(v['cost_per_correct'])} | {pct(v['consult_rate'])} | "
                      f"{pct(v['delivered_rate'])} | {v['advisor_cap_hits']}/{v['advisor_results']} | "
                      f"{money(v['mean_cost'])} |")
    md.append("\n### Overall (all hard tasks)\n")
    md.append("| set-up | mean score | correct/runs | cost per correct | consult | delivered | advisor cap hits | "
              "total cost |")
    md.append("|---|---|---|---|---|---|---|---|")
    overall = {}
    for s in ids:
        rs = [r for r in use if r["setup"] == s]
        ncor = sum(r["correct"] for r in rs)
        tot = sum(r["cost_total_usd"] for r in rs)
        adv = C.SETUP_BY_ID[s]["advisor"]
        overall[s] = {"mean": mean(r["score"] for r in rs), "correct": ncor, "runs": len(rs),
                      "cost_per_correct": tot / ncor if ncor else None, "total_cost": tot,
                      "consult_rate": mean(1.0 if r["advisor_consulted"] else 0.0 for r in rs) if adv else None,
                      "delivered_rate": mean(1.0 if r["advisor_iterations"] > 0 else 0.0 for r in rs) if adv else None,
                      "advisor_cap_hits": sum(1 for r in rs for a in r["advisor_results"]
                                              if a.get("stop_reason") == "max_tokens")}
        o = overall[s]
        md.append(f"| {s} | {pct(o['mean'])} | {o['correct']}/{o['runs']} | {money(o['cost_per_correct'])} | "
                  f"{pct(o['consult_rate'])} | {pct(o['delivered_rate'])} | {o['advisor_cap_hits']} | ${tot:.2f} |")
    out["overall"] = overall
    os.makedirs(D, exist_ok=True)
    with open(os.path.join(D, "report.json"), "w") as f:
        json.dump(out, f, indent=1)
    with open(os.path.join(D, "report_tables.md"), "w") as f:
        f.write("\n".join(md) + "\n")
    print(md[0])


if __name__ == "__main__":
    main()

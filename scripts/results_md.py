"""Compose the data sections of RESULTS.md (written to data/results_generated.md) from data/report.json (scripts/report.py) and the ledgers. Numbers come only from the data.
Run after: python -m scripts.report.   Run: python -m scripts.results_md"""
import json
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from harness import config as C  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KINDS = ("solo", "solo+jev", "advisor", "advisor+jev")


def rj(name):
    p = os.path.join(ROOT, "data", name)
    return [json.loads(x) for x in open(p) if x.strip()] if os.path.exists(p) else []


def pct(x):
    return "-" if x is None else f"{100 * x:.0f}%"


def money(x):
    return "-" if x is None else f"${x:.4f}"


def main():
    rep = json.load(open(os.path.join(ROOT, "data", "report.json")))
    calls, runs = rj("calls.jsonl"), rj("runs.jsonl")
    pc = rj("plumbing_check/calls.jsonl")
    keep = {tuple(c.split(":", 1)) for c in rep["complete_cells"]}
    def ck(r):
        return ("rbreadth" if r["task_id"].endswith("_breadth") else f"r{r['round']}", r["task_id"])
    use = [r for r in runs if ck(r) in keep]
    cap = sum(r.get("cost_cap_usd", r.get("cost_usd")) or 0 for r in calls + pc if r["provider"] == "anthropic")
    bill = sum(r.get("cost_usd") or 0 for r in calls + pc if r["provider"] == "anthropic")
    jev = sum(r.get("cost_usd") or 0 for r in calls + pc if r["provider"] == "typesafe")
    rounds = sorted({r["round"] for r in use})
    L = ["# Results", "",
         "Every number below is computed by `scripts/report.py` and `scripts/results_md.py` from the raw data in "
         "`data/`. The rules are those pre-registered in PLAN.md section 10. Only complete (round, task) cells are "
         "used: a cell counts only if all 28 set-ups finished it.", "",
         "## Data", "",
         f"- Runs used: {len(use)} in {len(keep)} complete cells; rounds with data: {rounds}.",
         f"- Incomplete cells excluded: {', '.join(rep['incomplete_cells']) or 'none'}.",
         f"- Spend: Anthropic ${bill:.2f} billing estimate (${cap:.2f} on the cap meter, which counts advisor "
         f"iterations at list price), and Jev ${jev:.4f}. Both include the disclosed plumbing check.", ""]
    # per-step summary
    L += ["## Best set-up per step (pre-registered rules)", "",
          "| step | best quality (core mean) | best solo | best +Jev | best advisor | best advisor+Jev | best value "
          "(cost per correct, core) | flag |", "|---|---|---|---|---|---|---|---|"]
    for lab, st in rep["steps"].items():
        S = st["setups"]

        def best(kind):
            c = [(v["core_mean"], s) for s, v in S.items() if C.SETUP_BY_ID[s]["kind"] == kind
                 and v["core_mean"] is not None]
            if not c:
                return "-"
            m = max(c)[0]
            return ", ".join(s for v, s in c if v == m) + f" ({pct(m)})"
        bv = st["best_value_core"]
        L.append(f"| {lab} | {', '.join(st['best_quality']) if len(st['best_quality']) <= 4 else str(len(st['best_quality'])) + ' set-ups tied'} "
                 f"({pct(st['best_quality_score'])}) | {best('solo')} | {best('solo+jev')} | {best('advisor')} | "
                 f"{best('advisor+jev')} | {bv or '-'} ({money(S[bv]['cost_per_correct_core']) if bv else '-'}) | "
                 f"{'uninformative (best solo >= 95%)' if st['uninformative'] else ''} |")
    # by kind and model
    agg = defaultdict(list)
    for r in use:
        agg[(r["executor"], r["setup_kind"])].append(r)
    L += ["", "## By model and set-up kind (all complete cells, short and long tasks)", "",
          "| executor | kind | runs | mean score | correct | advisor consulted | advice delivered | Jev called | "
          "mean cost/run | cost per correct |", "|---|---|---|---|---|---|---|---|---|---|"]
    for m in C.MODELS:
        for k in KINDS:
            rs = agg.get((m, k), [])
            if not rs:
                continue
            n = len(rs)
            cor = sum(r["correct"] for r in rs)
            cons = sum(r["advisor_consulted"] for r in rs) / n if "advisor" in k else None
            deliv = sum(1 for r in rs if r["advisor_iterations"] > 0) / n if "advisor" in k else None
            jc = sum(r["jev_called"] for r in rs) / n if "jev" in k else None
            cost = sum(r["cost_total_usd"] for r in rs)
            L.append(f"| {C.SHORT[m]} | {k} | {n} | {pct(sum(r['score'] for r in rs) / n)} | {cor} | {pct(cons)} | "
                     f"{pct(deliv)} | {pct(jc)} | {money(cost / n)} | {money(cost / cor) if cor else '-'} |")
    L += ["", "## Per-step tables", "", "The tables give the core mean and its run-to-run range, the breadth score, "
          "cost per correct answer, consult and Jev rates, and mean cost per run for every set-up. They are in "
          "`data/report_tables.md`.", ""]
    out = os.path.join(ROOT, "data", "results_generated.md")
    with open(out, "w") as f:
        f.write("\n".join(L) + "\n")
    print("wrote data/results_generated.md (data sections used in RESULTS.md; RESULTS.md itself is not overwritten)")


if __name__ == "__main__":
    main()

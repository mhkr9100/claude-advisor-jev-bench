"""Pre-registered analysis (PLAN.md section 10). Reads data/runs.jsonl, keeps only complete (round, task) cells
(all 28 set-ups finished), and writes data/report.json and data/report_tables.md, which RESULTS.md draws on.
Run: python -m scripts.report"""
import json
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from harness import config as C  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOLO = {"haiku", "sonnet", "opus", "fable"}


def load():
    p = os.path.join(ROOT, "data", "runs.jsonl")
    return [json.loads(x) for x in open(p) if x.strip()] if os.path.exists(p) else []


def mean(xs):
    return sum(xs) / len(xs) if xs else None


def fmt(x, pct=True):
    if x is None:
        return "-"
    return f"{100 * x:.0f}%" if pct else f"${x:.4f}"


def main():
    runs = load()
    ids = [s["id"] for s in C.SETUPS]
    cells = defaultdict(dict)
    for r in runs:
        # breadth tasks are run once: their cell spans rounds (amendment A2); core cells are per round
        key = ("breadth", r["task_id"]) if r["task_id"].endswith("_breadth") else (r["round"], r["task_id"])
        cells[key][r["setup"]] = r
    complete = {k: v for k, v in cells.items() if set(v) >= set(ids)}
    incomplete = sorted(k for k in cells if k not in complete)
    use = [r for k, v in complete.items() for r in v.values()]
    tier = {}
    for r in use:
        tier[r["task_id"]] = "breadth" if r["task_id"].endswith("_breadth") else "core"
    rows = defaultdict(lambda: defaultdict(list))  # (step_label, tier) -> setup -> [runs]
    for r in use:
        lab = "long" if r["track"] == 2 else str(r["step"])
        rows[(lab, tier[r["task_id"]])][r["setup"]].append(r)
    out = {"n_runs_used": len(use), "complete_cells": sorted(f"r{k[0]}:{k[1]}" for k in complete),
           "incomplete_cells": [f"r{k[0]}:{k[1]}" for k in incomplete], "steps": {}}
    md = [f"Runs used: {len(use)} (complete cells: {len(complete)}; incomplete cells excluded: {len(incomplete)})\n"]
    for lab in [str(i) for i in range(1, 10)] + ["long"]:
        core = rows.get((lab, "core"), {})
        br = rows.get((lab, "breadth"), {})
        if not core and not br:
            continue
        st = {}
        for s in ids:
            cr = core.get(s, [])
            b = br.get(s, [])
            cs = [x["score"] for x in cr]
            cm = mean(cs)
            bm = mean([x["score"] for x in b])
            comb = mean([v for v in (cm, bm) if v is not None])

            def cpc(rs):
                ncor = sum(1 for x in rs if x["correct"])
                return (sum(x["cost_total_usd"] for x in rs) / ncor) if ncor else None
            st[s] = {"core_mean": cm, "core_min": min(cs) if cs else None, "core_max": max(cs) if cs else None,
                     "core_rounds": len(cs), "breadth": bm, "combined": comb,
                     "cost_per_correct_core": cpc(cr), "cost_per_correct_all": cpc(cr + b),
                     "consult_rate": mean([1.0 if x["advisor_consulted"] else 0.0 for x in cr + b]) if C.SETUP_BY_ID[s][
                         "advisor"] else None,
                     "jev_rate": mean([1.0 if x["jev_called"] else 0.0 for x in cr + b]) if C.SETUP_BY_ID[s][
                         "jev"] else None,
                     "mean_cost": mean([x["cost_total_usd"] for x in cr + b]),
                     "mean_output_tokens": mean([x["executor_output_tokens"] + x["advisor_output_tokens"]
                                                 for x in cr + b])}
        best_q = max((v["core_mean"] for v in st.values() if v["core_mean"] is not None), default=None)
        best = [s for s, v in st.items() if v["core_mean"] is not None and v["core_mean"] == best_q]
        solo_best = max((st[s]["core_mean"] for s in SOLO if st[s]["core_mean"] is not None), default=None)
        vals = [(v["cost_per_correct_core"], s) for s, v in st.items() if v["cost_per_correct_core"] is not None]
        best_value = min(vals)[1] if vals else None
        out["steps"][lab] = {"setups": st, "best_quality": best, "best_quality_score": best_q,
                             "best_value_core": best_value,
                             "uninformative": solo_best is not None and solo_best >= 0.95}
        md.append(f"\n### Step {lab}{' (UNINFORMATIVE: best solo >= 95%)' if out['steps'][lab]['uninformative'] else ''}"
                  f"\nBest quality (core mean): {', '.join(best) or '-'} ({fmt(best_q)}); best value (cost per correct, "
                  f"core): {best_value or '-'}\n")
        md.append("| set-up | core mean | core range | rounds | breadth | cost/correct (core) | consult rate | Jev rate | "
                  "mean cost/run |")
        md.append("|---|---|---|---|---|---|---|---|---|")
        for s in ids:
            v = st[s]
            md.append(f"| {s} | {fmt(v['core_mean'])} | {fmt(v['core_min'])}-{fmt(v['core_max'])} | {v['core_rounds']} "
                      f"| {fmt(v['breadth'])} | {fmt(v['cost_per_correct_core'], False)} | {fmt(v['consult_rate'])} | "
                      f"{fmt(v['jev_rate'])} | {fmt(v['mean_cost'], False)} |")
    # overall: mean core score across steps 1-9
    md.append("\n### Overall (mean core score over steps 1-9; long task separately)\n")
    md.append("| set-up | mean core score, steps 1-9 | long task | total cost (billing est.) | consult rate | Jev rate |")
    md.append("|---|---|---|---|---|---|")
    overall = {}
    for s in ids:
        per = [out["steps"][str(i)]["setups"][s]["core_mean"] for i in range(1, 10)
               if str(i) in out["steps"] and out["steps"][str(i)]["setups"][s]["core_mean"] is not None]
        lt = out["steps"].get("long", {}).get("setups", {}).get(s, {}).get("core_mean")
        mine = [r for r in use if r["setup"] == s]
        cr = mean([1.0 if r["advisor_consulted"] else 0.0 for r in mine]) if C.SETUP_BY_ID[s]["advisor"] else None
        jr = mean([1.0 if r["jev_called"] else 0.0 for r in mine]) if C.SETUP_BY_ID[s]["jev"] else None
        overall[s] = {"mean_core_steps_1_9": mean(per), "n_steps": len(per), "long": lt,
                      "total_cost": sum(r["cost_total_usd"] for r in mine), "consult_rate": cr, "jev_rate": jr}
        md.append(f"| {s} | {fmt(mean(per))} | {fmt(lt)} | ${overall[s]['total_cost']:.2f} | {fmt(cr)} | {fmt(jr)} |")
    out["overall"] = overall
    # Sensitivity (NOT pre-registered; reported next to the pre-registered score, never replacing it):
    # code-review tasks where a defect has two anchor lines (s6_core R3: lines 4 and 26). Many reviewers reported
    # those two lines as two findings; the pre-registered F1 counts the second as a false alarm. The alternative
    # treats a finding that only overlaps another anchor of an already-matched defect as a duplicate (neutral).
    from tasks.micro.s6 import TASKS as S6, match, WINDOW
    alt = {}
    for t in S6:
        per = defaultdict(list)
        for r in use:
            if r["task_id"] != t.id:
                continue
            fs = [f for f in (((r.get("final_output") or {}).get("submission") or {}).get("findings") or [])
                  if isinstance(f, dict)]
            owner = match(fs, t.DEFECTS, t.FILE)
            matched = set(owner.values())
            dup = 0
            for i, f in enumerate(fs):
                if i in matched:
                    continue
                try:
                    a, b = sorted((int(f.get("line_start")), int(f.get("line_end"))))
                except (TypeError, ValueError):
                    continue
                for j, (_, anchors) in enumerate(t.DEFECTS.values()):
                    if j in owner and len(anchors) > 1 and any(a <= x + WINDOW and b >= x - WINDOW for x in anchors):
                        dup += 1
                        break
            tp, fp = len(owner), len(fs) - len(owner) - dup
            fn = len(t.DEFECTS) - tp
            f1 = 2 * tp / (2 * tp + fp + fn) if (tp + fp + fn) else 0.0
            per[r["setup"]].append({"round": r["round"], "pre_registered": r["score"], "alternative": f1})
        alt[t.id] = {s: {"pre_registered_mean": mean([x["pre_registered"] for x in v]),
                         "alternative_mean": mean([x["alternative"] for x in v]), "runs": v} for s, v in per.items()}
    out["sensitivity_s6_duplicate_anchor"] = alt
    md.append("\n### Sensitivity (not pre-registered): code review, duplicate reports of a two-line defect\n")
    md.append("| set-up | " + " | ".join(f"{t} pre-registered | {t} alternative" for t in alt) + " |")
    md.append("|---|" + "---|---|" * len(alt))
    for s in ids:
        md.append(f"| {s} | " + " | ".join(
            f"{fmt(alt[t].get(s, {}).get('pre_registered_mean'))} | {fmt(alt[t].get(s, {}).get('alternative_mean'))}"
            for t in alt) + " |")
    with open(os.path.join(ROOT, "data", "report.json"), "w") as f:
        json.dump(out, f, indent=1)
    with open(os.path.join(ROOT, "data", "report_tables.md"), "w") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md[:3]))


if __name__ == "__main__":
    main()

import json, os, urllib.request
GOALS = ("The owner wants to publish a benchmark under his own name. It must test all 28 set-ups "
 "(4 Claude models alone, alone with Jev, 10 advisor pairs, 10 advisor pairs with Jev) on all nine software "
 "lifecycle steps, give credible findings that nobody has published, focus on output quality, and spend at most "
 "77 dollars of Claude API credit. Anthropic's documentation says the advisor helps mainly on long, multi-step "
 "agentic tasks with a few hard decisions, and helps little on short single-question tasks. In every plan the runner finishes a run for all 28 set-ups before starting the next run and stops before starting a run it cannot finish, so all set-ups always keep the same number of complete runs.")
PLANS = {
 "breadth_three_runs": dict(desc="Nine lifecycle steps, 2 short hard tasks per step (18 tasks), every set-up runs every task 3 times. No long multi-step task. Advisor uses its default settings.", steps=9, setups=28, cost=(53,106), rounds_guarded=True),
 "breadth_one_run": dict(desc="Nine lifecycle steps, 4 short hard tasks per step (36 tasks), every set-up runs every task once. No long multi-step task. Advisor uses its default settings.", steps=9, setups=28, cost=(35,70), rounds_guarded=True),
 "balanced_adaptive": dict(desc="Nine lifecycle steps, 2 short hard tasks per step (18 tasks) plus 1 long multi-step task of about 8 tool turns. Round 1 runs every set-up on every task. Rounds 2 and 3 run only if the measured cost of round 1 fits in the money left, decided by a rule written before any run, so every set-up always has the same number of complete runs. Advisor uses its default settings.", steps=9, setups=28, cost=(46,90), rounds_guarded=True),
 "thin_three_runs_plus_long": dict(desc="Nine lifecycle steps, 1 short hard task per step (9 tasks) plus 1 long multi-step task of about 8 tool turns, every set-up runs every task 3 times. Advisor uses its default settings.", steps=9, setups=28, cost=(41,83), rounds_guarded=True),
 "breadth_three_runs_short_advice": dict(desc="Same as 2 short hard tasks per step, 3 runs, no long task, but the advisor is told to keep its guidance under 80 words, as suggested in Anthropic's documentation to lower cost.", steps=9, setups=28, cost=(45,90), rounds_guarded=True),
 "hybrid_three_runs_plus_breadth": dict(desc="Nine lifecycle steps. Core: 1 short hard task per step plus 1 long multi-step task of about 8 tool turns, every set-up runs these 3 times. Extra: a second, different short hard task per step, run once by every set-up as a breadth check. Advisor uses its default settings.", steps=9, setups=28, cost=(50,101), rounds_guarded=True),
 "three_steps_deep": dict(desc="Only 3 of the nine lifecycle steps (coding, code review, operations), 4 short tasks each plus 1 long multi-step task, every set-up runs every task 3 times. Advisor uses its default settings.", steps=3, setups=28, cost=(55,95), rounds_guarded=True),
}
Q = {
 "credible_repeats": dict(type="noul", instructions="Would a skeptical reader trust that differences between set-ups measured by `plan` are not just luck from a single run?",
    criteria={"true":"Each set-up is measured more than once on each task, or the plan guarantees repeat runs","false":"Each task is run once, so one lucky or unlucky run could decide a comparison"}),
 "advisor_fair": dict(type="noul", instructions="Does `plan` include a long, multi-step task of the kind `goals` says the advisor is designed for?"),
 "advisor_default": dict(type="noul", instructions="Does `plan` leave the advisor's behaviour at its default settings?",
    criteria={"true":"The advisor is configured the same way Anthropic ships it","false":"The plan tells the advisor to shorten or change its guidance"}),
 "equal_data": dict(type="noul", instructions="If `plan` costs more than expected, will every set-up still end with the same number of complete runs?"),
 "task_variety": dict(type="noul", instructions="Does `plan` give each lifecycle step more than one different task?"),
}
W = {"credible_repeats":0.30,"advisor_fair":0.25,"advisor_default":0.15,"equal_data":0.15,"task_variety":0.15}
key=os.environ["TYPESAFE_API_KEY"]; out={}
for name,p in PLANS.items():
    body={"model":"jev-latest","state":{"goals":GOALS,"plan":p["desc"]},"questions":Q}
    req=urllib.request.Request("https://api.typesafe.ai/v1/systemone",data=json.dumps(body).encode(),headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"})
    r=json.load(urllib.request.urlopen(req,timeout=60))
    ans={k:v["noul"] for k,v in r["answers"].items()}
    out[name]=dict(payload=body,response=r,answers=ans)
json.dump(out,open("jev_runs_v2.json","w"),indent=1)
# decision in code
rows=[]
for name,p in PLANS.items():
    a=out[name]["answers"]; lo,hi=p["cost"]
    ok_cov = p["steps"]==9 and p["setups"]==28
    ok_cost = (lo+hi)/2 <= 77
    score=sum(W[k]*a[k] for k in W)
    unsettled=[k for k,v in a.items() if 0.3<v<0.7]
    rows.append((name,ok_cov,ok_cost,round(score,3),{k:round(v,2) for k,v in a.items()},unsettled,p["cost"]))
rows.sort(key=lambda r:(r[1] and r[2], r[3]), reverse=True)
for r in rows: print(r)
tot=sum(v["response"].get("usage",{}).get("input_tokens",0) for v in out.values()); print("jev input tokens",tot,"~$%.6f"%(tot*0.042e-6))

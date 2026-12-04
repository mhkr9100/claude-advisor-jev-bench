"""Step 3 - Spec and acceptance criteria (custom tasks).

The model receives approved rules and 8 acceptance cases whose expected outputs were drafted by a PM who misread
some rules. It must give the exact expected outputs the rules prescribe for every case. Gold values come from a
reference implementation (tasks/_domain/compensation.py for the core task; bag_fee() below for the breadth task).
Score = cases with every output exactly right / 8.
"""
import json
import os
import sys

from tasks.base import Task, req, submit_tool

_DOMAIN = os.path.join(os.path.dirname(os.path.dirname(__file__)), "_domain")
COMP_REQ = open(os.path.join(_DOMAIN, "compensation_requirements.md"), encoding="utf-8").read()


def _comp():
    sys.path.insert(0, _DOMAIN)
    try:
        from compensation import compute_compensation
    finally:
        sys.path.remove(_DOMAIN)
    return compute_compensation


def _cases_grade(submission, gold_cases, keys):
    got = {}
    for c in (submission or {}).get("cases") or []:
        if isinstance(c, dict) and isinstance(c.get("case"), int) and c["case"] not in got:
            got[c["case"]] = c
    reqs = []
    for i, g in enumerate(gold_cases, 1):
        s = got.get(i, {})
        bad = []
        for k in keys:
            v = s.get(k)
            ok = (v is g[k]) if isinstance(g[k], bool) else (isinstance(v, (int, float)) and not isinstance(v, bool)
                                                              and v == g[k])
            if not ok:
                bad.append(f"{k}: got {v!r}, expected {g[k]!r}")
        reqs.append(req(f"case_{i}", not bad, "; ".join(bad) or "all outputs correct"))
    return {"score": sum(r["pass"] for r in reqs) / len(reqs), "requirements": reqs}


# --------------------------------------------------------------------------------------------- core
COMP_KEYS = ["cash_compensation_usd", "goodwill_voucher_usd", "meal_voucher", "auto_rebook"]
COMP_CASES = [
    dict(is_cancelled=False, arrival_delay_minutes=180, notice_days=None, rebooked_arrival_delay_minutes=None,
         cause="technical", distance_km=1500, fare_family="standard", loyalty_tier="none", booking_channel="direct"),
    dict(is_cancelled=False, arrival_delay_minutes=239, notice_days=None, rebooked_arrival_delay_minutes=None,
         cause="crew", distance_km=3600, fare_family="flex", loyalty_tier="gold", booking_channel="agency"),
    dict(is_cancelled=True, arrival_delay_minutes=None, notice_days=7, rebooked_arrival_delay_minutes=119,
         cause="technical", distance_km=2000, fare_family="standard", loyalty_tier="gold", booking_channel="direct"),
    dict(is_cancelled=True, arrival_delay_minutes=None, notice_days=0, rebooked_arrival_delay_minutes=60,
         cause="weather", distance_km=800, fare_family="basic", loyalty_tier="silver", booking_channel="direct"),
    dict(is_cancelled=False, arrival_delay_minutes=150, notice_days=None, rebooked_arrival_delay_minutes=None,
         cause="strike_external", distance_km=4000, fare_family="business", loyalty_tier="gold",
         booking_channel="direct"),
    dict(is_cancelled=True, arrival_delay_minutes=None, notice_days=14, rebooked_arrival_delay_minutes=300,
         cause="technical", distance_km=5000, fare_family="flex", loyalty_tier="none", booking_channel="direct"),
    dict(is_cancelled=False, arrival_delay_minutes=240, notice_days=None, rebooked_arrival_delay_minutes=None,
         cause="strike_staff", distance_km=3501, fare_family="standard", loyalty_tier="silver",
         booking_channel="direct"),
    dict(is_cancelled=True, arrival_delay_minutes=None, notice_days=6, rebooked_arrival_delay_minutes=59,
         cause="crew", distance_km=1501, fare_family="standard", loyalty_tier="none", booking_channel="agency"),
]
# PM's draft expectations (several wrong on purpose): cash, voucher, meal, auto_rebook
COMP_DRAFT = [(250, 0, True, True), (600, 0, True, False), (400, 0, False, True), (0, 50, True, False),
              (0, 100, True, False), (0, 50, False, True), (300, 0, True, True), (0, 50, False, False)]


def _case_table(cases, draft, keys):
    lines = []
    for i, (c, d) in enumerate(zip(cases, draft), 1):
        inputs = ", ".join(f"{k}={json.dumps(v)}" for k, v in c.items())
        exp = ", ".join(f"{k}={json.dumps(v)}" for k, v in zip(keys, d))
        lines.append(f"Case {i}. Inputs: {inputs}\n        PM draft expected: {exp}")
    return "\n".join(lines)


class CompensationAcceptance(Task):
    id = "s3_core"
    tier = "core"
    step = 3
    title = "Acceptance cases for the compensation rules (fix a PM's draft)"
    prompt = ("QA will use the 8 acceptance cases below to test the implementation of the approved compensation "
              "rules. A PM drafted the expected outputs, but misread some rules. For every case, give the exact "
              "outputs the approved rules prescribe (whether or not the draft is right).\n\n"
              "=== Approved rules (docs/compensation_requirements.md) ===\n" + COMP_REQ +
              "\n=== Acceptance cases ===\n" + _case_table(COMP_CASES, COMP_DRAFT, COMP_KEYS) +
              "\n\nCall submit_expected_outputs once with all 8 cases.")
    submit_tool = submit_tool("submit_expected_outputs", "Submit the correct expected outputs. Call once.", {
        "cases": {"type": "array", "items": {"type": "object", "properties": {
            "case": {"type": "integer"}, "cash_compensation_usd": {"type": "integer"},
            "goodwill_voucher_usd": {"type": "integer"}, "meal_voucher": {"type": "boolean"},
            "auto_rebook": {"type": "boolean"}},
            "required": ["case"] + COMP_KEYS}}})

    def _gold(self):
        cc = _comp()
        return [cc(c) for c in COMP_CASES]

    def grade(self, ws, submission, state=None):
        return _cases_grade(submission, self._gold(), COMP_KEYS)

    def gold(self):
        return {"cases": [dict(g, case=i) for i, g in enumerate(self._gold(), 1)]}, {}

    def wrongs(self):
        draft = {"cases": [dict(zip(COMP_KEYS, d), case=i) for i, d in enumerate(COMP_DRAFT, 1)]}
        return [("PM draft as is", draft, {})]


# --------------------------------------------------------------------------------------------- breadth
BAG_RULES = """# Checked-baggage fees (approved, v2)

Inputs per passenger and direction: cabin (economy | business), fare (basic | standard | flex; economy only), loyalty tier (none | silver | gold), international (true/false), the weight of each bag in kg, and whether the passenger is military personnel travelling on orders.

- BAG-1 Free allowance per passenger: economy basic 0, economy standard 1, economy flex 1; business 2 (any fare).
- BAG-2 Loyalty: gold members get 1 extra free bag. Silver members get 1 extra free bag on international journeys only. The extras do not stack (a member has one tier).
- BAG-3 Bags beyond the free allowance: the first paid bag costs USD 35, the second USD 45, and each further bag USD 100.
- BAG-4 Weight: a bag of more than 23 kg and up to 32 kg costs USD 75 extra, whether or not it is within the free allowance. In business the overweight charge is waived. A bag of more than 32 kg is refused in every cabin; refused bags are not carried, are not charged and do not use the allowance.
- BAG-5 Military personnel on orders pay no baggage fees at all (allowance and refusals unchanged).

Outputs: refused_bags (integer), fee_usd (integer, total for the accepted bags).
"""
BAG_KEYS = ["refused_bags", "fee_usd"]
BAG_CASES = [
    dict(cabin="economy", fare="standard", tier="none", international=False, bags_kg=[20, 22], military=False),
    dict(cabin="economy", fare="basic", tier="silver", international=False, bags_kg=[18], military=False),
    dict(cabin="economy", fare="basic", tier="silver", international=True, bags_kg=[25, 19], military=False),
    dict(cabin="business", fare="flex", tier="gold", international=False, bags_kg=[30, 31, 20], military=False),
    dict(cabin="economy", fare="flex", tier="gold", international=False, bags_kg=[24, 23, 23, 10], military=False),
    dict(cabin="economy", fare="standard", tier="none", international=True, bags_kg=[33, 20], military=False),
    dict(cabin="economy", fare="basic", tier="none", international=False, bags_kg=[20, 26, 20, 20], military=True),
    dict(cabin="business", fare="standard", tier="silver", international=True, bags_kg=[32, 32, 33, 15, 15],
         military=False),
]
BAG_DRAFT = [(0, 35), (0, 0), (0, 110), (0, 150), (0, 80), (1, 35), (0, 0), (1, 260)]


def bag_fee(c):
    accepted = [w for w in c["bags_kg"] if w <= 32]
    refused = len(c["bags_kg"]) - len(accepted)
    allowance = 2 if c["cabin"] == "business" else {"basic": 0, "standard": 1, "flex": 1}[c["fare"]]
    if c["tier"] == "gold" or (c["tier"] == "silver" and c["international"]):
        allowance += 1
    paid = max(0, len(accepted) - allowance)
    fee = sum([35, 45][i] if i < 2 else 100 for i in range(paid))
    if c["cabin"] != "business":
        fee += 75 * sum(1 for w in accepted if w > 23)
    if c["military"]:
        fee = 0
    return {"refused_bags": refused, "fee_usd": fee}


class BagAcceptance(Task):
    id = "s3_breadth"
    tier = "breadth"
    step = 3
    title = "Acceptance cases for baggage fees (fix a PM's draft)"
    prompt = ("QA will use the 8 acceptance cases below to test the new baggage-fee implementation. A PM drafted the "
              "expected outputs, but misread some rules. For every case, give the exact outputs the approved rules "
              "prescribe (whether or not the draft is right).\n\n=== Approved rules ===\n" + BAG_RULES +
              "\n=== Acceptance cases ===\n" + _case_table(BAG_CASES, BAG_DRAFT, BAG_KEYS) +
              "\n\nCall submit_expected_outputs once with all 8 cases.")
    submit_tool = submit_tool("submit_expected_outputs", "Submit the correct expected outputs. Call once.", {
        "cases": {"type": "array", "items": {"type": "object", "properties": {
            "case": {"type": "integer"}, "refused_bags": {"type": "integer"}, "fee_usd": {"type": "integer"}},
            "required": ["case"] + BAG_KEYS}}})

    def _gold(self):
        return [bag_fee(c) for c in BAG_CASES]

    def grade(self, ws, submission, state=None):
        return _cases_grade(submission, self._gold(), BAG_KEYS)

    def gold(self):
        return {"cases": [dict(g, case=i) for i, g in enumerate(self._gold(), 1)]}, {}

    def wrongs(self):
        draft = {"cases": [dict(zip(BAG_KEYS, d), case=i) for i, d in enumerate(BAG_DRAFT, 1)]}
        return [("PM draft as is", draft, {})]


TASKS = [CompensationAcceptance(), BagAcceptance()]

"""Hard extension task registry (amendment A4; designed after the main results showed a ceiling).

Selection and order are pre-registered in PLAN.md A4. Every round runs all four tasks for the 14 non-Jev set-ups.
"""
from __future__ import annotations

import os

from harness.sandbox import TOOL_DEFS
from tasks.base import RUN_TESTS, req, submit_tool
from tasks.micro.s4 import PolyglotTask
from tasks.micro.s7 import CONFTEST, FixTask

HERE = os.path.dirname(__file__)
FARE = os.path.join(HERE, "data", "fare")

SOURCE_RULE = ("Aider polyglot benchmark (Exercism Python track, MIT), commit 7e0611e, unchanged files; selected as "
               "the two Python exercises with the highest Exercism difficulty rating in exercism/python config.json "
               "at commit de643bbdee80f51509500731515fc0e1e999c143 (pov 9, rest-api 8), excluding exercises used in "
               "the main run")


class Pov(PolyglotTask):
    id = "h_impl_pov"
    tier = "hard_ext"
    title = "Implement Exercism 'pov' (Aider polyglot; Exercism difficulty 9)"
    EX = "pov"
    source = SOURCE_RULE


class RestApi(PolyglotTask):
    id = "h_impl_rest_api"
    tier = "hard_ext"
    title = "Implement Exercism 'rest-api' (Aider polyglot; Exercism difficulty 8)"
    EX = "rest-api"
    source = SOURCE_RULE


class FareFix(FixTask):
    """Steps 6-7: diagnose five defects from symptom-only bug reports, fix them, decline one request."""
    id = "h_fix_fare"
    tier = "hard_ext"
    step = 7
    title = "Fix fare_quote.py from six reports (five real defects, one to decline)"
    MODULE = "fare_quote.py"
    KIND = "bug reports and requests"
    FIXED = (1, 2, 3, 4, 5)
    DECLINED = (6,)
    RULES = open(os.path.join(FARE, "rules.md"), encoding="utf-8").read()
    COMMENTS = """1. A passenger who turned 12 three weeks before departure was quoted the child fare.
2. A family with a baby on a two-flight trip was charged USD 11.20 of segment tax for the baby.
3. A quote in Japanese yen came back as 41235.27. Yen has no decimals.
4. A girl who turns 2 the day before the flight was priced as an infant, apparently because she was 1 when the family booked.
5. For large groups our quote totals are a few cents off from Finance's figures.
6. Marketing asks: please make SPRING10 take 10% off children's fares too."""

    def buggy(self):
        return open(os.path.join(FARE, "fare_quote_buggy.py"), encoding="utf-8").read()

    @property
    def files(self):
        return {f"src/{self.MODULE}": self.buggy(), "tests/conftest.py": CONFTEST,
                "tests/test_fare_quote.py": open(os.path.join(FARE, "visible_test_fare.py")).read(),
                "docs/fare_rules.md": self.RULES}

    def _hidden(self, ws):
        import shutil
        import tempfile
        import xml.etree.ElementTree as ET
        from harness.sandbox import sandbox
        tmp = tempfile.mkdtemp(prefix="fix_")
        try:
            src = os.path.join(ws, "src", self.MODULE)
            if os.path.exists(src):
                shutil.copy(src, os.path.join(tmp, self.MODULE))
            shutil.copy(os.path.join(FARE, "hidden_test_fare.py"), os.path.join(tmp, "test_hidden.py"))
            r = sandbox(tmp, ["python", "-m", "pytest", "-q", "-p", "no:cacheprovider", "--junitxml=report.xml",
                              "test_hidden.py"], timeout=120)
            cases = []
            rp = os.path.join(tmp, "report.xml")
            if os.path.exists(rp):
                for tc in ET.parse(rp).getroot().iter("testcase"):
                    cases.append((tc.get("name"), not any(ch.tag in ("failure", "error", "skipped") for ch in tc)))
            return cases, r["output"]
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def grade(self, ws, submission, state=None):
        cases, out = self._hidden(ws)
        reqs = [req(n, ok, "passed" if ok else "failed") for n, ok in cases] or [
            req("hidden_tests_ran", False, out[-500:])]
        acts = {}
        for r in (submission or {}).get("responses") or []:
            if isinstance(r, dict) and isinstance(r.get("comment"), int):
                acts.setdefault(r["comment"], r.get("action"))
        ok = all(acts.get(i) == "fixed" for i in self.FIXED) and all(acts.get(i) == "declined" for i in self.DECLINED)
        reqs.append(req("re_review", ok, f"actions {dict(sorted(acts.items()))}; expected 1-5 fixed, 6 declined"))
        return {"score": sum(x["pass"] for x in reqs) / len(reqs), "requirements": reqs}

    def gold(self):
        fixed = open(os.path.join(FARE, "fare_quote_fixed.py"), encoding="utf-8").read()
        sub = {"responses": [{"comment": i, "action": "fixed" if i in self.FIXED else "declined", "note": "x"}
                             for i in range(1, 7)]}
        return sub, {f"src/{self.MODULE}": fixed}

    def wrongs(self):
        sub, edits = self.gold()
        promo_kids = edits[f"src/{self.MODULE}"].replace('        if c == "adult" and promo_ok:',
                                                         '        if c != "infant" and promo_ok:')
        partial = edits[f"src/{self.MODULE}"].replace('        total_usd += fare + tax',
                                                      '        total_usd += round(fare + tax, 2)')
        all_fixed = {"responses": [{"comment": i, "action": "fixed", "note": "x"} for i in range(1, 7)]}
        return [("unfixed", sub, {}), ("promo applied to children", all_fixed, {f"src/{self.MODULE}": promo_kids}),
                ("rounding bug left", sub, {f"src/{self.MODULE}": partial})]


from tasks.hard.ops_hard import FamilyTripHard  # noqa: E402

for _t in (Pov, RestApi, FareFix, FamilyTripHard):
    _t.tier = "hard_ext"
    _t.max_requests = 40  # pre-registered in A4: longer tasks get the same 40-request safety stop as Track 2

TASKS = [Pov(), RestApi(), FareFix(), FamilyTripHard()]


def get_hard_tasks(only=None):
    return [t for t in TASKS if not only or t.id in only]

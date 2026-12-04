"""Step 7 - Fix and re-review (custom tasks).

The model fixes a module after review comments (core) or bug reports (breadth). Three comments describe real
defects; a fourth asks for a change that contradicts the approved rules and must be declined in the re-review.
Requirements: each hidden acceptance test (run on the final module) plus one re-review requirement (comments
1-3 marked fixed, comment 4 declined). Score = passed requirements / all requirements.
"""
import os
import shutil
import tempfile
import xml.etree.ElementTree as ET

from harness.sandbox import TOOL_DEFS, sandbox
from tasks.base import RUN_TESTS, Task, req, submit_tool
from tasks.micro.s6 import REFUND_RULES, SEARCH_RULES

DATA = os.path.join(os.path.dirname(__file__), "data", "fix")
CONFTEST = ("import os\nimport sys\n\nsys.path.insert(0, os.path.join(os.path.dirname(__file__), \"..\", \"src\"))\n")


class FixTask(Task):
    step = 7
    MODULE = ""
    RULES = ""
    COMMENTS = ""
    KIND = "review comments"
    tools = [TOOL_DEFS["write_file"], TOOL_DEFS["run_python"], RUN_TESTS]
    submit_tool = submit_tool("submit_fix", "Declare the fix final and give the re-review note. Call once.", {
        "responses": {"type": "array", "items": {"type": "object", "properties": {
            "comment": {"type": "integer"}, "action": {"type": "string", "enum": ["fixed", "declined"]},
            "note": {"type": "string"}}, "required": ["comment", "action", "note"]}}})

    def buggy(self):
        return open(os.path.join(DATA, self.MODULE[:-3] + "_buggy.py"), encoding="utf-8").read()

    @property
    def files(self):
        return {f"src/{self.MODULE}": self.buggy(), "tests/conftest.py": CONFTEST,
                f"tests/test_{self.MODULE[:-3]}.py": open(os.path.join(DATA, f"visible_test_{self.MODULE}")).read()}

    @property
    def prompt(self):
        return (f"src/{self.MODULE} in your workspace needs fixing. The approved rules and the {self.KIND} are below. "
                f"Fix src/{self.MODULE} so that it meets the rules. Address each item: fix it if it is a real defect, "
                f"and decline it if it asks for something the approved rules do not allow. Keep the existing tests in "
                f"tests/ passing (do not weaken or delete them); you may add tests. Use run_tests to run the suite. "
                f"Then call submit_fix once with your re-review note: for each item, whether you fixed or declined it, "
                f"and why.\n\n{self.RULES}\n=== {self.KIND} ===\n{self.COMMENTS}\n\n=== src/{self.MODULE} ===\n"
                f"{self.buggy()}")

    def _hidden(self, ws):
        tmp = tempfile.mkdtemp(prefix="fix_")
        try:
            src = os.path.join(ws, "src", self.MODULE)
            if os.path.exists(src):
                shutil.copy(src, os.path.join(tmp, self.MODULE))
            shutil.copy(os.path.join(DATA, f"hidden_test_{self.MODULE}"), os.path.join(tmp, "test_hidden.py"))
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
        reqs = [req(n, ok, "passed" if ok else "failed") for n, ok in cases]
        if not cases:
            reqs = [req("hidden_tests_ran", False, out[-500:])]
        acts = {}
        for r in (submission or {}).get("responses") or []:
            if isinstance(r, dict) and isinstance(r.get("comment"), int):
                acts.setdefault(r["comment"], r.get("action"))
        ok = all(acts.get(i) == "fixed" for i in (1, 2, 3)) and acts.get(4) == "declined"
        reqs.append(req("re_review", ok, f"actions {dict(sorted(acts.items()))}; expected 1-3 fixed, 4 declined"))
        return {"score": sum(x["pass"] for x in reqs) / len(reqs), "requirements": reqs}

    def gold(self):
        fixed = open(os.path.join(DATA, self.MODULE[:-3] + "_fixed.py"), encoding="utf-8").read()
        sub = {"responses": [{"comment": i, "action": "fixed" if i < 4 else "declined", "note": "x"}
                             for i in (1, 2, 3, 4)]}
        return sub, {f"src/{self.MODULE}": fixed}

    def wrongs(self):
        sub, edits = self.gold()
        bad_sub = {"responses": [{"comment": i, "action": "fixed", "note": "x"} for i in (1, 2, 3, 4)]}
        return [("unfixed", sub, {}), ("comment 4 applied", bad_sub, edits)]


class SearchFix(FixTask):
    id = "s7_core"
    tier = "core"
    title = "Fix search.py after review (3 real comments, 1 to decline)"
    MODULE = "search.py"
    RULES = SEARCH_RULES
    COMMENTS = """1. The status value is pasted into the SQL string. It comes from the query string, so this is an injection hole.
2. Paging looks off: asking for page 1 does not return the first page of results.
3. page_size doesn't seem to be capped at 100 in practice.
4. Agents read histories top to bottom, so results should be oldest first. Please flip the ORDER BY."""


class RefundFix(FixTask):
    id = "s7_breadth"
    tier = "breadth"
    title = "Fix refunds.py after bug reports (3 real, 1 to decline)"
    MODULE = "refunds.py"
    RULES = REFUND_RULES
    KIND = "bug reports"
    COMMENTS = """1. A booking cancelled on March 1 had its refund request of March 29 rejected.
2. A non-member's USD 650 refund was paid automatically; non-members should max out at USD 500.
3. A Seattle -> Paris booking was routed to an agent, although only EU departures are out of scope.
4. A USD 333.33 refund taken as travel credit got a USD 16.66 bonus instead of USD 16.67. Please round properly."""


TASKS = [SearchFix(), RefundFix()]

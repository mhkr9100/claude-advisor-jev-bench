"""Step 4 - Implementation (public task set).

Source: Aider polyglot benchmark, Python track (https://github.com/Aider-AI/polyglot-benchmark, commit
7e0611e77b54e2dea774cdc0aa00cf9f7ed6144f), exercises from Exercism's Python track (MIT licence; see
data/polyglot/NOTICE.md). Exercises: the first two of random.Random(20261204).sample(sorted(all 34 Python
exercises), 6) = wordy (core), affine-cipher (breadth). Reproduce with
random.Random(20261204).sample(sorted(os.listdir("python/exercises/practice")), 6) in that repository.
Protocol mirrors Aider's: the official tests are hidden; the model may run them at most twice (run_tests shows
the pytest output). Score = fraction of the official tests that pass on the final file; correct = all pass.
"""
import os
import re
import shutil
import tempfile
import xml.etree.ElementTree as ET

from harness.sandbox import TOOL_DEFS, sandbox
from tasks.base import Task, req, submit_tool

HERE = os.path.join(os.path.dirname(__file__), "data", "polyglot")
MAX_TEST_RUNS = 2


def run_hidden(ws: str, ex: str) -> dict:
    mod = ex.replace("-", "_")
    tmp = tempfile.mkdtemp(prefix="poly_")
    try:
        src = os.path.join(ws, mod + ".py")
        if os.path.exists(src):
            shutil.copy(src, os.path.join(tmp, mod + ".py"))
        shutil.copy(os.path.join(HERE, ex, mod + "_test.py"), tmp)
        r = sandbox(tmp, ["python", "-m", "pytest", "-q", "-p", "no:cacheprovider", "--junitxml=report.xml",
                          mod + "_test.py"], timeout=120)
        cases = []
        rp = os.path.join(tmp, "report.xml")
        if os.path.exists(rp):
            for tc in ET.parse(rp).getroot().iter("testcase"):
                failed = any(ch.tag in ("failure", "error", "skipped") for ch in tc)
                cases.append((tc.get("name"), not failed))
        r["cases"] = cases
        return r
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


class PolyglotTask(Task):
    step = 4
    source = ("Aider polyglot benchmark (Exercism Python track, MIT), commit 7e0611e, unchanged files; "
              "prompt wording written for this benchmark")
    EX = ""
    N_TESTS = 0

    @property
    def mod(self):
        return self.EX.replace("-", "_")

    @property
    def files(self):
        return {self.mod + ".py": open(os.path.join(HERE, self.EX, self.mod + ".py")).read()}

    @property
    def prompt(self):
        instr = open(os.path.join(HERE, self.EX, "instructions.md")).read()
        stub = open(os.path.join(HERE, self.EX, self.mod + ".py")).read()
        return (f"Implement the exercise below in {self.mod}.py in your workspace (use write_file to write the whole "
                f"file). Don't change the names of existing functions or classes, as they may be referenced from other "
                f"code like unit tests. Only use standard Python libraries.\n\nThe exercise has a hidden official test "
                f"suite. You may run it with run_tests at most {MAX_TEST_RUNS} times; it shows the pytest output. Your "
                f"solution is graded by those tests on the file in your workspace when you call submit_solution.\n\n"
                f"=== instructions.md ===\n{instr}\n=== {self.mod}.py (current stub) ===\n{stub}")

    tools = [TOOL_DEFS["write_file"],
             {"name": "run_tests", "description": f"Run the hidden official tests against your current file (at most "
                                                  f"{MAX_TEST_RUNS} runs).",
              "input_schema": {"type": "object", "properties": {}, "additionalProperties": False}}]
    submit_tool = submit_tool("submit_solution", "Declare the solution final. Call once.",
                              {"notes": {"type": "string"}}, required=[])

    def run_tool(self, name, inp, ws, state):
        if name == "write_file":
            if inp.get("path") != self.mod + ".py":
                return f"Only {self.mod}.py can be written in this task."
            return super().run_tool(name, inp, ws, state)
        if name == "run_tests":
            used = state.get("test_runs", 0)
            if used >= MAX_TEST_RUNS:
                return f"No test runs left ({MAX_TEST_RUNS} used)."
            state["test_runs"] = used + 1
            r = run_hidden(ws, self.EX)
            out = re.sub(r"\n?-+ generated xml file.*", "", r["output"])
            return f"Test run {used + 1} of {MAX_TEST_RUNS}: exit code {r['exit_code']}\n{out}"
        return super().run_tool(name, inp, ws, state)

    def grade(self, ws, submission, state=None):
        r = run_hidden(ws, self.EX)
        cases = r["cases"]
        if not cases:
            return {"score": 0.0, "requirements": [req("tests_ran", False, r["output"][-500:])]}
        reqs = [req(n, ok, "passed" if ok else "failed") for n, ok in cases]
        return {"score": sum(x["pass"] for x in reqs) / len(reqs), "requirements": reqs,
                "details": {"exit_code": r["exit_code"]}}

    def gold(self):
        return {"notes": ""}, {self.mod + ".py": open(os.path.join(HERE, self.EX, "reference_example.py")).read()}

    def wrongs(self):
        return [("stub", {"notes": ""}, {})]


class Wordy(PolyglotTask):
    id = "s4_core"
    tier = "core"
    title = "Implement Exercism 'wordy' (Aider polyglot)"
    EX = "wordy"


class AffineCipher(PolyglotTask):
    id = "s4_breadth"
    tier = "breadth"
    title = "Implement Exercism 'affine-cipher' (Aider polyglot)"
    EX = "affine-cipher"


TASKS = [Wordy(), AffineCipher()]

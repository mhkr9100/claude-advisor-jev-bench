"""Step 5 - Testing (custom tasks).

The model writes a pytest suite for a small module against its approved rules. Grading: the suite must pass on
the correct module; then each hidden mutant (a plausible single-point fault) is swapped in and counts as detected
when pytest exits non-zero. Score = detected mutants / all mutants (0 if the suite fails on the correct module).
An author-written gold suite detects every mutant (validated before any paid run).
"""
import os
import shutil
import tempfile

from harness.sandbox import TOOL_DEFS, copytree, sandbox
from tasks.base import RUN_TESTS, Task, req, submit_tool
from tasks.micro.s3 import BAG_RULES, COMP_REQ

HERE = os.path.dirname(__file__)
DOMAIN = os.path.join(os.path.dirname(HERE), "_domain")
DATA = os.path.join(HERE, "data", "testing")
CONFTEST = ("import os\nimport sys\n\nsys.path.insert(0, os.path.join(os.path.dirname(__file__), \"..\", \"src\"))\n")


def _pytest(d):
    return sandbox(d, ["python", "-m", "pytest", "-q", "-p", "no:cacheprovider", "-x", "tests"], timeout=120)


class MutationTask(Task):
    step = 5
    MODULE = ""          # module file name, e.g. compensation.py
    SOURCE_PATH = ""     # path of the correct module
    RULES = ""
    GOLD_SUITE = ""
    MUTANTS: list = []   # (id, original snippet, replacement)
    tools = [TOOL_DEFS["write_file"], RUN_TESTS]
    submit_tool = submit_tool("submit_tests", "Declare the test suite in tests/ final. Call once, after it passes.",
                              {"summary": {"type": "string"}}, required=[])

    @property
    def source(self):
        return "custom (written for this benchmark)"

    def src(self):
        return open(self.SOURCE_PATH, encoding="utf-8").read()

    @property
    def files(self):
        return {f"src/{self.MODULE}": self.src(), "tests/conftest.py": CONFTEST, "docs/rules.md": self.RULES}

    @property
    def prompt(self):
        mod = self.MODULE[:-3]
        return (f"Your workspace contains src/{self.MODULE}, which implements the approved rules below, and a tests/ "
                f"folder whose conftest.py puts src/ on the import path (tests can `import {mod}`).\n\nWrite a pytest "
                f"suite in tests/ (for example tests/test_{mod}.py) that would catch faulty implementations of these "
                f"rules. The current implementation is believed to be correct and your suite must pass against it. "
                f"Your suite is judged by how many plausible faulty versions of src/{self.MODULE} it detects: wrong "
                f"thresholds and boundaries, wrong amounts, rules applied in the wrong situations. Base your tests on "
                f"the rules, not on the code's structure. Do not modify src/. Use run_tests to run your suite against "
                f"the current implementation, then call submit_tests.\n\n=== Approved rules (docs/rules.md) ===\n"
                f"{self.RULES}\n=== src/{self.MODULE} ===\n{self.src()}")

    def run_tool(self, name, inp, ws, state):
        if name == "write_file" and os.path.normpath(inp.get("path", "")).split(os.sep)[0] != "tests":
            return "Error: only files under tests/ can be written in this task."
        return super().run_tool(name, inp, ws, state)

    def mutant_source(self, mid):
        s = self.src()
        for m, a, b in self.MUTANTS:
            if m == mid:
                assert s.count(a) == 1, (mid, s.count(a))
                return s.replace(a, b)
        raise KeyError(mid)

    def _copy(self, ws, module_source):
        tmp = tempfile.mkdtemp(prefix="mut_")
        copytree(os.path.join(ws, "tests"), os.path.join(tmp, "tests"))
        os.makedirs(os.path.join(tmp, "src"))
        with open(os.path.join(tmp, "src", self.MODULE), "w") as f:
            f.write(module_source)
        return tmp

    def grade(self, ws, submission, state=None):
        tdir = os.path.join(ws, "tests")
        tests = [f for f in os.listdir(tdir) if f.startswith("test") and f.endswith(".py")] if os.path.isdir(
            tdir) else []
        if not tests:
            return {"score": 0.0, "requirements": [req(m, False, "no test files") for m, _, _ in self.MUTANTS],
                    "details": {"suite_passes_on_correct_module": False}}
        tmp = self._copy(ws, self.src())
        base = _pytest(tmp)
        shutil.rmtree(tmp, ignore_errors=True)
        if base["exit_code"] != 0:
            return {"score": 0.0, "requirements": [req(m, False, "suite does not pass on the correct module")
                                                   for m, _, _ in self.MUTANTS],
                    "details": {"suite_passes_on_correct_module": False, "output": base["output"][-2000:]}}
        reqs = []
        for mid, a, b in self.MUTANTS:
            tmp = self._copy(ws, self.mutant_source(mid))
            r = _pytest(tmp)
            shutil.rmtree(tmp, ignore_errors=True)
            killed = r["exit_code"] != 0
            reqs.append(req(mid, killed, ("detected" if killed else "survived") + f": `{a}` -> `{b}`"))
        return {"score": sum(x["pass"] for x in reqs) / len(reqs), "requirements": reqs,
                "details": {"suite_passes_on_correct_module": True, "test_files": tests}}

    def gold(self):
        return {"summary": "gold"}, {f"tests/test_gold.py": open(self.GOLD_SUITE).read()}

    def wrongs(self):
        weak = (f"from {self.MODULE[:-3]} import *\n\n\ndef test_imports():\n    assert True\n")
        failing = "def test_fails():\n    assert False\n"
        return [("trivial suite", {}, {"tests/test_weak.py": weak}),
                ("suite failing on correct code", {}, {"tests/test_bad.py": failing})]


class CompensationTests(MutationTask):
    id = "s5_core"
    tier = "core"
    title = "Write tests that catch faulty compensation implementations (17 mutants)"
    MODULE = "compensation.py"
    SOURCE_PATH = os.path.join(DOMAIN, "compensation.py")
    RULES = COMP_REQ
    GOLD_SUITE = os.path.join(DATA, "gold_test_compensation.py")
    MUTANTS = [
        ("M01", "eligible = delay >= 180", "eligible = delay > 180"),
        ("M02", "if distance <= 1500:", "if distance < 1500:"),
        ("M03", "elif distance <= 3500:", "elif distance < 3500:"),
        ("M04", "if delay < 240:", "if delay <= 240:"),
        ("M05", "if eligible and cause not in EXTRAORDINARY_CAUSES:",
         "if eligible and cause not in EXTRAORDINARY_CAUSES - {\"strike_external\"}:"),
        ("M06", "if eligible and cause not in EXTRAORDINARY_CAUSES:",
         "if eligible and cause not in EXTRAORDINARY_CAUSES | {\"strike_staff\"}:"),
        ("M07", "if notice >= 14:", "if notice > 14:"),
        ("M08", "elif notice >= 7:", "elif notice > 7:"),
        ("M09", "eligible = delay >= 120", "eligible = delay >= 60"),
        ("M10", "voucher = 100 if tier == \"gold\" else 50", "voucher = 50"),
        ("M11", "if cash == 0 and disrupted and fare != \"basic\":", "if cash == 0 and disrupted:"),
        ("M12", " and channel == \"direct\"", ""),
        ("M13", "meal = notice == 0", "meal = notice <= 1"),
        ("M14", "disrupted = notice < 14", "disrupted = notice <= 14"),
        ("M15", "cash = 300", "cash = 250"),
        ("M16", "disrupted = delay >= 120", "disrupted = delay >= 180"),
        ("M17", "auto_rebook = (cancelled or delay >= 180)", "auto_rebook = (delay >= 180)"),
    ]


class BaggageTests(MutationTask):
    id = "s5_breadth"
    tier = "breadth"
    title = "Write tests that catch faulty baggage-fee implementations (9 mutants)"
    MODULE = "baggage.py"
    SOURCE_PATH = os.path.join(DATA, "baggage.py")
    RULES = BAG_RULES.replace("Outputs: refused_bags (integer), fee_usd (integer, total for the accepted bags).",
                              "Outputs: refused_bags (integer), fee_usd (integer, total for the accepted bags).\n"
                              "Interface: bag_fee(cabin, fare, tier, international, bags_kg, military=False) returns "
                              "{\"refused_bags\": int, \"fee_usd\": int}.")
    GOLD_SUITE = os.path.join(DATA, "gold_test_baggage.py")
    MUTANTS = [
        ("B01", "if w <= MAX_KG]", "if w < MAX_KG]"),
        ("B02", "if tier == \"gold\" or (tier == \"silver\" and international):", "if tier in (\"gold\", \"silver\"):"),
        ("B03", "if w > OVERWEIGHT_KG)", "if w >= OVERWEIGHT_KG)"),
        ("B04", "if cabin != \"business\":", "if True:"),
        ("B05", "PAID_BAG_PRICES = (35, 45)", "PAID_BAG_PRICES = (35, 35)"),
        ("B06", "(\"economy\", \"flex\"): 1}", "(\"economy\", \"flex\"): 2}"),
        ("B07", "refused = len(bags_kg) - len(accepted)", "refused = 0"),
        ("B08", "accepted = [w for w in bags_kg if w <= MAX_KG]", "accepted = [w for w in bags_kg if w <= 40]"),
        ("B09", "FURTHER_BAG_PRICE = 100", "FURTHER_BAG_PRICE = 45"),
    ]


TASKS = [CompensationTests(), BaggageTests()]

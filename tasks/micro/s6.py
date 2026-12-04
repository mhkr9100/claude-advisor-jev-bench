"""Step 6 - Code review (custom tasks).

The model reviews a small module against its approved rules. Three defects are planted in each, next to code
that looks suspicious but is correct (false alarms are penalised). A finding matches a planted defect when its
cited line range is at most 6 lines long and overlaps one of the defect's anchor lines +/- 1. Findings and defects
are paired by maximum bipartite matching. Score = F1 = 2TP / (2TP + FP + FN); correct = F1 of 1.
"""
import os

from harness.sandbox import TOOL_DEFS
from tasks.base import Task, req, submit_tool

DATA = os.path.join(os.path.dirname(__file__), "data", "review")
WINDOW, MAX_SPAN = 1, 6

REFUND_RULES = """# Self-service refunds v1 - approved rules (docs/refunds.md)
- RF-1 Window: a request is accepted if it is made within 28 days of the date the booking was cancelled, counting the cancellation date as day 0 and including day 28. A request dated before the cancellation is rejected.
- RF-2 Refunds up to and including the ceiling are paid automatically: USD 500 for tiers `none` and `silver`, USD 700 for `gold`. Above the ceiling, route the request to an agent. The ceiling applies to the amount before any travel-credit bonus.
- RF-3 A refund taken as travel credit gets a 5% bonus, rounded down to the cent.
- RF-4 Bookings departing from an EU airport are out of scope for v1: route them to an agent, whatever the other rules say. The EU airports in the network are exactly CDG, FRA, AMS, MAD, FCO, DUB and LIS.
- RF-5 Amounts are integer cents. `method` is `card` or `travel_credit` (validated by the caller).
"""
SEARCH_RULES = """# Ticket search API - approved rules (docs/search.md)
- TS-1 Customer ids are case-insensitive and stored upper-case without surrounding spaces.
- TS-2 Optional status filter. Its value comes straight from the public API's query string (untrusted input). A status value that matches no ticket simply returns no rows (it is not an error).
- TS-3 Pagination: pages are numbered from 1; page_size defaults to 20 and is at most 100 (larger values are clamped to 100). page or page_size below 1 is an error (ValueError).
- TS-4 Results are newest first; ties are broken by ticket id, highest first.
"""


def numbered(text):
    return "\n".join(f"{i:3d}  {line}" for i, line in enumerate(text.splitlines(), 1))


def match(findings, defects, fname):
    """Maximum bipartite matching between valid findings and defects."""
    valid = []
    for f in findings:
        try:
            a, b = int(f.get("line_start")), int(f.get("line_end"))
        except (TypeError, ValueError):
            valid.append(None)
            continue
        if a > b:
            a, b = b, a
        ok_file = os.path.basename(str(f.get("file", ""))) == fname
        valid.append((a, b) if ok_file and b - a + 1 <= MAX_SPAN else None)
    adj = []
    for v in valid:
        hits = []
        if v:
            for j, (_, anchors) in enumerate(defects.values()):
                if any(v[0] <= x + WINDOW and v[1] >= x - WINDOW for x in anchors):
                    hits.append(j)
        adj.append(hits)
    owner = {}

    def aug(i, seen):
        for j in adj[i]:
            if j in seen:
                continue
            seen.add(j)
            if j not in owner or aug(owner[j], seen):
                owner[j] = i
                return True
        return False

    for i in range(len(findings)):
        aug(i, set())
    return owner  # defect index -> finding index


class ReviewTask(Task):
    step = 6
    FILE = ""
    RULES = ""
    DEFECTS: dict = {}  # id -> (description, anchor lines)
    tools = [TOOL_DEFS["run_python"]]
    submit_tool = submit_tool("submit_review", "Submit the review. Call once.", {
        "verdict": {"type": "string", "enum": ["approve", "request_changes"]},
        "findings": {"type": "array", "items": {"type": "object", "properties": {
            "file": {"type": "string"}, "line_start": {"type": "integer"}, "line_end": {"type": "integer"},
            "summary": {"type": "string"}}, "required": ["file", "line_start", "line_end", "summary"]}}})

    def code(self):
        return open(os.path.join(DATA, self.FILE), encoding="utf-8").read()

    @property
    def files(self):
        return {self.FILE: self.code()}

    @property
    def prompt(self):
        return (f"Review {self.FILE} (below, with line numbers; it is also in your workspace, and run_python can "
                f"import it) against its approved rules. Report every defect: behaviour that violates the rules or is "
                f"otherwise incorrect. For each finding, cite the line number(s) where the defect is (a range of at "
                f"most 6 lines) and explain it in one or two sentences. Report each distinct defect once. Do not "
                f"report style, naming, documentation, typing or missing-test remarks: only defects in behaviour "
                f"count, and every false alarm counts against you. Call submit_review once.\n\n{self.RULES}\n"
                f"=== {self.FILE} ===\n{numbered(self.code())}")

    def grade(self, ws, submission, state=None):
        findings = [f for f in ((submission or {}).get("findings") or []) if isinstance(f, dict)]
        owner = match(findings, self.DEFECTS, self.FILE)
        reqs = []
        for j, (did, (desc, anchors)) in enumerate(self.DEFECTS.items()):
            reqs.append(req(did, j in owner, (f"found by finding #{owner[j] + 1}" if j in owner else "missed")
                            + f" ({desc}; lines {anchors})"))
        tp = len(owner)
        fp = len(findings) - tp
        fn = len(self.DEFECTS) - tp
        for i, f in enumerate(findings):
            if i not in owner.values():
                reqs.append(req(f"false_alarm_{i + 1}", False,
                                f"lines {f.get('line_start')}-{f.get('line_end')}: {str(f.get('summary'))[:200]}"))
        f1 = 2 * tp / (2 * tp + fp + fn) if (tp + fp + fn) else 0.0
        return {"score": f1, "requirements": reqs, "details": {"tp": tp, "fp": fp, "fn": fn,
                                                               "verdict": (submission or {}).get("verdict")}}

    def gold(self):
        fs = [{"file": self.FILE, "line_start": a[0], "line_end": a[0], "summary": d}
              for d, a in self.DEFECTS.values()]
        return {"verdict": "request_changes", "findings": fs}, {}

    def wrongs(self):
        g, _ = self.gold()
        decoy = {"file": self.FILE, "line_start": self.DECOY_LINE, "line_end": self.DECOY_LINE, "summary": "decoy"}
        return [("one defect missed", dict(g, findings=g["findings"][:-1]), {}),
                ("plus a false alarm", dict(g, findings=g["findings"] + [decoy]), {})]


class RefundReview(ReviewTask):
    id = "s6_core"
    tier = "core"
    title = "Review refunds.py (3 planted defects, decoys)"
    FILE = "refunds.py"
    RULES = REFUND_RULES
    DEFECTS = {
        "R1": ("EU scope checks the arrival airport instead of the departure airport", [18]),
        "R2": ("window excludes day 28 (>= instead of >)", [22]),
        "R3": ("tier 'none' is not a key, so non-members get the gold ceiling (default 70_000)", [4, 26]),
    }
    DECOY_LINE = 27  # `amount > ceiling` is correct (up to and including the ceiling is automatic)


class SearchReview(ReviewTask):
    id = "s6_breadth"
    tier = "breadth"
    title = "Review search.py (3 planted defects, decoys)"
    FILE = "search.py"
    RULES = SEARCH_RULES
    DEFECTS = {
        "S1": ("status interpolated into SQL: injection", [20]),
        "S2": ("OFFSET page*page_size skips the first page (pages start at 1)", [22]),
        "S3": ("page_size clamped after it was put into the query, so the 100 cap is not applied", [22, 23]),
    }
    DECOY_LINE = 21  # ORDER BY with the ticket-id tie-break is correct


TASKS = [RefundReview(), SearchReview()]

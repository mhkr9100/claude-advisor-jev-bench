"""Task interface shared by every micro-task (Track 1) and depth task (Track 2).

A task supplies: its prompt and optional extra system text, its client tools, one submit tool, the initial
workspace files, a tool executor and an exact automatic grader. Every task also supplies a gold solution and at
least one plausible wrong solution, used only by scripts/validate_checks.py before any paid run.
"""
from __future__ import annotations

import os

from harness import sandbox as S

STEP_NAMES = {1: "requirements intake", 2: "data analysis", 3: "spec and acceptance criteria", 4: "implementation",
              5: "testing", 6: "code review", 7: "fix and re-review", 8: "docs and release", 9: "operations"}


def submit_tool(name: str, description: str, properties: dict, required: list[str] | None = None) -> dict:
    return {"name": name, "description": description,
            "input_schema": {"type": "object", "properties": properties,
                             "required": list(properties) if required is None else required}}


RUN_TESTS = {
    "name": "run_tests",
    "description": "Run `pytest -q tests` in your workspace (no network) and return the output.",
    "input_schema": {"type": "object", "properties": {}, "additionalProperties": False},
}


class Task:
    id: str = ""
    track: int = 1
    tier: str = "core"
    step: int = 0
    title: str = ""
    source: str = "custom (written for this benchmark)"
    system: str = ""
    prompt: str = ""
    tools: list = []
    submit_tool: dict = {}
    files: dict = {}  # relative path -> text content of the initial workspace

    @property
    def step_name(self) -> str:
        return STEP_NAMES.get(self.step, "depth")

    def prepare_workspace(self, ws: str) -> None:
        for rel, text in self.files.items():
            p = os.path.join(ws, rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as f:
                f.write(text)

    def run_tool(self, name: str, inp: dict, ws: str, state: dict) -> str:
        if name == "list_files":
            return S.list_files(ws)
        if name == "read_file":
            return S.read_file(ws, inp["path"])
        if name == "write_file":
            return S.write_file(ws, inp["path"], inp["content"])
        if name == "run_python":
            return S.run_python(ws, inp["code"])
        if name == "run_tests":
            r = S.run_pytest(ws)
            return f"exit code {r['exit_code']}\n{r['output']}"
        raise ValueError(f"unknown tool {name}")

    def grade(self, ws: str, submission: dict | None, state: dict | None = None) -> dict:
        raise NotImplementedError

    def workspace_changes(self, ws: str) -> dict:
        out = {}
        for root, dirs, files in os.walk(ws):
            dirs[:] = [d for d in dirs if d not in ("__pycache__", ".pytest_cache")]
            for fn in files:
                p = os.path.join(root, fn)
                rel = os.path.relpath(p, ws)
                try:
                    text = open(p, encoding="utf-8").read()
                except (UnicodeDecodeError, OSError):
                    text = "<binary>"
                if self.files.get(rel) != text:
                    out[rel] = S.redact(text[:100000])
        for rel in self.files:
            if not os.path.exists(os.path.join(ws, rel)):
                out[rel] = "<deleted>"
        return out

    # validation hooks (never shown to models)
    def gold(self) -> tuple[dict, dict]:
        """(submission, {path: content} workspace edits) that must score 1.0."""
        raise NotImplementedError

    def wrongs(self) -> list[tuple[str, dict, dict]]:
        """[(label, submission, workspace edits)] that must score below 1.0."""
        return []


def req(rid: str, ok: bool, reason: str) -> dict:
    return {"id": rid, "pass": bool(ok), "reason": reason}


def field_grade(sub: dict | None, gold: dict, how: dict | None = None) -> dict:
    """Exact field comparison. how[field]: 'eq' (default, type-strict except int/float), 'set' (order-insensitive,
    case-folded strings), 'list' (exact order), ('num', tol) (absolute tolerance), 'str' (trimmed, case-insensitive)."""
    sub = sub or {}
    how = how or {}
    reqs = []
    for k, g in gold.items():
        v = sub.get(k)
        h = how.get(k, "eq")
        if h == "set":
            ok = isinstance(v, list) and sorted(str(x).strip().casefold() for x in v) == sorted(
                str(x).strip().casefold() for x in g)
        elif h == "list":
            ok = isinstance(v, list) and [str(x).strip() for x in v] == [str(x).strip() for x in g]
        elif isinstance(h, tuple) and h[0] == "num":
            ok = isinstance(v, (int, float)) and not isinstance(v, bool) and abs(v - g) <= h[1] + 1e-12
        elif h == "str":
            ok = isinstance(v, str) and v.strip().casefold() == str(g).strip().casefold()
        else:
            if isinstance(g, bool) or isinstance(v, bool):
                ok = v is g
            elif isinstance(g, (int, float)) and isinstance(v, (int, float)):
                ok = v == g
            else:
                ok = v == g
        reqs.append(req(k, ok, f"got {v!r}; expected {g!r}"))
    return {"score": sum(r["pass"] for r in reqs) / len(reqs), "requirements": reqs}

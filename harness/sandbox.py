"""Secret redaction, the network-less docker sandbox, and workspace file helpers."""
from __future__ import annotations

import os
import shutil
import subprocess
import time

from . import config as C

KEY_ENV_NAMES = ["ANTHROPIC_llm_ADVISOR_JEV_TESTING", "TYPESAFE_API_KEY"]
SANDBOX_IMAGE = "bench-sandbox:1"
MAX_TOOL_OUTPUT = 20000


def redact(text):
    """Replace any key value that appears in text (applied to every tool output and transcript)."""
    if not isinstance(text, str):
        return text
    for name in KEY_ENV_NAMES:
        v = os.environ.get(name)
        if v and len(v) >= 8 and v in text:
            text = text.replace(v, f"[REDACTED:{name}]")
    return text


def clip(text: str, n: int = MAX_TOOL_OUTPUT) -> str:
    if len(text) <= n:
        return text
    return text[: n // 2] + f"\n...[{len(text) - n} characters omitted]...\n" + text[-n // 2:]


def ensure_docker() -> None:
    if subprocess.run(["docker", "info"], capture_output=True).returncode == 0:
        return
    subprocess.Popen(["dockerd"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    for _ in range(60):
        if subprocess.run(["docker", "info"], capture_output=True).returncode == 0:
            return
        time.sleep(1)
    raise RuntimeError("docker daemon did not start")


def sandbox(workspace: str, argv: list[str], stdin: str | None = None, readonly: bool = False,
            timeout: int = C.TOOL_TIMEOUT_S, extra_mounts: list[tuple[str, str]] | None = None) -> dict:
    """Run argv in the network-less sandbox container with `workspace` mounted at /work.
    No host environment variables are passed in."""
    for root, dirs, files in os.walk(workspace):
        os.chmod(root, 0o777)
        for f in files:
            os.chmod(os.path.join(root, f), 0o666)
    mode = "ro" if readonly else "rw"
    cmd = ["docker", "run", "--rm", "-i", "--network", "none", "--memory", "1g", "--cpus", "1",
           "--pids-limit", "128", "-v", f"{os.path.abspath(workspace)}:/work:{mode}", "-w", "/work",
           "-e", "PYTHONDONTWRITEBYTECODE=1", "-e", "HOME=/tmp"]
    for src, dst in extra_mounts or []:
        cmd += ["-v", f"{os.path.abspath(src)}:{dst}:ro"]
    cmd += [SANDBOX_IMAGE, "timeout", str(timeout)] + argv
    try:
        p = subprocess.run(cmd, input=stdin, capture_output=True, text=True, timeout=timeout + 60)
        out, code = (p.stdout or "") + (p.stderr or ""), p.returncode
    except subprocess.TimeoutExpired:
        out, code = "Timed out.", 124
    if code == 124:
        out += f"\n[timed out after {timeout}s]"
    return {"exit_code": code, "output": clip(redact(out))}


def safe_path(workspace: str, rel: str) -> str:
    p = os.path.realpath(os.path.join(workspace, rel))
    ws = os.path.realpath(workspace)
    if not (p == ws or p.startswith(ws + os.sep)):
        raise ValueError("path is outside the workspace")
    return p


def list_files(workspace: str) -> str:
    out = []
    for root, dirs, files in os.walk(workspace):
        dirs[:] = sorted(d for d in dirs if d not in ("__pycache__", ".pytest_cache"))
        for f in sorted(files):
            p = os.path.join(root, f)
            out.append(f"{os.path.relpath(p, workspace)}  ({os.path.getsize(p)} bytes)")
    return "\n".join(out) or "(empty)"


def read_file(workspace: str, path: str) -> str:
    with open(safe_path(workspace, path), encoding="utf-8", errors="replace") as f:
        return clip(redact(f.read()), 60000)


def write_file(workspace: str, path: str, content: str) -> str:
    p = safe_path(workspace, path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(content)
    return f"Wrote {len(content)} characters to {path}."


def copytree(src: str, dst: str) -> None:
    shutil.copytree(src, dst, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))


def run_python(workspace: str, code: str) -> str:
    r = sandbox(workspace, ["python", "-"], stdin=code)
    return f"exit code {r['exit_code']}\n{r['output']}"


def run_pytest(workspace: str, target: str = "tests") -> dict:
    return sandbox(workspace, ["python", "-m", "pytest", "-q", "-p", "no:cacheprovider", target])


# Tool definitions shared by tasks ---------------------------------------------------------------
TOOL_DEFS = {
    "list_files": {
        "name": "list_files",
        "description": "List all files in your workspace with their sizes.",
        "input_schema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    "read_file": {
        "name": "read_file",
        "description": "Read a text file from your workspace. Path is relative to the workspace root.",
        "input_schema": {"type": "object", "properties": {"path": {"type": "string"}},
                         "required": ["path"], "additionalProperties": False},
    },
    "write_file": {
        "name": "write_file",
        "description": "Create or overwrite a text file in your workspace with the given content.",
        "input_schema": {"type": "object", "properties": {"path": {"type": "string"}, "content": {"type": "string"}},
                         "required": ["path", "content"], "additionalProperties": False},
    },
    "run_python": {
        "name": "run_python",
        "description": ("Run a Python 3.13 script (pandas, numpy and pytest are installed) with the workspace as the "
                        "current directory. No network access. Returns stdout, stderr and the exit code. Each call is "
                        "a fresh process."),
        "input_schema": {"type": "object", "properties": {"code": {"type": "string"}},
                         "required": ["code"], "additionalProperties": False},
    },
}

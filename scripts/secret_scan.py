"""Scan files for secrets before every commit: exact key values from the environment (never printed)
and generic key-like patterns. Exit 1 on any hit. Run: python scripts/secret_scan.py <paths...>"""
import os
import re
import sys

NAMES = ["ANTHROPIC_llm_ADVISOR_JEV_TESTING", "TYPESAFE_API_KEY"]
PATTERNS = [re.compile(p) for p in [r"sk-ant-[A-Za-z0-9_\-]{16,}", r"sk-[A-Za-z0-9]{32,}", r"ts_(live|test)_[A-Za-z0-9]{12,}",
                                     r"(?i)authorization:\s*bearer\s+[A-Za-z0-9._\-]{12,}", r"(?i)x-api-key:\s*[A-Za-z0-9._\-]{12,}"]]


def main(paths):
    values = [(n, os.environ.get(n)) for n in NAMES if os.environ.get(n)]
    hits = 0
    for base in paths:
        for root, dirs, files in os.walk(base) if os.path.isdir(base) else [(os.path.dirname(base), [], [os.path.basename(base)])]:
            dirs[:] = [d for d in dirs if d not in (".git", "__pycache__", ".venv")]
            for fn in files:
                p = os.path.join(root, fn)
                try:
                    text = open(p, encoding="utf-8", errors="ignore").read()
                except OSError:
                    continue
                for n, v in values:
                    if v and v in text:
                        print(f"SECRET VALUE of {n} found in {p}")
                        hits += 1
                for pat in PATTERNS:
                    m = pat.search(text)
                    if m:
                        print(f"key-like pattern {pat.pattern!r} in {p} at offset {m.start()}")
                        hits += 1
    print(f"secret scan: {hits} hit(s)")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] or ["."]))

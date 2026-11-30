"""A shell command in the subject's folder: sees exit, out (stdout and stderr), ms, bytes and files changed.

    run: pytest -q
    run: python -m build
"""
from __future__ import annotations

import subprocess
import time
from pathlib import Path

LIMIT = 600                                      # seconds; a hung command is a failed line, not a hung lab


def status(folder: Path) -> set[str]:
    done = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all"], cwd=folder,
                          capture_output=True, text=True)
    return {line[3:] for line in done.stdout.splitlines()}


def run(subject: Path, text: str) -> dict:
    before = status(subject)
    start = time.perf_counter()
    try:
        done = subprocess.run(text, shell=True, cwd=subject, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=LIMIT)
        code, out = done.returncode, done.stdout + done.stderr
    except subprocess.TimeoutExpired:
        code, out = "timeout", ""
    ms = round((time.perf_counter() - start) * 1000)
    return {"exit": code, "out": out, "ms": ms, "bytes": len(out.encode("utf-8")),
            "changed": sorted(status(subject) - before)}

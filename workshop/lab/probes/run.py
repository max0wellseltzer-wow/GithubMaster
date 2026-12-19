"""A shell command in the subject's folder: sees exit, out (stdout and stderr), ms, bytes and files changed.

    run: pytest -q
    run: python -m build
    run: python {ghm}/loadout/doctorGHM.py .      {ghm} is GithubMaster's own folder, to run its tools on the subject
"""
from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path

GHM = Path(__file__).resolve().parents[3]
LIMIT = 600           # seconds (LAB_TIMEOUT overrides); a hung command is a failed line, not a hung lab


def status(folder: Path) -> set[str]:
    done = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all"], cwd=folder,
                          capture_output=True, text=True)
    return {line[3:] for line in done.stdout.splitlines()}


def run(subject: Path, text: str) -> dict:
    before = status(subject)
    text = text.replace("{ghm}", GHM.as_posix())
    start = time.perf_counter()
    try:
        done = subprocess.run(text, shell=True, cwd=subject, capture_output=True, text=True,
                              encoding="utf-8", errors="replace",
                              timeout=float(os.environ.get("LAB_TIMEOUT") or LIMIT))
        code, out = done.returncode, done.stdout + done.stderr
    except subprocess.TimeoutExpired:
        code, out = "timeout", ""
    ms = round((time.perf_counter() - start) * 1000)
    return {"exit": code, "out": out, "ms": ms, "bytes": len(out.encode("utf-8")),
            "changed": sorted(status(subject) - before)}

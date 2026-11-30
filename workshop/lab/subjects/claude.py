"""A Claude Code workspace: a fresh project with a stack applied (`claude:lean`), or `claude:project` bare.

The stack is applied by loadout/applyGHM.py, the same way a real workspace gets it.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

GHM = Path(__file__).resolve().parents[3]


def make(spec: str, into: Path) -> Path:
    into.mkdir(parents=True)
    subprocess.run(["git", "init", "-q"], cwd=into, check=True)
    if spec and spec != "project":
        done = subprocess.run([sys.executable, str(GHM / "loadout" / "applyGHM.py"), str(into), spec],
                              capture_output=True, text=True)
        if done.returncode:
            raise RuntimeError(f"applyGHM {spec}: {(done.stderr or done.stdout).strip()[-300:]}")
    return into

"""A Claude Code workspace: a fresh project with a stack applied (`claude:lean`), or `claude:project` bare.

The same as `stack:<name>` with no repo under it; kept as its own name because the claude probe pairs with it.
"""
from __future__ import annotations

import importlib.util
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent


def make(spec: str, into: Path) -> Path:
    if spec and spec != "project":
        loaded = importlib.util.spec_from_file_location("lab_subject_stack_for_claude", HERE / "stack.py")
        stack = importlib.util.module_from_spec(loaded)
        loaded.loader.exec_module(stack)
        return stack.make(spec, into)
    into.mkdir(parents=True)
    subprocess.run(["git", "init", "-q"], cwd=into, check=True)
    return into

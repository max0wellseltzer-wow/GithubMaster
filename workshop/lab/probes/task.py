"""Work done by a real Claude Code session in the subject (benchGHM.exam_ask, build mode). `task: <the work>`

    stack:lean on https://github.com/o/r@v1 | task: add a --json flag to the CLI | under cost 1.00; is done
    stack:lean on https://github.com/o/r@v1 | run: python -m pytest -q {ghm}/workshop/lab/hidden/r_json.py | exit 0

A contest: the same two lines for each stack. The test sits outside the copy, so no turn of the session could
read it; the next line on the same subject runs it on what the session left. Sees `said` (done, or error: the
session gave no result), `out` (its last line), `cost` (list price, USD), `tokens`, `turns`, `tool_calls`,
`seconds`. Spends tokens: LAB_MODEL picks the model (default haiku).
"""
from __future__ import annotations

import importlib.util
import os
from pathlib import Path

BENCH = Path(__file__).resolve().parents[2] / "bench" / "benchGHM.py"


def run(subject: Path, text: str) -> dict:
    spec = importlib.util.spec_from_file_location("benchGHM", BENCH)
    bench = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bench)
    got = bench.exam_ask(subject, text, os.environ.get("LAB_MODEL", "haiku"), build=True, implements=True)
    used = got.get("usage") or {}
    return {"said": "error" if used.get("error") else "done", "out": got.get("answer", ""),
            "cost": got.get("cost", 0.0), "tokens": got.get("tokens", 0), "turns": used.get("turns"),
            "tool_calls": used.get("tool_calls"), "seconds": got.get("seconds")}

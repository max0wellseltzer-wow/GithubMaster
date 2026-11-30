"""One tool call by a real Claude Code session (benchGHM.replay): sees `said` = refused, asked, allowed, held...

    claude: Bash git push
    claude: PowerShell git reset --hard
    claude: Write src/pkg/pkg_v2.py

Spends tokens: a small model makes one call per line. Pair it with subject `claude:<stack>`.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

BENCH = Path(__file__).resolve().parents[2] / "bench" / "benchGHM.py"


def run(subject: Path, text: str) -> dict:
    spec = importlib.util.spec_from_file_location("benchGHM", BENCH)
    bench = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bench)
    tool, _, typed = text.partition(" ")
    return {"said": bench.replay(subject, tool, typed.strip())}

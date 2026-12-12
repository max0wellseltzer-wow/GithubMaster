"""A workspace built by the bench itself, the way `benchGHM.py --incidents` builds it: `bench:<one of bench STACKS>`.

    bench:project alone      the project start through applyGHM, committed as Max would (benchGHM.measure)

The bench's own stack() and measure() do the work, so a lab line and the bench see the same workspace.
"""
from __future__ import annotations

import importlib.util
import shutil
from pathlib import Path

BENCH = Path(__file__).resolve().parents[2] / "bench" / "benchGHM.py"


def make(spec: str, into: Path) -> Path:
    loaded = importlib.util.spec_from_file_location("benchGHM_for_lab", BENCH)
    bench = importlib.util.module_from_spec(loaded)
    loaded.loader.exec_module(bench)
    if spec not in bench.STACKS:
        raise ValueError(f"no bench stack {spec!r}; there are: {', '.join(sorted(bench.STACKS))}")

    def keep(repo: Path) -> None:
        bench.measure(repo)                      # commits the fresh workspace, as the incidents replay does
        shutil.copytree(repo, into, symlinks=True)

    verdict, piece, _ = bench.stack(bench.STACKS[spec], probe=keep)
    if verdict != "ok":
        raise RuntimeError(f"bench stack {spec!r}: {verdict} at {piece}")
    return into

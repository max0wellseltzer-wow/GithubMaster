"""assay.slow: keeps seconds per test from pytest --durations, so the slowest show first (card 287; bred from tests.prefetch x cheapest-falsifier-first).

    python -B install.py <repo>          copies assay_slow.py and hookkit.py to .claude/hooks/, wires PostToolUse:Bash

The script's own selftest is the proof: python -B assay_slow.py --selftest. Cost every session: 0 at start; one hook
run per pytest call; prints nothing. Measured: not measured.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "assay_slow.py", {"PostToolUse": "Bash"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("assay.slow installed")

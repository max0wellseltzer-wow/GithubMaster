"""lift.budget: on a red pytest run, cuts the output to a byte budget with failures first (card 294; bred from lift.delta x cheapest-falsifier-first).

    python -B install.py <repo>          copies lift_budget.py and hookkit.py to .claude/hooks/, wires PostToolUse:Bash

The script's own selftest is the proof: python -B lift_budget.py --selftest. Cost every session: one hook run per pytest
call; at most BUDGET bytes (default 1200) back on a red run. Measured: not measured.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "lift_budget.py", {"PostToolUse": "Bash"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("lift.budget installed")

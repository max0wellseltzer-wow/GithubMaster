"""lift.skips: at Stop, says when skip and xfail marks rose since the last run (card 293; bred from tests.syntax x five-bin-test-triage).

    python -B install.py <repo>          copies lift_skips.py and hookkit.py to .claude/hooks/, wires the Stop hook

The script's own selftest is the proof: python -B lift_skips.py --selftest. Cost every session: one hook run at Stop;
0 bytes out when the count is not up. Measured: not measured.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "lift_skips.py", {"Stop": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("lift.skips installed")

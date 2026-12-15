"""rerun.pair: at Stop, reruns each test that failed last time once and labels it REAL or FLAKY (card 288; bred from tests.lastfail x lift.second).

    python -B install.py <repo>          copies rerun_pair.py and hookkit.py to .claude/hooks/, wires the Stop hook

The script's own selftest is the proof: python -B rerun_pair.py --selftest. Cost every session: one rerun per failed
node at Stop; 0 when green. Measured: not measured.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "rerun_pair.py", {"Stop": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("rerun.pair installed")

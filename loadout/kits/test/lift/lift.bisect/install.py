"""lift.bisect: prints the first commit where one test failed (card 290; bred from tests.lastfail x lift.changed).

    python -B install.py <repo>          copies lift_bisect.py to .claude/hooks/ as a tool (no hook is wired)

The script's own selftest is the proof: python -B lift_bisect.py --selftest. Cost every session: 0 at start; one test
run per step on demand. Measured: not measured.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "lift_bisect.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("lift.bisect installed")

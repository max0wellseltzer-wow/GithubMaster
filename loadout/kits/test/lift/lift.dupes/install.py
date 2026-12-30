"""lift.dupes: groups the test functions that say the same thing in other names of their own (card 292; bred from lift.antigram x five-bin-test-triage).

    python -B install.py <repo>          copies dupes.py to .claude/hooks/ as a tool (no hook is wired)

The script's own selftest is the proof: python -B dupes.py --selftest. Cost every session: 0 at start; one parse of the
test files on demand. Measured: not measured.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "dupes.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("lift.dupes installed")

"""flaky.vote: runs one claim's test three times and prints 3/3 down to 0/3 (card 289; bred from lift.numbers x claims.tests).

    python -B install.py <repo>          copies vote.py to .claude/hooks/ as a tool (no hook is wired)

The script's own selftest is the proof: python -B vote.py --selftest. Cost every session: 0 at start; three test runs
on demand. Measured: not measured.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "vote.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("flaky.vote installed")

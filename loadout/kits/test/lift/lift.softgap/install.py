"""lift.softgap: at Stop, a soft word with no test result beside it sends the session back once to name the gap.

    python -B install.py <repo>          copies lift_softgap.py and hookkit.py to .claude/hooks/, wires Stop
    python -B install.py --selftest      the hook's own selftest

Card 066 (test/lift; Controlled Fire's soft-gap prohibition). Nearest neighbour: lift.numbers (the same Stop, judging
numbers); the delta: the words "should work", "essentially", "to a good approximation" and a few like them. Why: a gap
hidden behind a soft word reads as a result. At most one prompt a session, as the card's floor asks. Cost every session:
0 at start; one script run at Stop. Measured: not measured (the card's kill test, whether reports get longer and no
more right, has not been run).
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "lift_softgap.py", {"Stop": ""}, "--hook")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(subprocess.call([sys.executable, "-B", str(HERE / "lift_softgap.py"), "--selftest"]))
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("lift.softgap installed")

"""lift.second: at Stop, write a diff-and-ask packet by code and send the session once to a cheap second reader.

    python -B install.py <repo>          copies lift_second.py and hookkit.py to .claude/hooks/, wires Stop
    python -B install.py --selftest      the hook's own selftest

Card 063 (test/lift; F8: a review found 20 faults in one new piece, 10 confirmed). Builds the core only: the hook
makes the packet (the ask and the session's whole diff, 12,000 characters at most; second-read.md in the git folder) and tells
the session, once, to have ONE haiku subagent read only that file and answer in at most five lines. It calls no model
itself, so the haiku call and its cost (card 042) belong to the session. Nearest neighbour: lift.changed and gate.base run
code on the diff; this sends a reader. Cost every session: 0 at start; a diff of 10 or more changed lines costs one haiku
call and one extra turn at Stop, once. Measured: not measured (the card's floor, under 10% of the task, and its kill
test, one planted bug in two, have not been run).
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "lift_second.py", {"Stop": ""}, "--hook")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(subprocess.call([sys.executable, "-B", str(HERE / "lift_second.py"), "--selftest"]))
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("lift.second installed")

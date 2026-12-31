"""lift.triage: `triage.py --fails < test.log` splits a red run into new and known failures; `triage.py <file>` lists its numbers.

    python -B install.py <repo>          copies triage.py to <repo>/.claude/hooks/ (run it: python .claude/hooks/triage.py <file>)
    python -B install.py --selftest      triage.py's own selftest

Card 067 (test/lift; ticket 18 proof rule 7; F8; harness audit/corpus-triage-spark.md). Builds the core only: the
extractor and the sheet; the second reader's session is the owner's to start, handed the list, and runs only before a
commit that adds numbers. Plain piece: no hook, no settings. Nearest neighbour: lift.numbers (numbers in a reply, at Stop);
this one takes a file (a docstring, a page) on request. Why: a reader asked to find the wrong numbers skips some unless
the list is made by code first. Cost every session: 0 (nothing runs unless asked). Measured: not measured (the card's
kill test, more wrong numbers found than a reader with no harness, has not been run).
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "triage.py")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(subprocess.call([sys.executable, "-B", str(HERE / "triage.py"), "--selftest"]))
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("lift.triage installed")

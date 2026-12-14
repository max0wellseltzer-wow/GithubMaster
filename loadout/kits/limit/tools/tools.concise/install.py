"""tools.concise: One command runs a workspace's checks and prints one line each, the detail kept in a file.

Card 037, resting on S8 (a concise reply used about a third of the tokens) and ticket 16 item 30. Why: a check's full
output is what a session pays to read; one ok line per passing check is enough. A failing check prints its evidence
whole. Copies concise.py to .claude/hooks/; it reads config/checks.txt. Cost every session: 0 at start, no hook.
It dies if trim.pointer already cuts those outputs to the same size.
Measured: not measured.

    python <GithubMaster>/loadout/kits/limit/tools/tools.concise/install.py <repo>      copies concise.py to .claude/hooks/concise.py; safe to run again
    python -B concise.py --selftest      must print OK
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "concise.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("tools.concise installed")

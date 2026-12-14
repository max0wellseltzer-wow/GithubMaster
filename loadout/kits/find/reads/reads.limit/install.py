"""reads.limit: a Read of a file over 400 lines with no limit is read to 400 lines, with a note (card 238).

    python -B <GithubMaster>/loadout/kits/find/reads/reads.limit/install.py <repo>

Copies reads_limit.py and hookkit.py to .claude/hooks/ and adds one PreToolUse hook on Read. The script's own
--selftest is the proof. A Read that gives its own limit, or a file of 400 lines or fewer, is left alone.
Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "reads_limit.py", {"PreToolUse": "Read"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("reads.limit installed")

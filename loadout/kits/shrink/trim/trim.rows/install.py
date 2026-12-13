"""trim.rows: folds a run of alike rows in a long shell output into one row and a count (card 237).

    python -B <GithubMaster>/loadout/kits/shrink/trim/trim.rows/install.py <repo>

Copies trim_rows.py and hookkit.py to .claude/hooks/ and adds one PostToolUse hook on Bash. The script's own
--selftest is the proof. Stacks beside trim.pointer (which handles the same long outputs by a head and a tail).
Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "trim_rows.py", {"PostToolUse": "Bash"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("trim.rows installed")

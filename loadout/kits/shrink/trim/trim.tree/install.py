"""trim.tree: folds a long directory listing into per-directory counts and the rarest names (card 240).

    python -B <GithubMaster>/loadout/kits/shrink/trim/trim.tree/install.py <repo>

Copies trim_tree.py and hookkit.py to .claude/hooks/ and adds one PostToolUse hook on Bash. The script's own
--selftest is the proof. Listings only: a Bash command that is `ls` or `find` with more than 3,000 bytes of output.
Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "trim_tree.py", {"PostToolUse": "Bash"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("trim.tree installed")

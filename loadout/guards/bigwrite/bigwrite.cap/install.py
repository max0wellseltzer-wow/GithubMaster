"""Install the big-write guard (bigwrite_cap.py): a Write of over 1 MB, or of binary content, is refused.

    python <GithubMaster>/loadout/guards/bigwrite/bigwrite.cap/install.py <repo>

Copies bigwrite_cap.py and kits/hookkit.py to .claude/hooks/ and adds it as a PreToolUse hook on Write. The
paths scratch/ and data/ are exempt. One process per write; no tokens unless it refuses. Stacks on anything.
Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "bigwrite_cap.py", {"PreToolUse": "Write|Edit|MultiEdit|NotebookEdit"})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("bigwrite.cap installed")

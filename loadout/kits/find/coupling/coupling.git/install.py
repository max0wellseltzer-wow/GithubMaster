"""Install coupling_git.py: editing a file names the files that usually change with it in git history.

    python <GithubMaster>/loadout/kits/find/coupling/coupling.git/install.py <repo>

Copies coupling_git.py and kits/hookkit.py to .claude/hooks/ and adds it as a PostToolUse hook on Edit, Write and
MultiEdit. One line per partner file, once per file per session; silent otherwise. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "coupling_git.py", {"PostToolUse": "Edit|Write|MultiEdit"})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("coupling.git installed")

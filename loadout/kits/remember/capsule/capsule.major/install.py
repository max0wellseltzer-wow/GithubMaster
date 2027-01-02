"""capsule.major: when a dependency's major version changes, says so once; `docs NAME` fetches that major's docs once
(capsule_major.py).

    python <GithubMaster>/loadout/kits/remember/capsule/capsule.major/install.py <repo>

SessionStart, and PostToolUse on edits and the shell. Copies the script and kits/hookkit.py to .claude/hooks/. Stacks
on anything. The docs command needs an installed ctx7 (npm install -g ctx7); without it the notice still works.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "capsule_major.py", {"SessionStart": "", "PostToolUse": "Bash|PowerShell|Edit|Write|MultiEdit"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("capsule.major installed")

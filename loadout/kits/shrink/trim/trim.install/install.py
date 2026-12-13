"""A package install that worked gives the session one line and its warnings, not pages of progress.

    python <GithubMaster>/loadout/kits/shrink/trim/trim.install/install.py <repo>

Copies trim_install.py to .claude/hooks/ and adds one PostToolUse hook on Bash and PowerShell. It changes what the
session reads, never what runs. One hook process after every shell call; no tokens unless it acts, and then fewer.
Stacks on anything, trim.quiet, trim.pointer and rtk.base included. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/trim_install.py"'


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "trim_install.py")
    settings_merge.merge(Path(repo).resolve(), {
        "PostToolUse": [{"matcher": "Bash|PowerShell", "hooks": [{"type": "command", "command": HOOK}]}],
    })


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("trim.install installed")

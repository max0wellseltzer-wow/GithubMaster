"""Lines no one reads (minified code, base64, hex, one-line JSON) reach the session as tags and one path.

    python <GithubMaster>/loadout/kits/shrink/trim/trim.blob/install.py <repo>

Copies trim_blob.py to .claude/hooks/ and adds one PostToolUse hook on Bash and PowerShell. It changes what the
session reads, never what runs. The whole outputs pile up in scratch/blob/ (scratch/ is ignored by git here): the
sweep, or Max, clears them. One hook process after every shell call; no tokens unless it acts, and then fewer.
Stacks on anything, trim.pointer included. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/trim_blob.py"'


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "trim_blob.py")
    settings_merge.ignore(repo, ["scratch/"], "kits/shrink/trim/trim.blob")
    settings_merge.merge(Path(repo).resolve(), {
        "PostToolUse": [{"matcher": "Bash|PowerShell", "hooks": [{"type": "command", "command": HOOK}]}],
    })


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("trim.blob installed")

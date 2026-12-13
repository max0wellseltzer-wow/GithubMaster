"""Every path under the session's working folder shown relative to it, in shell, Glob and Grep output.

    python <GithubMaster>/loadout/kits/shrink/trim/trim.paths/install.py <repo>

Copies trim_paths.py to .claude/hooks/ and adds one PostToolUse hook on Bash, PowerShell, Glob and Grep. It changes
what the session reads, never what runs. No tokens unless it acts, then fewer. Stacks on anything, rtk.base and
trim.pointer included. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/trim_paths.py"'


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "trim_paths.py")
    settings_merge.merge(Path(repo).resolve(), {
        "PostToolUse": [{"matcher": "Bash|PowerShell|Glob|Grep", "hooks": [{"type": "command", "command": HOOK}]}],
    })


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("trim.paths installed")

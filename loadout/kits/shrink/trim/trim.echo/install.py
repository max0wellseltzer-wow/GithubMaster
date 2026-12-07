"""A shell output that only echoes the session's own command, or a file it just wrote, gives it one line.

    python <GithubMaster>/loadout/kits/shrink/trim/trim.echo/install.py <repo>

Copies trim_echo.py to .claude/hooks/ and adds it as a PostToolUse hook on Bash, PowerShell and the file-writing tools
(a Write is remembered, an edit forgets it) and as a SessionStart and PreCompact hook. It changes what the session
reads, never what runs. One hook process after every shell call and file write; no tokens unless it acts, and then
fewer. Stacks on anything, trim.same and trim.pointer included. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/trim_echo.py"'


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "trim_echo.py")
    hook = [{"type": "command", "command": HOOK}]
    settings_merge.merge(Path(repo).resolve(), {
        "PostToolUse": [{"matcher": "Bash|PowerShell|Write|Edit|MultiEdit|NotebookEdit", "hooks": hook}],
        "SessionStart": [{"matcher": "compact|clear", "hooks": hook}],
        "PreCompact": [{"hooks": hook}],
    })


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("trim.echo installed")

"""Refuse a shell command that failed the same way three times running, until a file is edited or it is sent again.

    python <GithubMaster>/loadout/guards/breaker/breaker.trip/install.py <repo> [--after N]

Copies breaker_trip.py to .claude/hooks/ and adds it as a PreToolUse and PostToolUseFailure hook on the shell
tools, and as a PostToolUse hook on the shell and editing tools (a success or an edit closes the circuit; its
docstring gives the states). `--after N` refuses after N failures, not 3: it is written as GHM_BREAKER_AFTER in the
workspace's settings, where the hook reads it, and a later install without the option keeps it. One hook process
around every shell command and after every edit; no tokens unless it refuses, and then one refusal instead of a failing
run. Needs a Claude Code that has the PostToolUseFailure event; on an older one nothing is counted. Stacks on
anything. Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/breaker_trip.py"'


def install(repo: Path, after: int = 0) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "breaker_trip.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "breaker_trip.py", dest)
    hook = [{"type": "command", "command": HOOK}]
    settings_merge.merge(repo, {
        "PreToolUse": [{"matcher": "Bash|PowerShell", "hooks": hook}],
        "PostToolUseFailure": [{"matcher": "Bash|PowerShell", "hooks": hook}],
        "PostToolUse": [{"matcher": "Bash|PowerShell|Edit|Write|MultiEdit|NotebookEdit", "hooks": hook}],
    })
    if after:
        settings_merge.env(repo, {"GHM_BREAKER_AFTER": str(after)}, replace=True)


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__), int(sys.argv[sys.argv.index("--after") + 1]) if "--after" in sys.argv else 0)
    print("breaker.trip installed")

"""Refuse, once, an edit that would put a file back a third time into content it already held: a session going in a circle.

    python <GithubMaster>/loadout/guards/loop/loop.cycle/install.py <repo>

Copies loop_cycle.py to .claude/hooks/ and adds it as a PreToolUse and PostToolUse hook on Edit, Write and MultiEdit
(its docstring says what is counted and what is not caught). One hook process before and after every edit; no tokens
unless it refuses, and then one refusal instead of another round of the loop. Stacks on anything. Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/loop_cycle.py"'


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "loop_cycle.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "loop_cycle.py", dest)
    group = [{"matcher": "Edit|Write|MultiEdit", "hooks": [{"type": "command", "command": HOOK}]}]
    settings_merge.merge(repo, {"PreToolUse": group, "PostToolUse": group})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("loop.cycle installed")

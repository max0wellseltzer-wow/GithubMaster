"""End every session with a ready-to-resume note, written by a hook, and show it to the next session once.

    python <GithubMaster>/loadout/kits/remember/shutdown/shutdown.stub/install.py <repo>

Deep Work's shutdown ritual, kept on by a hook instead of by anyone's memory. At SessionEnd (which /clear also
fires) and before a compaction it writes a stub of facts: the goal, the commits made, the files left
uncommitted, and the session's own last words on what is open. The next session that starts fresh or after
/clear is shown it once. The stubs live in the checkout's git folder, so they are never committed, never a
stray, and each worktree keeps its own. What it writes and when: shutdown_stub.py's docstring. Carries the goal
when kits/limit/goal/goal.line is installed and does without when it is not. Stacks on anything. Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/shutdown_stub.py"'


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "shutdown_stub.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "shutdown_stub.py", dest)
    settings_merge.merge(repo, {
        "SessionEnd": [{"hooks": [{"type": "command", "command": HOOK + " --end"}]}],
        "PreCompact": [{"hooks": [{"type": "command", "command": HOOK + " --end"}]}],
        "SessionStart": [{"hooks": [{"type": "command", "command": HOOK + " --start"}]}],
    })


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("shutdown.stub installed")

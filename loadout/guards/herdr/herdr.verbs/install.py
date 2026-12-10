"""Install the herdr guard (herdr_guard.py): through hc a session may run guarded Claude helpers and nothing else.

    python <GithubMaster>/loadout/guards/herdr/herdr.verbs/install.py <repo>

herdr-core's `hc` runs any command in a terminal of its own, so a command typed as `hc exec git commit`
is matched by no deny or ask rule, and what `hc file write` writes is seen by no write guard. This piece
adds the hook that closes that way round (the list is herdr_guard.py's docstring): a session may look,
start a Claude helper at the root of the workspace or of one of its git worktrees, and drive the helpers
it started. A command that names hc anywhere else than in a search, a message or the like is refused.
Where hc is not installed the hook has nothing to refuse. Sessions are denied the Edit of the hook file
(a Write rule for a path never matches in Claude Code 2.1.325, so none is written). Stacks on anything.
Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/herdr_guard.py"'


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "herdr_guard.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "herdr_guard.py", dest)
    settings_merge.merge(repo, {"PreToolUse": [{"matcher": "Bash|PowerShell",
                                                "hooks": [{"type": "command", "command": HOOK}]}]},
                         deny=["Edit(.claude/hooks/herdr_guard.py)"])


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("herdr.verbs installed")

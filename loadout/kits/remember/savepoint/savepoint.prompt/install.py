"""Take a savepoint of the whole working tree at every prompt, kept in git under refs/savepoints/; any one can be put back.

    python <GithubMaster>/loadout/kits/remember/savepoint/savepoint.prompt/install.py <repo>

Copies save_point.py to .claude/hooks/ and adds one UserPromptSubmit hook. It saves what Claude Code's own rewind does
not: files a shell command changed. The repo's index, branch, HEAD and stash are never touched (its docstring says how,
and gives the `list`, `diff` and `restore` commands). One `git add` into a side index per prompt; no tokens ever.
Needs a git repo; outside one it does nothing. Stacks on anything. Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/save_point.py"'


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "save_point.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "save_point.py", dest)
    settings_merge.merge(repo, {"UserPromptSubmit": [{"hooks": [{"type": "command", "command": HOOK}]}]})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("savepoint.prompt installed")

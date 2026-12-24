"""A whole read of a big file (over 400 lines) is answered with its outline and line ranges, and one over 200 KB with
no outline is refused; reads with an offset or limit pass.

    python <GithubMaster>/loadout/kits/find/reads/reads.outline/install.py <repo>

Copies read_outline.py to .claude/hooks/ and adds it as a PreToolUse hook on Read. It refuses one call and gives the
outline in the refusal, so it costs a turn when it acts: the bench's leave-one-out arm says whether the lines not
read pay for that turn. Stacks on anything, reads.once included. Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/read_outline.py"'


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "read_outline.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "read_outline.py", dest)
    settings_merge.merge(repo, {"PreToolUse": [{"matcher": "Read", "hooks": [{"type": "command", "command": HOOK}]}]})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("reads.outline installed")

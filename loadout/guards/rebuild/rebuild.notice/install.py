"""Make sure the owner knows: they are shown every refusal before their next message, and asked before a new package.

    python <GithubMaster>/loadout/guards/rebuild/rebuild.notice/install.py <repo>

A guard that refuses tells the session, not Max. This piece adds the two hooks that tell him
(rebuild_notice.py's docstring): his next message is held once while anything he has not seen was
refused, and the first file of a new package under src/ stops and asks him, naming the packages the repo
already has. It refuses nothing itself. It reads the ledger dupes.graph and gate.base write, so with
neither installed it has nothing to show and only asks about new packages. Stacks on anything. Safe to
run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/rebuild_notice.py"'


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "rebuild_notice.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "rebuild_notice.py", dest)
    settings_merge.merge(repo, {
        "UserPromptSubmit": [{"hooks": [{"type": "command", "command": HOOK + " --prompt"}]}],
        "PreToolUse": [{"matcher": "Write", "hooks": [{"type": "command", "command": HOOK}]}],
    })


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("rebuild.notice installed")

"""A file read again, unchanged, in the same context: one line instead of the whole file.

    python <GithubMaster>/loadout/kits/find/reads/reads.once/install.py <repo>

Copies read_once.py to .claude/hooks/ and adds it as a PostToolUse hook on Read and as a SessionStart and
PreCompact hook (a compaction or /clear makes it forget, because the earlier copy is gone). It changes what the
session reads, never what runs. One hook process after every Read; no tokens unless it acts, and then fewer.
Stacks on anything. Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/read_once.py"'


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "read_once.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "read_once.py", dest)
    hook = [{"type": "command", "command": HOOK}]
    settings_merge.merge(repo, {
        "PostToolUse": [{"matcher": "Read", "hooks": hook}],
        "SessionStart": [{"matcher": "compact|clear", "hooks": hook}],
        "PreCompact": [{"hooks": hook}],
    })


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("reads.once installed")

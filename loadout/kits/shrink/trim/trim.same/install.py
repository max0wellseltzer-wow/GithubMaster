"""A shell command that prints again exactly what it printed last time gives the session one line, not the output.

    python <GithubMaster>/loadout/kits/shrink/trim/trim.same/install.py <repo>

Copies trim_same.py to .claude/hooks/ and adds it as a PostToolUse hook on Bash and PowerShell and as a SessionStart
and PreCompact hook (a compaction or /clear makes it forget, because the first copy is gone). It changes what the
session reads, never what runs. One hook process after every shell command; no tokens unless it acts, and then fewer.
Stacks on anything, trim.pointer included (its docstring says what the two do with one long repeated output).
Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/trim_same.py"'


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "trim_same.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "trim_same.py", dest)
    hook = [{"type": "command", "command": HOOK}]
    settings_merge.merge(repo, {
        "PostToolUse": [{"matcher": "Bash|PowerShell", "hooks": hook}],
        "SessionStart": [{"matcher": "compact|clear", "hooks": hook}],
        "PreCompact": [{"hooks": hook}],
    })


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("trim.same installed")

"""Only the news: a shell output whose lines are almost all already in the context gives the session its new lines.

    python <GithubMaster>/loadout/kits/shrink/trim/trim.novel/install.py <repo>

Copies trim_novel.py to .claude/hooks/ and adds it as a PostToolUse hook on Bash and PowerShell and as a SessionStart
and PreCompact hook (a compaction or /clear makes it forget). It changes what the session reads, never what runs. One
hook process after every shell call; no tokens unless it acts, and then fewer. Stacks on anything, trim.same and
index.bloom included. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/trim_novel.py"'


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "trim_novel.py")
    hook = [{"type": "command", "command": HOOK}]
    settings_merge.merge(Path(repo).resolve(), {
        "PostToolUse": [{"matcher": "Bash|PowerShell", "hooks": hook}],
        "SessionStart": [{"matcher": "compact|clear", "hooks": hook}],
        "PreCompact": [{"hooks": hook}],
    })


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("trim.novel installed")

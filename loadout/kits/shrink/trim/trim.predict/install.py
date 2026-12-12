"""Dead reckoning: a command ending in `# expect: <text>` that gets it reaches the session as "as predicted".

    python <GithubMaster>/loadout/kits/shrink/trim/trim.predict/install.py <repo>

Copies trim_predict.py to .claude/hooks/ and adds it as a PostToolUse hook on Bash and PowerShell and as a
SessionStart hook, which tells the session the convention in one line (about 60 tokens a start). It changes what the
session reads, never what runs. Stacks on anything, trim.quiet and trim.pointer included. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/trim_predict.py"'


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "trim_predict.py")
    hook = [{"type": "command", "command": HOOK}]
    settings_merge.merge(Path(repo).resolve(), {
        "PostToolUse": [{"matcher": "Bash|PowerShell", "hooks": hook}],
        "SessionStart": [{"hooks": hook}],
    })


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("trim.predict installed")

"""The error atlas: an error this repo's sessions already fixed comes back with what fixed it.

    python <GithubMaster>/loadout/kits/remember/memory/memory.errors/install.py <repo>

Copies error_atlas.py to .claude/hooks/ and adds it as a PostToolUse and PostToolUseFailure hook on the shell and
file-editing tools. It learns into .claude/error-atlas.jsonl (commit it to share it with every clone). One hook
process after every shell call and edit; no tokens until a known error comes back, then a few lines.
Stacks on anything, breaker.trip and memory.recipes included. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/error_atlas.py"'


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "error_atlas.py")
    hook = [{"type": "command", "command": HOOK}]
    settings_merge.merge(Path(repo).resolve(), {
        "PostToolUse": [{"matcher": "Bash|PowerShell|Edit|Write|MultiEdit", "hooks": hook}],
        "PostToolUseFailure": [{"matcher": "Bash|PowerShell", "hooks": hook}],
    })


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("memory.errors installed")

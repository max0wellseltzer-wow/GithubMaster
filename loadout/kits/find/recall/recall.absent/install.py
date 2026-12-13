"""Negative space: what sessions searched for here and did not find, told to the next one at its start.

    python <GithubMaster>/loadout/kits/find/recall/recall.absent/install.py <repo>

Copies absent.py to .claude/hooks/ and adds it as a PostToolUse hook on Glob and Grep, a PostToolUseFailure hook on
Read and a SessionStart hook. It keeps .claude/absent.jsonl in the repo. Cost every session: at most 12 lines at
start, none when nothing was missed. Stacks on anything, recall.ledger included. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/absent.py"'


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "absent.py")
    hook = [{"type": "command", "command": HOOK}]
    settings_merge.merge(Path(repo).resolve(), {
        "PostToolUse": [{"matcher": "Glob|Grep", "hooks": hook}],
        "PostToolUseFailure": [{"matcher": "Read", "hooks": hook}],
        "SessionStart": [{"hooks": hook}],
    })


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("recall.absent installed")

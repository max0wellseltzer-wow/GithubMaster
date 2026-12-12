"""Count every Read of a memory note, so the notes nobody reads can be found and let go.

    python <GithubMaster>/loadout/kits/remember/memory/memory.decay/install.py <repo>

Copies memory_decay.py to .claude/hooks/ and adds one PostToolUse hook on Read. The counts go to
.claude/memory-reads.json; `python .claude/hooks/memory_decay.py cold` lists the cold notes. It moves and deletes
nothing. No tokens at any time; one hook process after every Read. Stacks on memory.base, memory.tiers and
recall.focus (their docstrings say what each loads). Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/memory_decay.py"'


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "memory_decay.py")
    settings_merge.merge(Path(repo).resolve(), {
        "PostToolUse": [{"matcher": "Read", "hooks": [{"type": "command", "command": HOOK}]}],
    })


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("memory.decay installed")

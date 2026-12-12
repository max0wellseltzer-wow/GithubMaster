"""Asked before: a session whose first prompt an earlier session here already answered is handed that answer.

    python <GithubMaster>/loadout/kits/find/recall/recall.again/install.py <repo>

Copies again.py, budget.price's price_tag.py (the prompt matching it imports) and budget.window's usage_window.py
(which price_tag.py imports) to .claude/hooks/, and adds one UserPromptSubmit hook. Only again.py is hooked: the
other two are copied as code, and add no hook of their own. It speaks at most once a session, only when an earlier
session's first prompt shares most of its words. Stacks on anything, budget.price included (the same files, copied
once). Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(LOADOUT))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/again.py"'
BUDGET = LOADOUT / "kits" / "limit" / "budget"


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "again.py")
    settings_merge.place(BUDGET / "budget.price", repo, "price_tag.py")
    settings_merge.place(BUDGET / "budget.window", repo, "usage_window.py")
    settings_merge.merge(Path(repo).resolve(), {
        "UserPromptSubmit": [{"hooks": [{"type": "command", "command": HOOK}]}],
    })


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("recall.again installed")

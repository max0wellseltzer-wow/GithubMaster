"""A price tag on a task before it starts: what like tasks cost this repo's sessions before, when that was a lot.

    python <GithubMaster>/loadout/kits/limit/budget/budget.price/install.py <repo>

Copies price_tag.py and budget.window's usage_window.py (the transcript reader it uses) to .claude/hooks/ and adds one
UserPromptSubmit hook. It speaks at most once a session, only when three or more earlier sessions began alike and
their median cost passed GHM_PRICE_TAG (default 3M input-token equivalents). Stacks on anything, budget.window
included (the same usage_window.py, copied once). Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/price_tag.py"'


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "price_tag.py")
    settings_merge.place(HERE.parent / "budget.window", repo, "usage_window.py")
    settings_merge.merge(Path(repo).resolve(), {
        "UserPromptSubmit": [{"hooks": [{"type": "command", "command": HOOK}]}],
    })


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("budget.price installed")

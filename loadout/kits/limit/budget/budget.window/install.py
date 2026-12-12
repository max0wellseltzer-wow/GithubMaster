"""Tell a session, once, when this PC's five-hour usage window is near its own largest, and when it resets.

    python <GithubMaster>/loadout/kits/limit/budget/budget.window/install.py <repo>

Copies usage_window.py to .claude/hooks/ and adds one UserPromptSubmit hook. It reads every transcript on this PC of
the last week (only the changed ones again) and says nothing until the window now passes 80% of the week's largest;
then one line, once a window. `python .claude/hooks/usage_window.py now` prints the week's windows.
Stacks on anything, budget.meter and budget.cap included. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/usage_window.py"'


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "usage_window.py")
    settings_merge.merge(Path(repo).resolve(), {
        "UserPromptSubmit": [{"hooks": [{"type": "command", "command": HOOK}]}],
    })


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("budget.window installed")

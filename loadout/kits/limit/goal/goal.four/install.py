"""goal.four: a long rambled prompt is told which of the four questions it left open.

Why: the build process in Max's notes of 2026-12-02 (a video on shipping with Claude Code) starts with a ramble,
spoken, and four questions most people leave unanswered: the outcome, what the output looks like, what counts as
done, what is good enough; and one that narrows it: if it could do one thing well, which. A plan built on a ramble
that never said "done" rebuilds later. goal.line holds a goal once it is set; this asks for the parts before one is.
Cost every session: 0 bytes at start; one UserPromptSubmit hook run per prompt, silent unless a prompt of 120 words
or more (or one that starts `ramble:`) leaves two or more open, and then at most once a session (~300 bytes).
Measured: not measured.

    python -B install.py <repo>          copies goal_four.py and hookkit.py to .claude/hooks/, wires the hook
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "goal_four.py", {'UserPromptSubmit': ''}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("goal.four installed")

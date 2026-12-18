"""decide.feedback: feedback from people is logged, shown open at start, and closed when fixed.

Why: Max's notes of 2026-12-02 (the shipping video): "if you're not putting it out there and getting feedback,
you're really just building for yourself": ship the smallest thing, then build from what the market says. Feedback
heard in a chat or a text is lost by the next session. This keeps it as open items, puts the oldest in front of every
new session, and closes each when it ships, so the next round is chosen by the people who used it.
What it adds: decide_feedback.py and hookkit.py in .claude/hooks/; UserPromptSubmit and SessionStart (startup,
clear) hooks; docs/feedback.md allowed as new.
Cost every session: 0 bytes at start when nothing is open, else ~300 bytes. Measured: not measured.

    python -B install.py <repo>          copies decide_feedback.py and hookkit.py to .claude/hooks/, wires the hooks
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "decide_feedback.py", {"UserPromptSubmit": "", "SessionStart": "startup|clear"}, "--hook")
    settings_merge.allow_new(repo, ["docs/feedback.md"], "decide.feedback")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("decide.feedback installed")

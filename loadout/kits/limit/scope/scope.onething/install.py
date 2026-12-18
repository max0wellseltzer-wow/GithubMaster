"""scope.onething: holds the one thing a build must do well and names scope creep against it.

Why: Max's notes of 2026-12-02 (the shipping video): "If whatever you're building could only do one thing really
well, what is that thing?" and "one of the biggest mistakes is building more than you need to": ship the MVP, get
feedback, then grow. A session cannot tell an MVP from its tenth feature unless the one thing is written down where
every later prompt is read against it.
What it adds: one hook script on UserPromptSubmit and SessionStart (startup, clear); state in the git folder.
Cost every session: 0 bytes at start unless a one thing is held (~100 bytes); a prompt that adds scope while one
is held gets ~300 bytes. Refuses nothing. Measured: not measured.

    python -B install.py <repo>          copies scope_onething.py and hookkit.py to .claude/hooks/, wires the hooks
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "scope_onething.py", {"UserPromptSubmit": "", "SessionStart": "startup|clear"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("scope.onething installed")

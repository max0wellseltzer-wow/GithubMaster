"""goal.drift: three commits in a row that touch nothing of the outcome get one line (goal_drift.py).

    python <GithubMaster>/loadout/kits/limit/goal/goal.drift/install.py <repo>

Why: the drift-seismograph workflow shows drift after the fact; this names it at the third commit, while it can still be turned.
Cost every session: 0 bytes at start; one PostToolUse run a shell command, which reads git only after a commit; one line a stretch.
Measured: not measured (how often a named drift is turned).
Copies the script and kits/hookkit.py to .claude/hooks/. Stacks on anything.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "goal_drift.py", {"PostToolUse": "Bash|PowerShell"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("goal.drift installed")

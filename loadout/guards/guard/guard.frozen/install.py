"""guard.frozen: while a workflow runs, the check it is judged by, its log and its sealed key are out of reach (guard_frozen.py).

    python <GithubMaster>/loadout/guards/guard/guard.frozen/install.py <repo>

Why: the commonest false done is a check edited until it passes. A workflow freezes its check by hash; this refuses the edit itself.
Cost every session: 0 bytes at start; one PreToolUse run on the tools that write or read, silent unless a workflow is running.
Measured: its selftest refuses 33 of 33 such acts and none of 23 honest ones; how often a session tries is not measured.
Copies the script and kits/hookkit.py to .claude/hooks/. Stacks on anything.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "guard_frozen.py", {"PreToolUse": "Edit|Write|MultiEdit|NotebookEdit|Bash|PowerShell|Monitor|Read|Grep"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("guard.frozen installed")

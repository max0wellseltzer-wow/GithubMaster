"""guard.grades: a session may not write a grade of its own work (guard_grades.py). Bench results.jsonl rows come
from code (benchGHM.py) or Max, never from an Edit, a Write or a shell redirect.

    python <GithubMaster>/loadout/guards/guard/guard.grades/install.py <repo>

Why: primordial soup child 13 (workshop/research/2026-12-14_primordial-soup/FASCINATIONS.md): deck's router takes
outcomes only from Max or code; nothing in GithubMaster stopped a session typing the row that grades it.
Cost every session: no bytes at start; one PreToolUse run on Edit, Write, MultiEdit, NotebookEdit and the shell tools, silent
when clean. Measured: not measured. Copies the script and kits/hookkit.py to .claude/hooks/. Stacks on anything.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "guard_grades.py", {"PreToolUse": "Edit|Write|MultiEdit|NotebookEdit|Bash|PowerShell|Monitor"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("guard.grades installed")

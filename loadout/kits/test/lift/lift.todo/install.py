"""lift.todo: blocks a Stop while the changed lines still hold a TODO comment, a bare pass body or a stub that raises NotImplementedError.

    python <GithubMaster>/loadout/kits/test/lift/lift.todo/install.py <repo>

Stop hook, once per session. Two git calls per Stop; silent when the diff is clean. Copies the script and
kits/hookkit.py to .claude/hooks/. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "lift_todo.py", {"Stop": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("lift.todo installed")

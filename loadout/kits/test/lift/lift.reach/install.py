"""lift.reach: after an edit, runs only the test files that import the edited module, and reports the result.

    python <GithubMaster>/loadout/kits/test/lift/lift.reach/install.py <repo>

PostToolUse on Edit and Write. One ast scan and, when something imports the module, one targeted pytest run per
edit. Silent when nothing imports it. Copies the script and kits/hookkit.py to .claude/hooks/. Stacks on anything.
Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "lift_reach.py", {"PostToolUse": "Edit|Write"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("lift.reach installed")

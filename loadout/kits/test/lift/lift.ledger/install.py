"""lift.ledger: logs each pytest run with its exit code; flags a final "tests pass" that the last run contradicts.

    python <GithubMaster>/loadout/kits/test/lift/lift.ledger/install.py <repo>

PostToolUse on Bash (only commands with pytest are logged) and Stop. Silent unless a mismatch shows. Copies the script
and kits/hookkit.py to .claude/hooks/. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "lift_ledger.py", {"PostToolUse": "Bash", "Stop": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("lift.ledger installed")

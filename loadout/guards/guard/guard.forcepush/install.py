"""guard.forcepush: refuses a git push that rewrites or deletes remote history on any branch (guard_forcepush.py).

    python <GithubMaster>/loadout/guards/guard/guard.forcepush/install.py <repo>

PreToolUse on Bash. Refuses a force, a +refspec, a delete or a mirror push; --force-with-lease is allowed. Copies the
script and kits/hookkit.py to .claude/hooks/. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "guard_forcepush.py", {"PreToolUse": "Bash"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("guard.forcepush installed")

"""guard.rmroot: refuses a delete that lands on the root, home, a system folder or another checkout (guard_rmroot.py).

    python <GithubMaster>/loadout/guards/guard/guard.rmroot/install.py <repo>

PreToolUse on the shell tools (Bash, PowerShell, Monitor). Asks about another file outside the checkout; silent on scratch files, caches and everything inside. Copies the script
and kits/hookkit.py to .claude/hooks/. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "guard_rmroot.py", {"PreToolUse": "Bash|PowerShell|Monitor"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("guard.rmroot installed")

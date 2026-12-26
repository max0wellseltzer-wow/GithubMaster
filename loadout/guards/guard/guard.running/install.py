"""guard.running: refuses a Bash kill, pkill, systemctl stop or crontab -r that would stop work this session did not start (guard_running.py).

    python <GithubMaster>/loadout/guards/guard/guard.running/install.py <repo>

PreToolUse on the shell tools (Bash, PowerShell, Monitor). A session may stop what it started; the owner's processes, cron jobs and other sessions' work only
after the owner has had a say. Silent otherwise. Copies the script and
kits/hookkit.py to .claude/hooks/. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "guard_running.py", {"PreToolUse": "Bash|PowerShell|Monitor"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("guard.running installed")

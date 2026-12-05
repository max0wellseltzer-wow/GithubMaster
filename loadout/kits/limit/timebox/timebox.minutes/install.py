"""Install timebox_minutes.py: `timebox: <minutes>` limits a session's time; after it, every prompt says to wrap up.

    python <GithubMaster>/loadout/kits/limit/timebox/timebox.minutes/install.py <repo>

Adds timebox_minutes.py as a UserPromptSubmit hook. Silent unless a timebox was started. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "timebox_minutes.py", {"UserPromptSubmit": ""})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("timebox.minutes installed")

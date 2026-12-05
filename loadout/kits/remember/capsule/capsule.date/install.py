"""A prompt 'capsule: <YYYY-MM-DD> <message>' leaves a note that a later session is shown on or after that date.

    python <GithubMaster>/loadout/kits/remember/capsule/capsule.date/install.py <repo>

UserPromptSubmit stores the capsule; SessionStart (startup, clear, resume) shows each due one once. Tool: capsule_date.py list. Copies the script and kits/hookkit.py to
.claude/hooks/. State lives in the git folder, never tracked. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "capsule_date.py", {"UserPromptSubmit": "", "SessionStart": "startup|clear|resume"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("capsule.date installed")

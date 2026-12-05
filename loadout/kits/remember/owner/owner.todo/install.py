"""Install the owner's to-do (owner_todo.py): what a session asks the owner to do ("👉 YOU: ...") is kept and shown again.

    python <GithubMaster>/loadout/kits/remember/owner/owner.todo/install.py <repo>

Copies owner_todo.py and kits/hookkit.py to .claude/hooks/ and adds it as a Stop, UserPromptSubmit and SessionStart
hook. Stop reads the session's last reply (the transcript's last 512 KB at most); the other two say something only
when items are open, or when the owner asks ("what do I do", "my todo") or ticks one off ("done 2"). Stacks on
anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "owner_todo.py", {"Stop": "", "UserPromptSubmit": "", "SessionStart": "startup|clear|resume"})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("owner.todo installed")

"""Install save_ladder.py: work is told, then held, at three save rungs (commit, push, merge), in any kind of workspace.

    python <GithubMaster>/loadout/kits/limit/breath/breath.ladder/install.py <repo>

Stop and UserPromptSubmit tell (commit, push, merge lines in save_ladder.py); PreToolUse (Write|Edit|MultiEdit|
NotebookEdit|Bash) refuses NEW files past a hard line. applyGHM installs it under every stack (--without breath.ladder
leaves it out). Copies the script and kits/hookkit.py to .claude/hooks/. State in the git folder. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "save_ladder.py",
                       {"Stop": "", "UserPromptSubmit": "", "PreToolUse": "Write|Edit|MultiEdit|NotebookEdit|Bash"})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("breath.ladder installed")

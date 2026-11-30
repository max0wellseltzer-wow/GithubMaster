"""Install the merge watcher (watch_merge.py): can the owner merge the PR now, answered by code from git and GitHub.

    python <GithubMaster>/loadout/kits/watch/watch/watch.merge/install.py <repo>

Copies watch_merge.py and kits/hookkit.py to .claude/hooks/ and adds it as a Stop and a UserPromptSubmit hook.
At Stop it says once per commit when all 7 checks hold; to "can I merge", "merged" or "can I close" it answers
with the checklist. It needs the `gh` CLI and a github.com origin; without them it stays silent. Never blocks.
Stacks on anything, best with owner.todo. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "watch_merge.py", {"Stop": "", "UserPromptSubmit": ""})


if __name__ == "__main__":
    install(Path(sys.argv[1]))
    print("watch.merge installed")

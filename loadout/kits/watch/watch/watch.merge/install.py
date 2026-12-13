"""The owner is told, from code, when the session's PR can be merged, and what the merge ships.

    python <GithubMaster>/loadout/kits/watch/watch/watch.merge/install.py <repo>

Copies watch_merge.py and kits/hookkit.py to .claude/hooks/ and adds it as a Stop hook (at Stop, once per HEAD,
the merge steps when all 7 checks hold) and a UserPromptSubmit hook (answers "can I merge", "merged", "can I
close"). Never blocks. Silent without `gh` or a github.com remote. Reads owner.todo's list when it is there and
needs nothing else. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "watch_merge.py", {"Stop": "", "UserPromptSubmit": ""})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("watch.merge installed")

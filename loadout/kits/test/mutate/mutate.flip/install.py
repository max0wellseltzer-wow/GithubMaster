"""Give a repo's sessions a tool that finds logic its tests do not check, by flipping operators one at a time.

    python <GithubMaster>/loadout/kits/test/mutate/mutate.flip/install.py <repo>

Copies mutate_flip.py and kits/hookkit.py to .claude/hooks/. No hook: a session runs
`python -S -B .claude/hooks/mutate_flip.py <file.py> -- <test command>` when it wants to know whether the tests
would notice a changed comparison. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "mutate_flip.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("mutate.flip installed")

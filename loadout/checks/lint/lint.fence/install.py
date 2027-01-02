"""Install lint.fence: run a linter and get its output back as fenced data, with text that reads as instructions named.

    python <GithubMaster>/loadout/checks/lint/lint.fence/install.py <repo>

Copies lint_fence.py, guard_injection.py (its signs) and kits/hookkit.py to .claude/hooks/. Adds no hook: run it as
`python -S -B .claude/hooks/lint_fence.py -- <linter command>`. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    settings_merge.place(HERE, repo, "lint_fence.py")
    settings_merge.place(settings_merge.LOADOUT / "guards" / "guard" / "guard.injection", repo, "guard_injection.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("lint.fence installed")

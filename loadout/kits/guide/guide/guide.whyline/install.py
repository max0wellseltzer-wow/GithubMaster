"""Install guide_whyline.py: a tool that says why some lines of a file exist, from git blame.

    python <GithubMaster>/loadout/kits/guide/guide/guide.whyline/install.py <repo>

Copies guide_whyline.py and kits/hookkit.py to .claude/hooks/. No hook; run it on demand. guide.why's twin for
lines instead of whole files. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "guide_whyline.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("guide.whyline installed")

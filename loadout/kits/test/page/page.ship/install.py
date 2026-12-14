"""page.ship: says whether a static site is ready to ship: placeholders, localhost, broken links, meta.

Why: Max's notes of 2026-12-02 (the shipping video): "the last part for any website is to actually put it live";
a site that works on localhost ships with links to localhost, a lorem ipsum line, and a shared link with no preview.
Those are found by the first stranger instead of before the link is sent. This finds them first, by file.
What it adds: page_ship.py, page_stranger.py (page.stranger's reader, shared) and hookkit.py in .claude/hooks/. No hook.
Cost every session: 0 bytes at start, no hooks. Measured: not measured.

    python -B install.py <repo>          copies the scripts and hookkit.py to .claude/hooks/
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(settings_merge.find_piece("page.stranger"), repo, "page_stranger.py")
    settings_merge.place(HERE, repo, "page_ship.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("page.ship installed")

"""page.cta: names each section of a page that leads nowhere near its main action.

Why: Max's notes of 2026-12-02 (the shipping video): "every single action on the site or every single visual on
the site should point people to that action you want them to take": what do I want them to do, where are the CTAs.
A long page built section by section ends with sections no one connected to the ask. This reads the page's
sections and names the dead ends and an in-page button whose target does not exist.
What it adds: page_cta.py, page_stranger.py (page.stranger's reader, shared) and hookkit.py in .claude/hooks/. No hook.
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
    settings_merge.place(HERE, repo, "page_cta.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("page.cta installed")

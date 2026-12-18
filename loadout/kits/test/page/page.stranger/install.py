"""page.stranger: reads a page the way a stranger does: headline, first screen, actions, proof, alt text.

Why: Max's notes of 2026-12-02 (the shipping video): "go through this like a real person would. Pretend you know
nothing about this product": is the headline clear, what do I look at first, what action do I take. A session that
built the page cannot unknow it; a parser can only read what is there. This prints the first screen as a visitor
reads it and fails the questions the page leaves a stranger unable to answer.
What it adds: page_stranger.py and hookkit.py in .claude/hooks/. No hook: run on demand, or by a check.
Cost every session: 0 bytes at start, no hooks. Measured: not measured.

    python -B install.py <repo>          copies page_stranger.py and hookkit.py to .claude/hooks/
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "page_stranger.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("page.stranger installed")

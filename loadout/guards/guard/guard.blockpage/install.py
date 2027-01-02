"""guard.blockpage: notes in one line when a fetched result is a bot wall, a block page or an empty shell, not the page.

    python <GithubMaster>/loadout/guards/guard/guard.blockpage/install.py <repo>

PostToolUse on every tool (it reads only WebFetch, browser and crawl tools, and curl or wget commands). Never refuses.
Copies guard_blockpage.py and kits/hookkit.py to .claude/hooks/. Stacks on anything. Safe to run again.
Why: crawl4ai's block detector (2027-01-01): a wall answers with text, and a session reports its words as the page's.
Cost every session: 0 bytes at start; one python -S run per tool call; one line when it speaks.
Measured: `guard_blockpage.py --scan .` on this repo (2027-01-01) takes 1 file for a block page,
apps/workbench/page/index.html, which is a script shell.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "guard_blockpage.py", {"PostToolUse": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("guard.blockpage installed")

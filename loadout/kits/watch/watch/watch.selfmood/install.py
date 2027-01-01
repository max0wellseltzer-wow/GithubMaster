"""A session whose last replies keep apologizing or agreeing is sent back once to change approach instead.

    python <GithubMaster>/loadout/kits/watch/watch/watch.selfmood/install.py <repo>
    python install.py --selftest

Copies watch_selfmood.py and kits/hookkit.py to .claude/hooks/ and adds it as a Stop hook. watch.mood's other
side: that one reads the owner, this one the session. No tokens unless it blocks, and then once. Safe to run again.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if p.name == "loadout")))
from plain_install import installer  # noqa: E402

install = installer(__file__, "watch_selfmood.py", {"Stop": ""})


def selftest() -> int:
    return install.selftest()


if __name__ == "__main__":
    install.main(__doc__)

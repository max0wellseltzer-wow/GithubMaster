"""Install recent_files.py: a new session is shown the files touched last, and how long ago.

    python <GithubMaster>/loadout/kits/find/recent/recent.files/install.py <repo>
    python install.py --selftest

Copies recent_files.py and kits/hookkit.py to .claude/hooks/ and adds it as a SessionStart hook (startup, clear).
One short block, no tokens beyond it. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if p.name == "loadout")))
from plain_install import installer  # noqa: E402

install = installer(__file__, "recent_files.py", {"SessionStart": "startup|clear"})


def selftest() -> int:
    return install.selftest()


if __name__ == "__main__":
    install.main(__doc__)

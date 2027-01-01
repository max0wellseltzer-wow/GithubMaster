"""A new session is told which commits arrived since the last session in this checkout ended, and their files.

    python <GithubMaster>/loadout/kits/watch/watch/watch.since/install.py <repo>
    python install.py --selftest

Copies watch_since.py and kits/hookkit.py to .claude/hooks/ and adds it as a Stop hook (remembers HEAD) and a
SessionStart hook (names what came since, once). No tokens unless something arrived. Stacks on anything.
Safe to run again.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if p.name == "loadout")))
from plain_install import installer  # noqa: E402

install = installer(__file__, "watch_since.py", {"Stop": "", "SessionStart": "startup|resume|clear"})


def selftest() -> int:
    return install.selftest()


if __name__ == "__main__":
    install.main(__doc__)

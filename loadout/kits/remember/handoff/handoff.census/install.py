"""handoff.census: counts the paths and sha tokens a handoff names, and says which are missing on disk (card 241).

    python -B <GithubMaster>/loadout/kits/remember/handoff/handoff.census/install.py <repo>

Copies handoff_census.py and hookkit.py to .claude/hooks/ and adds one Stop hook. The script's own --selftest is the
proof. Silent unless a HANDOFF.md written in the last 15 minutes names something that is no longer there.
Safe to run again.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if p.name == "loadout")))
from plain_install import installer  # noqa: E402

install = installer(__file__, "handoff_census.py", {"Stop": ""}, "--hook")


def selftest() -> int:
    return install.selftest()


if __name__ == "__main__":
    install.main(__doc__)

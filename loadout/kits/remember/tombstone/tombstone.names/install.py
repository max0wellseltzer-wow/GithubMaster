"""Warns, without refusing, when a Write recreates a file that git history shows was deleted.

    python <GithubMaster>/loadout/kits/remember/tombstone/tombstone.names/install.py <repo>
    python install.py --selftest

PreToolUse Write adds context, once per path per session. Tool: tombstone_names.py lists the newest 20 deleted files. Copies the script and kits/hookkit.py to
.claude/hooks/. State lives in the git folder, never tracked. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if p.name == "loadout")))
from plain_install import installer  # noqa: E402

install = installer(__file__, "tombstone_names.py", {"PreToolUse": "Write"}, "--hook")


def selftest() -> int:
    return install.selftest()


if __name__ == "__main__":
    install.main(__doc__)

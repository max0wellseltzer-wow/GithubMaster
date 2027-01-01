"""A prompt 'capsule: <YYYY-MM-DD> <message>' leaves a note that a later session is shown on or after that date.

    python <GithubMaster>/loadout/kits/remember/capsule/capsule.date/install.py <repo>
    python install.py --selftest

UserPromptSubmit stores the capsule; SessionStart (startup, clear, resume) shows each due one once. Tool: capsule_date.py list. Copies the script and kits/hookkit.py to
.claude/hooks/. State lives in the git folder, never tracked. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if p.name == "loadout")))
from plain_install import installer  # noqa: E402

install = installer(
    __file__, "capsule_date.py", {"UserPromptSubmit": "", "SessionStart": "startup|clear|resume"}, "--hook")


def selftest() -> int:
    return install.selftest()


if __name__ == "__main__":
    install.main(__doc__)

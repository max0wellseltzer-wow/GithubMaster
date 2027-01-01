"""The fractal memory: the owner's rulings in chat kept at four sizes, said again at spaced turns, given back whole
after a compaction. See fractal_memory.py for the rules.

    python <GithubMaster>/loadout/kits/remember/memory/memory.fractal/install.py <repo>
    python install.py --selftest

UserPromptSubmit stores and says what is due; SessionStart (compact) gives back every live fact. Copies the
script and kits/hookkit.py to .claude/hooks/. State lives in the git folder, never tracked. Stacks on anything.
Safe to run again.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if p.name == "loadout")))
from plain_install import installer  # noqa: E402

install = installer(
    __file__, "fractal_memory.py", {"UserPromptSubmit": "", "SessionStart": "compact"}, "--hook")


def selftest() -> int:
    return install.selftest()


if __name__ == "__main__":
    install.main(__doc__)

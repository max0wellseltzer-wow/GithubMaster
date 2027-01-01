"""obsidian.inbox: At session start, name each vault note the owner changed since the last session ended, and the code it points to, found through graphify's graph.

Why: Max, 2026-12-10: "combo obsidian with graphify and are own proprietary programming". A note the owner wrote
in Obsidian reached a session only if it went looking, so sessions asked him again what a note already said (his
rule of 2026-12-05 counts re-explaining as waste). Now the notes he changed come first, with the code they name.
Cost every session: one walk of the repo's Markdown files at start (no model call), and a few `graphify def` lookups
only when a note changed; nothing is read at start when nothing changed. Stop writes one small file and says nothing.
Measured: not measured.
The hook itself is obsidian_inbox.py beside this file, built on loadout/kits/hookkit.py; its selftest is the proof.

    python -B install.py <repo>          copies obsidian_inbox.py and hookkit.py to .claude/hooks/, wires the hooks
"""

import sys
from pathlib import Path

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if p.name == "loadout")))
from plain_install import installer  # noqa: E402

install = installer(__file__, "obsidian_inbox.py", {'SessionStart': 'startup', 'Stop': ''}, "--hook")


def selftest() -> int:
    return install.selftest()


if __name__ == "__main__":
    install.main(__doc__)

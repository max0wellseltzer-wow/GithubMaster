"""switchboard.base: every hook of a workspace behind one dispatcher per event, each a slot with a switch.

    python -B install.py <repo>

Copies switchboard.py and kits/hookkit.py and kits/ears.py to .claude/hooks/, then moves every plain hook in .claude/settings.json
into .claude/switchboard.json (async hooks stay where they are). Each hook still runs the command it had; from then
on `ghm context` turns any of them on, quiet or off, caps what it adds, and sets an event's budget. Installers run
afterwards still stack: settings_merge moves the hook they write onto the switchboard. Safe to run again (it picks up
hooks added since). `python -B switchboard.py release <repo>` puts every hook back. Proof: switchboard.py --selftest.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo)
    settings_merge.place(HERE, repo, "switchboard.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py", "ears.py")
    board = settings_merge.piece(HERE / "switchboard.py").adopt(Path(repo).resolve())
    print(f"switchboard.base installed: {len(board['slots'])} slots")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))

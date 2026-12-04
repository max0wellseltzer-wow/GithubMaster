"""The state packet: where the work stands, written by code at every reply's end, given back after a /clear.

    python <GithubMaster>/loadout/kits/remember/packet/packet.state/install.py <repo>

Copies state_packet.py to .claude/hooks/ and adds it as a Stop hook (writes the packet into the git folder) and a
SessionStart hook: it gives back the packet and the handoff note's resume sections after /clear, a compaction, or at
a fresh start with a note under a week old (the note named in <git dir>/ghm-handoff-pointer.json first). No model
writes the packet. One git call set at each reply's end; under 2 KB into the context, only when it is given.
Needs a git repo; outside one it does nothing. Stacks on anything, compact.base included. Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/state_packet.py"'


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    dest = repo / ".claude" / "hooks" / "state_packet.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "state_packet.py", dest)
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")   # its shell-write reader
    hook = [{"type": "command", "command": HOOK}]
    settings_merge.merge(repo, {"Stop": [{"hooks": hook}], "SessionStart": [{"hooks": hook}]})


if __name__ == "__main__":
    install(Path(sys.argv[1]))
    print("packet.state installed")

"""Have a session write its handoff before the prompt cache is lost, and at the size where it would be compacted.

    python <GithubMaster>/loadout/kits/limit/cache/cache.handoff/install.py <repo> [--handoffs <folder>]

Copies idle_handoff.py to .claude/hooks/ and adds it to Stop twice: once to run at once (the size check) and once
as an async hook that may wake the idle session (the 50-minute timer). Its docstring says when it speaks, what it
asks for and what was measured. --handoffs names the folder the handoffs go to, such as a folder of an Obsidian
vault; without it the hook uses the repo's own handoff folder. It adds no tokens until it speaks; each stop starts
one small process that sleeps. Seen live 2026-11-24, both: the size check held a headless session's stop and the
note came back whole; and with the timer set to 2 minutes, an interactive session Max started was woken 2 minutes
2 seconds after it stopped and finished its note 74 seconds later (4,877 bytes, no section empty). The 50 minutes
themselves have not been waited out. The timer's own time limit is an hour (settings_merge.LONGER). Stacks on
anything; with packet.state the next session is given the handoff's path after /clear. Safe to run again.
Measured (ticket 22 wave 9, idlebig: sonnet, a 65-minute pause at 110k-126k, 3 v 3, 12/12): handoff -30% against
going on in the same session. Under its floor (idle, ~25k) a forced handoff cost +74%. In lean-long and lean-short.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/idle_handoff.py"'


def install(repo: Path, handoffs: str = "") -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "idle_handoff.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "idle_handoff.py", dest)
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")   # its shell-write reader
    settings_merge.merge(repo, {"Stop": [{"hooks": [
        {"type": "command", "command": HOOK},
        {"type": "command", "command": HOOK + " --wait", "async": True, "asyncRewake": True}]}]})   # an hour: settings_merge.LONGER
    if handoffs:
        settings_merge.env(repo, {"GHM_HANDOFF_DIR": Path(handoffs).as_posix()}, replace=True)


if __name__ == "__main__":
    args = sys.argv[1:]
    where = args[args.index("--handoffs") + 1] if "--handoffs" in args else ""
    install(Path(args[0]), where)
    print("cache.handoff installed")

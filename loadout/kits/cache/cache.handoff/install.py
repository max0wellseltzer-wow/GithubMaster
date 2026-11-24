"""Have a session write its handoff before the prompt cache is lost, and at the size where it would be compacted.

    python <GithubMaster>/loadout/kits/cache/cache.handoff/install.py <repo> [--handoffs <folder>]

Copies idle_handoff.py to .claude/hooks/ and adds it to Stop twice: once to run at once (the size check) and once
as an async hook that may wake the idle session (the 50-minute timer). Its docstring says when it speaks, what it
asks for and what was measured. --handoffs names the folder the handoffs go to, such as a folder of an Obsidian
vault; without it the hook uses the repo's own handoff folder. It adds no tokens until it speaks; each stop starts
one small process that sleeps. Seen live 2026-11-24: the size check, in a headless session. The idle timer rests
on `asyncRewake` as the hooks page describes it and has not been seen to wake a session yet. Stacks on anything;
with layout.project the next session is shown the handoff it wrote. Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/idle_handoff.py"'


def install(repo: Path, handoffs: str = "") -> None:
    repo = Path(repo).resolve()
    dest = repo / ".claude" / "hooks" / "idle_handoff.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "idle_handoff.py", dest)
    settings_merge.merge(repo, {"Stop": [{"hooks": [
        {"type": "command", "command": HOOK},
        {"type": "command", "command": HOOK + " --wait", "async": True, "asyncRewake": True, "timeout": 3600}]}]})
    if handoffs:
        settings_merge.env(repo, {"GHM_HANDOFF_DIR": Path(handoffs).as_posix()}, replace=True)


if __name__ == "__main__":
    args = sys.argv[1:]
    where = args[args.index("--handoffs") + 1] if "--handoffs" in args else ""
    install(Path(args[0]), where)
    print("cache.handoff installed")

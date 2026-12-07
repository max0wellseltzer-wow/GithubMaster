"""The state packet: where the work stands, written by code at every reply's end, given back after a /clear.

    python <GithubMaster>/loadout/kits/remember/packet/packet.state/install.py <repo>

Copies state_packet.py to .claude/hooks/ and adds it as a Stop hook (writes the packet into the git folder) and a
SessionStart hook (gives it back after /clear or compaction, or at a fresh start while work is uncommitted). No model
writes or reads a handoff. One git call set at each reply's end; under 2 KB into the context, only when it is given.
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
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "state_packet.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "state_packet.py", dest)
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")   # its shell-write reader
    hook = [{"type": "command", "command": HOOK}]
    settings_merge.merge(repo, {"Stop": [{"hooks": hook}], "SessionStart": [{"hooks": hook}]})


def selftest() -> int:
    import tempfile
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp).resolve()
        install(repo)
        hooks = repo / ".claude" / "hooks"
        bad = [] if (hooks / "state_packet.py").read_bytes() == (HERE / "state_packet.py").read_bytes() else ["state_packet.py was not copied to .claude/hooks/"]
        bad += [] if (hooks / "hookkit.py").is_file() else ["hookkit.py was not placed beside it"]
    print("\n".join("  " + line for line in bad) + ("\n" if bad else "") + "PACKET INSTALL " + ("FAILED" if bad else "OK"))
    return 1 if bad else 0


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("packet.state installed")

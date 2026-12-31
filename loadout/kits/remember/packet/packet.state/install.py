"""The state packet: where the work stands, written by code at every reply's end, given back after a /clear.

    python <GithubMaster>/loadout/kits/remember/packet/packet.state/install.py <repo>
    python install.py --selftest

Copies state_packet.py to .claude/hooks/ and adds it as a Stop and SessionEnd hook (writes the packet into the git folder) and a
SessionStart hook (gives it back after /clear or compaction, or at a fresh start while work is uncommitted). No model
writes or reads a handoff. One git call set at each reply's end; at most 8,000 characters into the context, only when it is given.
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
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "handoff_dirs.py")   # the one list of handoff folders
    hook = [{"type": "command", "command": HOOK}]
    settings_merge.merge(repo, {event: [{"hooks": hook}] for event in ("Stop", "SessionEnd", "SessionStart")})


def selftest() -> int:
    import json
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ['handoff_dirs.py', 'hookkit.py', 'state_packet.py']
        assert (hooks / 'state_packet.py').read_bytes() == (HERE / 'state_packet.py').read_bytes()
        settings = (repo / ".claude" / "settings.json").read_text()
        wired = json.loads(settings)["hooks"]
        assert sorted(wired) == ['SessionEnd', 'SessionStart', 'Stop'], sorted(wired)
        for event, groups in wired.items():
            cmds = [h["command"] for g in groups for h in g["hooks"]]
            assert len([c for c in cmds if 'state_packet.py' in c]) == 1, (event, cmds)
        install(repo)                                          # again: same files, same settings, no second hook
        assert (repo / ".claude" / "settings.json").read_text() == settings
        assert sorted(p.name for p in hooks.iterdir()) == ['handoff_dirs.py', 'hookkit.py', 'state_packet.py']
        ghost = repo / "ghost"                                 # no folder: refused, nothing made
        try:
            install(ghost)
        except SystemExit as e:
            assert str(e).startswith("REFUSED"), e
        else:
            raise AssertionError("a path that is no folder was accepted")
        assert not ghost.exists() and sorted(p.name for p in repo.iterdir()) == [".claude"]
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("packet.state installed")

"""End every session with a ready-to-resume note, written by a hook, and show it to the next session once.

    python <GithubMaster>/loadout/kits/remember/shutdown/shutdown.stub/install.py <repo>
    python install.py --selftest

Deep Work's shutdown ritual, kept on by a hook instead of by anyone's memory. At SessionEnd (which /clear also
fires) and before a compaction it writes a stub of facts: the goal, the commits made, the files left
uncommitted, and the session's own last words on what is open. The next session that starts fresh or after
/clear is shown it once; what a last reply listed as still open is said again at each fresh start until
`shutdown_stub.py done ID` closes it (6 showings or 14 days at most). The stubs live in the checkout's git folder, so
they are never committed, never a stray, and each worktree keeps its own. What it writes and when: shutdown_stub.py's
docstring. Carries the goal when kits/limit/goal/goal.line is installed and does without when it is not. Stacks on
anything. Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/shutdown_stub.py"'


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "shutdown_stub.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "shutdown_stub.py", dest)
    settings_merge.place(G / "kits", repo, "handoff_dirs.py")   # the one list of handoff folders
    settings_merge.merge(repo, {
        "SessionEnd": [{"hooks": [{"type": "command", "command": HOOK + " --end"}]}],
        "PreCompact": [{"hooks": [{"type": "command", "command": HOOK + " --end"}]}],
        "SessionStart": [{"hooks": [{"type": "command", "command": HOOK + " --start"}]}],
    })


def selftest() -> int:
    import json
    import tempfile
    scripts = [(HERE, "shutdown_stub.py"), (G / "kits", "handoff_dirs.py")]
    names = sorted(n for _, n in scripts)
    with tempfile.TemporaryDirectory() as t:
        ghost = Path(t) / "ghost"
        try:
            install(ghost)
            raise AssertionError("a path that is no folder was not refused")
        except SystemExit as e:
            assert str(e).startswith("REFUSED"), e
        assert not ghost.exists() and not any(Path(t).iterdir()), "a refused install made something"
        repo = Path(t) / "repo"
        repo.mkdir()
        for _ in range(2):                                   # the second run must change nothing
            install(repo)
            claude = repo / ".claude"
            assert sorted(p.name for p in (claude / "hooks").iterdir()) == names, list((claude / "hooks").iterdir())
            for src, n in scripts:
                assert (claude / "hooks" / n).read_bytes() == (src / n).read_bytes(), n
            hooks = json.loads((claude / "settings.json").read_text(encoding="utf-8"))["hooks"]
            assert {k: len(v) for k, v in hooks.items()} == {"SessionEnd": 1, "PreCompact": 1, "SessionStart": 1}, hooks
            assert all("shutdown_stub.py" in h["command"] for v in hooks.values() for g in v for h in g["hooks"]), hooks
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("shutdown.stub installed")

"""Facts a session states are kept only while the files still show them, handed to later sessions.

    python <GithubMaster>/loadout/kits/remember/memory/memory.proved/install.py <repo>
    python install.py --selftest

Copies proved.py to .claude/hooks/ as a SessionStart hook (re-checks every kept fact and hands over those that hold,
under 1 KB) and a Stop hook (keeps the reply's FACT lines whose check holds). It runs no command from a reply. Beside it
go memory.py and secrets.write's detector, read only for the secret check (memory.py is not wired: that is
memory.base). Stacks on anything. Its selftest runs first and a failing hook is not installed. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path[:0] = [str(G), str(HERE)]
import settings_merge  # noqa: E402
import proved  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/proved.py"'
FILES = ["hookkit.py", "memory.py", "proved.py", "secrets_write.py"]


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    if proved.selftest():                                    # a hook that fails its own test is never installed
        raise SystemExit("memory.proved: its selftest failed; nothing installed")
    for piece, name in ((HERE, "proved.py"), (HERE.parent / "memory.base", "memory.py"),
                        (G / "guards" / "secrets" / "secrets.write", "secrets_write.py"), (G / "kits", "hookkit.py")):
        settings_merge.place(piece, repo, name)
    if (repo / "memory").is_dir():
        settings_merge.allow_new(repo, ["memory/*"], "memory.proved")
    hook = [{"type": "command", "command": HOOK}]
    settings_merge.merge(repo, {"SessionStart": [{"hooks": hook}], "Stop": [{"hooks": hook}]})


def selftest() -> int:
    import json
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "repo"
        (repo / "memory").mkdir(parents=True)
        (repo / "a.py").write_text("LIMIT = 7\n", encoding="utf-8")
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == FILES, list(hooks.iterdir())
        settings = (repo / ".claude" / "settings.json").read_text(encoding="utf-8")
        assert sorted(json.loads(settings)["hooks"]) == ["SessionStart", "Stop"]
        install(repo)                                          # again: no second hook
        assert (repo / ".claude" / "settings.json").read_text(encoding="utf-8") == settings

        def run(event):                                        # the installed copy, as Claude Code runs it
            got = subprocess.run([sys.executable, "-S", "-B", str(hooks / "proved.py")], input=json.dumps(event),
                                 cwd=repo, capture_output=True, text=True, timeout=60)
            assert got.returncode == 0 and not got.stderr, got
            return got.stdout
        assert run({"hook_event_name": "Stop", "last_assistant_message": "FACT: the limit is 7 | a.py has `LIMIT = 7`"}) == ""
        assert "the limit is 7" in run({"hook_event_name": "SessionStart"})
        ghost = repo / "ghost"
        try:
            install(ghost)
        except SystemExit as stop:
            assert str(stop).startswith("REFUSED"), stop
        else:
            raise AssertionError("a path that is no folder was accepted")
        assert not ghost.exists()
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("memory.proved installed")

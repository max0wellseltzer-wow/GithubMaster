"""Count every Read of a memory note, so the notes nobody reads can be found and let go.

    python <GithubMaster>/loadout/kits/remember/memory/memory.decay/install.py <repo>
    python install.py --selftest

Copies memory_decay.py to .claude/hooks/ and adds one PostToolUse hook on Read. The counts go to
.claude/memory-reads.json; `python .claude/hooks/memory_decay.py cold` lists the cold notes. It moves and deletes
nothing. No tokens at any time; one hook process after every Read. Stacks on memory.base, memory.tiers and
recall.focus (their docstrings say what each loads). Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/memory_decay.py"'


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "memory_decay.py")
    settings_merge.merge(Path(repo).resolve(), {
        "PostToolUse": [{"matcher": "Read", "hooks": [{"type": "command", "command": HOOK}]}],
    })



def selftest() -> int:
    import json
    import runpy
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t) / "repo"
        repo.mkdir()
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ['memory_decay.py'], list(hooks.iterdir())
        assert (hooks / "memory_decay.py").read_bytes() == (HERE / "memory_decay.py").read_bytes()
        cfg = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
        assert sorted(cfg["hooks"]) == ['PostToolUse'], cfg["hooks"]
        assert all("memory_decay.py" in json.dumps(cfg["hooks"][e]) for e in cfg["hooks"]), cfg["hooks"]
        snap = {p: p.read_bytes() for p in repo.rglob("*") if p.is_file()}
        install(repo)                                   # safe to run again: nothing changes
        assert {p: p.read_bytes() for p in repo.rglob("*") if p.is_file()} == snap
        ghost = repo / "ghost"
        try:
            install(ghost)
        except SystemExit as stop:
            assert str(stop).startswith("REFUSED"), stop
        else:
            raise AssertionError("a path that is no folder was not refused")
        assert not ghost.exists()
    print("selftest ok")
    return 0

if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("memory.decay installed")

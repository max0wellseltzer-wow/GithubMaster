"""Before a compaction, name the tool outputs nothing later referred to, so the summary leaves them out.

    python <GithubMaster>/loadout/kits/remember/compact/compact.drop/install.py <repo>
    python install.py --selftest

Copies compact_drop.py to .claude/hooks/ and adds one PreCompact hook. It reads the session's transcript and prints
instructions for the summary; it never changes the transcript. Cost: nothing but at a compaction. Stacks on
compact.base and compact.indra (what to keep; this says what to drop). Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/compact_drop.py"'


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "compact_drop.py")
    settings_merge.merge(Path(repo).resolve(), {"PreCompact": [{"hooks": [{"type": "command", "command": HOOK}]}]})



def selftest() -> int:
    import json
    import runpy
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t) / "repo"
        repo.mkdir()
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ['compact_drop.py'], list(hooks.iterdir())
        assert (hooks / "compact_drop.py").read_bytes() == (HERE / "compact_drop.py").read_bytes()
        cfg = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
        assert sorted(cfg["hooks"]) == ['PreCompact'], cfg["hooks"]
        assert all("compact_drop.py" in json.dumps(cfg["hooks"][e]) for e in cfg["hooks"]), cfg["hooks"]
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
    print("compact.drop installed")

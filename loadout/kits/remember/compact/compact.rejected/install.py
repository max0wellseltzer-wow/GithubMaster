"""The counterfactual ledger: approaches turned down, kept through compaction and /clear so they are not weighed again.

    python <GithubMaster>/loadout/kits/remember/compact/compact.rejected/install.py <repo>
    python install.py --selftest

Copies rejected.py to .claude/hooks/ and adds it as a SessionStart and a PreCompact hook. The ledger is
.claude/state/rejected.jsonl in the repo. Cost every session: one line at start (about 50 tokens); after a compaction
the last day's refusals. Stacks on compact.base, compact.drop and goal.line. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/rejected.py"'


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "rejected.py")
    hook = [{"type": "command", "command": HOOK}]
    settings_merge.merge(Path(repo).resolve(), {"SessionStart": [{"hooks": hook}], "PreCompact": [{"hooks": hook}]})



def selftest() -> int:
    import json
    import runpy
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t) / "repo"
        repo.mkdir()
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ['rejected.py'], list(hooks.iterdir())
        assert (hooks / "rejected.py").read_bytes() == (HERE / "rejected.py").read_bytes()
        cfg = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
        assert sorted(cfg["hooks"]) == ['PreCompact', 'SessionStart'], cfg["hooks"]
        assert all("rejected.py" in json.dumps(cfg["hooks"][e]) for e in cfg["hooks"]), cfg["hooks"]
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
    print("compact.rejected installed")

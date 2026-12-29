"""Install the work-in-progress cap (wip_cap.py): too many uncommitted files, no new file is touched.

    python <GithubMaster>/loadout/kits/limit/wip/wip.cap/install.py <repo>
    python install.py --selftest

Copies wip_cap.py and kits/hookkit.py to .claude/hooks/ and adds it as a PreToolUse hook on Write, Edit and
MultiEdit and NotebookEdit. One git status per edit; no tokens unless it refuses. GHM_WIP in the environment sets the cap (12).
Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "wip_cap.py", {"PreToolUse": "Write|Edit|MultiEdit|NotebookEdit"})



def selftest() -> int:
    import json
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t) / "repo"
        repo.mkdir()
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ['hookkit.py', 'wip_cap.py'], list(hooks.iterdir())
        assert (hooks / "wip_cap.py").read_bytes() == (HERE / "wip_cap.py").read_bytes()
        cfg = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
        assert sorted(cfg["hooks"]) == ['PreToolUse'], cfg["hooks"]
        assert all("wip_cap.py" in json.dumps(cfg["hooks"][e]) for e in cfg["hooks"]), cfg["hooks"]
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
    print("wip.cap installed")

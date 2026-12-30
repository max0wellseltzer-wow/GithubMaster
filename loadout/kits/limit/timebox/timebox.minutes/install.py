"""Install timebox_minutes.py: `timebox: <minutes>` limits a session's time; after it, Claude is told to wrap up.

    python <GithubMaster>/loadout/kits/limit/timebox/timebox.minutes/install.py <repo>
    python install.py --selftest

Adds timebox_minutes.py as a UserPromptSubmit and a PostToolUse hook (a session that works alone hears it too: one
small file read a tool call). Silent unless a timebox was started. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "timebox_minutes.py", {"UserPromptSubmit": "", "PostToolUse": ""})



def selftest() -> int:
    import json
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t) / "repo"
        repo.mkdir()
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ['hookkit.py', 'timebox_minutes.py'], list(hooks.iterdir())
        assert (hooks / "timebox_minutes.py").read_bytes() == (HERE / "timebox_minutes.py").read_bytes()
        cfg = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
        assert sorted(cfg["hooks"]) == ['PostToolUse', 'UserPromptSubmit'], cfg["hooks"]
        assert all("timebox_minutes.py" in json.dumps(cfg["hooks"][e]) for e in cfg["hooks"]), cfg["hooks"]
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
    print("timebox.minutes installed")

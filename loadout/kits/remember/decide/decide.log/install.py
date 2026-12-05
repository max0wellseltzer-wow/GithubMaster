"""A prompt 'decide: <text>' appends a dated line to docs/decisions.md; new sessions are shown the last five.

    python <GithubMaster>/loadout/kits/remember/decide/decide.log/install.py <repo>
    python install.py --selftest

UserPromptSubmit writes the line; SessionStart (startup, clear) shows five. Registers docs/decisions.md as an allowed new file. Copies the script and kits/hookkit.py to
.claude/hooks/. State lives in the git folder, never tracked. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "decide_log.py", {"UserPromptSubmit": "", "SessionStart": "startup|clear"}, "--hook")
    settings_merge.allow_new(repo, ["docs/decisions.md"], "decide.log")



def selftest() -> int:
    import json
    import runpy
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t) / "repo"
        repo.mkdir()
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ['decide_log.py', 'hookkit.py'], list(hooks.iterdir())
        assert (hooks / "decide_log.py").read_bytes() == (HERE / "decide_log.py").read_bytes()
        cfg = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
        assert sorted(cfg["hooks"]) == ['SessionStart', 'UserPromptSubmit'], cfg["hooks"]
        assert all("decide_log.py" in json.dumps(cfg["hooks"][e]) for e in cfg["hooks"]), cfg["hooks"]
        assert "docs/decisions.md" in (repo / "config" / "allowed-new.txt").read_text(encoding="utf-8")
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
    print("decide.log installed")

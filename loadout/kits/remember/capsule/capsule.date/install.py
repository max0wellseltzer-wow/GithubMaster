"""A prompt 'capsule: <YYYY-MM-DD> <message>' leaves a note that a later session is shown on or after that date.

    python <GithubMaster>/loadout/kits/remember/capsule/capsule.date/install.py <repo>
    python install.py --selftest

UserPromptSubmit stores the capsule; SessionStart (startup, clear, resume) shows each due one once. Tool: capsule_date.py list. Copies the script and kits/hookkit.py to
.claude/hooks/. State lives in the git folder, never tracked. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "capsule_date.py", {"UserPromptSubmit": "", "SessionStart": "startup|clear|resume"}, "--hook")



def selftest() -> int:
    import json
    import runpy
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t) / "repo"
        repo.mkdir()
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ['capsule_date.py', 'hookkit.py'], list(hooks.iterdir())
        assert (hooks / "capsule_date.py").read_bytes() == (HERE / "capsule_date.py").read_bytes()
        cfg = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
        assert sorted(cfg["hooks"]) == ['SessionStart', 'UserPromptSubmit'], cfg["hooks"]
        assert all("capsule_date.py" in json.dumps(cfg["hooks"][e]) for e in cfg["hooks"]), cfg["hooks"]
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
    print("capsule.date installed")

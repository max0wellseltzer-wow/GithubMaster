"""Install the stray-file check (stray_check.py): no new file outside the layout when a session ends.

    python <GithubMaster>/loadout/checks/sweep/sweep.project/install.py <repo>
    python install.py --selftest

Needs layout.project installed first: the sweep is its guard's, and without it would sweep nothing.
Adds one line to config/checks.txt (and the gate, if it is not there). Safe to run again.

On a workspace set up before checks were a kind, it retires the old Stop hook (stop_check.py): the
commands that file carried move to config/checks.txt, then the file and its hook are removed.
"""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
import settings_merge  # noqa: E402

OLD = ".claude/hooks/stop_check.py"


def install(repo: Path) -> None:
    if not Path(repo).is_dir():
        raise SystemExit(f"REFUSED: {repo} is not a folder. Nothing was written.")
    repo = Path(repo).resolve()
    gate = settings_merge.piece(HERE.parents[1] / "gate" / "gate.base" / "install.py")
    gate.add(repo, HERE / "stray_check.py", "sweep.project", needs=("session_guard.py", "layout.project"))
    if (repo / OLD).is_file():
        line = re.search(r"^CHECKS: list\[str\] = (\[.*\])", (repo / OLD).read_text(encoding="utf-8"), re.M)
        gate.install(repo, json.loads(line.group(1)) if line else [], by="sweep.project, carried from stop_check.py")
        (repo / OLD).unlink()
        settings_merge.unhook(repo, "stop_check.py")


def selftest() -> int:
    import tempfile

    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        (repo / ".claude" / "hooks").mkdir(parents=True)
        (repo / ".claude" / "hooks" / "session_guard.py").write_text("x", encoding="utf-8")   # its need, from layout.project
        install(repo)
        found = lambda: sorted(p.relative_to(repo).as_posix() for p in repo.rglob("*") if p.is_file())
        assert found() == ['.claude/hooks/check_gate.py', '.claude/hooks/session_guard.py', '.claude/hooks/stray_check.py', '.claude/settings.json', 'config/checks.txt', 'config/do-not-edit.txt'], found()
        checks = (repo / "config" / "checks.txt").read_text(encoding="utf-8")
        assert "stray_check.py" in checks, checks
        before = checks, (repo / ".claude" / "settings.json").read_text(encoding="utf-8")
        install(repo)                                                       # again: the same, not doubled
        assert found() == ['.claude/hooks/check_gate.py', '.claude/hooks/session_guard.py', '.claude/hooks/stray_check.py', '.claude/settings.json', 'config/checks.txt', 'config/do-not-edit.txt']
        assert ((repo / "config" / "checks.txt").read_text(encoding="utf-8"), (repo / ".claude" / "settings.json").read_text(encoding="utf-8")) == before
        try:
            install(repo / "ghost")
        except SystemExit as e:
            assert str(e).startswith("REFUSED"), e
        else:
            raise AssertionError("a path that is no folder was not refused")
        assert not (repo / "ghost").exists()
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("sweep.project installed")

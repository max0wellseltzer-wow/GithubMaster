"""Install the conflict-marker check (conflict_markers.py): no merge-conflict marker left in a tracked file.

    python <GithubMaster>/loadout/checks/conflict/conflict.markers/install.py <repo>
    python install.py --selftest

Copies conflict_markers.py and kits/hookkit.py to .claude/hooks/ and adds one line to config/checks.txt (and
the gate, if it is not there). Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    settings_merge.place(HERE, repo, "conflict_markers.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")
    settings_merge.check(repo, ["python -S -B .claude/hooks/conflict_markers.py"], "conflict.markers")


def selftest() -> int:
    import tempfile

    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        install(repo)
        found = lambda: sorted(p.relative_to(repo).as_posix() for p in repo.rglob("*") if p.is_file())
        assert found() == ['.claude/hooks/conflict_markers.py', '.claude/hooks/hookkit.py', '.claude/settings.json', 'config/checks.txt', 'config/do-not-edit.txt'], found()
        checks = (repo / "config" / "checks.txt").read_text(encoding="utf-8")
        assert "python -S -B .claude/hooks/conflict_markers.py" in checks, checks
        before = checks, (repo / ".claude" / "settings.json").read_text(encoding="utf-8")
        install(repo)                                                       # again: the same, not doubled
        assert found() == ['.claude/hooks/conflict_markers.py', '.claude/hooks/hookkit.py', '.claude/settings.json', 'config/checks.txt', 'config/do-not-edit.txt']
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
    print("conflict.markers installed")

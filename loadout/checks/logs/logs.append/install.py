"""Install the append-only check (append_check.py): a listed file never loses a line it had at HEAD.

    python <GithubMaster>/loadout/checks/logs/logs.append/install.py <repo> PATH...
    python install.py --selftest

Copies append_check.py and kits/hookkit.py to .claude/hooks/ and adds one line to config/checks.txt (and the
gate, if it is not there) naming the PATHs, from the repo root. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path, paths: list) -> None:
    repo = Path(repo).resolve()
    settings_merge.place(HERE, repo, "append_check.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")
    settings_merge.check(repo, ["python -S -B .claude/hooks/append_check.py " + " ".join(paths)], "logs.append")


def selftest() -> int:
    import tempfile

    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        install(repo, ["a.md", "b.md"])
        found = lambda: sorted(p.relative_to(repo).as_posix() for p in repo.rglob("*") if p.is_file())
        assert found() == ['.claude/hooks/append_check.py', '.claude/hooks/hookkit.py', '.claude/settings.json', 'config/checks.txt', 'config/do-not-edit.txt'], found()
        checks = (repo / "config" / "checks.txt").read_text(encoding="utf-8")
        assert "append_check.py a.md b.md" in checks, checks
        before = checks, (repo / ".claude" / "settings.json").read_text(encoding="utf-8")
        install(repo, ["a.md", "b.md"])                                                       # again: the same, not doubled
        assert found() == ['.claude/hooks/append_check.py', '.claude/hooks/hookkit.py', '.claude/settings.json', 'config/checks.txt', 'config/do-not-edit.txt']
        assert ((repo / "config" / "checks.txt").read_text(encoding="utf-8"), (repo / ".claude" / "settings.json").read_text(encoding="utf-8")) == before
        try:
            install(repo / "ghost", ["a.md"])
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
    repo = settings_merge.repo_arg(sys.argv[1:], __doc__)
    if len(sys.argv) < 3:
        sys.exit("usage: install.py <repo> PATH...  (the append-only files, from the repo root)")
    install(repo, sys.argv[2:])
    print("logs.append installed")

"""Who knows what on demand: the author with most current lines per folder, bus factor 1 flagged.

    python <GithubMaster>/loadout/kits/watch/watch/watch.authors/install.py <repo>
    python install.py --selftest

Copies watch_authors.py, watch_churn.py (shared git-history helpers) and kits/hookkit.py to .claude/hooks/. Run `python .claude/hooks/watch_authors.py [repo]`. No hook.
Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "watch_authors.py")
    settings_merge.place(HERE.parent / "watch.churn", repo, "watch_churn.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")


def selftest() -> int:
    import tempfile
    want = {
        '.claude/hooks/watch_authors.py': 'S:watch_authors.py',
        '.claude/hooks/watch_churn.py': 'S:watch_churn.py',
        '.claude/hooks/hookkit.py': 'K:hookkit.py',
    }
    with tempfile.TemporaryDirectory() as tmp:
        ghost = Path(tmp) / "ghost"
        try:
            install(ghost)
        except SystemExit as e:
            assert str(e).startswith("REFUSED"), e
        else:
            raise AssertionError("a path that is no folder was not refused")
        assert not ghost.exists() and not list(Path(tmp).iterdir())   # nothing created
        repo = Path(tmp) / "repo"
        repo.mkdir()
        install(repo)
        made = sorted(p.relative_to(repo).as_posix() for p in repo.rglob("*") if p.is_file())
        assert made == sorted(want), made
        for rel, how in want.items():
            text = (repo / rel).read_bytes()
            if how.startswith(("S:", "K:")):
                src = (HERE.parent / "watch.churn" if how == "S:watch_churn.py" else HERE if how[0] == "S" else settings_merge.LOADOUT / "kits") / how[2:]
                assert text == src.read_bytes() and text, rel
            else:
                assert how.encode() in text, (rel, how)
        before = {rel: (repo / rel).read_bytes() for rel in want}
        install(repo)   # again: same files, same bytes, nothing doubled
        after = sorted(p.relative_to(repo).as_posix() for p in repo.rglob("*") if p.is_file())
        assert after == made and {rel: (repo / rel).read_bytes() for rel in want} == before
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("watch.authors installed")

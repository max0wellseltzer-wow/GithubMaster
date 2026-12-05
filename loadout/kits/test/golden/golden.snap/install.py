"""Give a repo golden snapshots: a command's output stored in tests/golden/, rechecked before every session end.

    python <GithubMaster>/loadout/kits/test/golden/golden.snap/install.py <repo>
    python install.py --selftest

Copies golden_snap.py and kits/hookkit.py to .claude/hooks/, adds `golden_snap.py check` to the gate's check list
(config/checks.txt, protected from edits by sessions) and registers tests/golden/* as new files sessions may add.
Silent while tests/golden/ holds nothing. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "golden_snap.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")
    settings_merge.check(repo, ["python -S -B .claude/hooks/golden_snap.py check"], "golden.snap")
    settings_merge.allow_new(repo, ["tests/golden/*"], "golden.snap")


def selftest() -> int:
    import tempfile
    want = {
        '.claude/hooks/golden_snap.py': 'S:golden_snap.py',
        '.claude/hooks/hookkit.py': 'K:hookkit.py',
        '.claude/settings.json': 'Edit(config/checks.txt)',
        'config/allowed-new.txt': '# added by golden.snap',
        'config/checks.txt': 'golden_snap.py check',
        'config/do-not-edit.txt': 'config/checks.txt',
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
                src = (HERE if how[0] == "S" else settings_merge.LOADOUT / "kits") / how[2:]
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
    print("golden.snap installed")

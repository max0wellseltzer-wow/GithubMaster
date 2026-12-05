"""Give a repo's sessions a tool that finds logic its tests do not check, by flipping operators one at a time.

    python <GithubMaster>/loadout/kits/test/mutate/mutate.flip/install.py <repo>
    python install.py --selftest

Copies mutate_flip.py and kits/hookkit.py to .claude/hooks/. No hook: a session runs
`python -S -B .claude/hooks/mutate_flip.py <file.py> -- <test command>` when it wants to know whether the tests
would notice a changed comparison. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "mutate_flip.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")


def selftest() -> int:
    import tempfile
    want = {
        '.claude/hooks/mutate_flip.py': 'S:mutate_flip.py',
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
    print("mutate.flip installed")

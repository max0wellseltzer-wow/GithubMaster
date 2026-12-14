"""Install entropy_zlib.py: flags generated, minified and data files a session should not read whole.

    python <GithubMaster>/loadout/kits/find/entropy/entropy.zlib/install.py <repo>
    python install.py --selftest

Copies entropy_zlib.py and hookkit.py to .claude/hooks/. Run it on demand. No hook, no tokens. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "entropy_zlib.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")


def selftest() -> int:
    import json
    import tempfile
    want = ['.claude/hooks/entropy_zlib.py', '.claude/hooks/hookkit.py']
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        def tree() -> dict:
            return {p.relative_to(repo).as_posix(): p.read_bytes() for p in sorted(repo.rglob("*")) if p.is_file()}
        before = set(tree())
        install(repo)
        made = tree()
        assert sorted(set(made) - before) == sorted(set(want) - before), sorted(made)
        assert (repo / ".claude" / "hooks" / 'entropy_zlib.py').read_text(encoding="utf-8") == (HERE / 'entropy_zlib.py').read_text(encoding="utf-8")
        install(repo)
        assert tree() == made, "a second run changed something"
        ghost = repo / "ghost-dir"
        try:
            install(ghost)
        except SystemExit as stop:
            assert str(stop.code).startswith("REFUSED"), stop.code
        else:
            raise AssertionError("a path that is no folder was not refused")
        assert not ghost.exists() and tree() == made
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("entropy.zlib installed")

"""Install gravity_fanin.py: ranks code files by how many other files import them.

    python <GithubMaster>/loadout/kits/find/gravity/gravity.fanin/install.py <repo>
    python install.py --selftest

Copies gravity_fanin.py and hookkit.py to .claude/hooks/. Run it on demand: python -S -B .claude/hooks/gravity_fanin.py. No hook, no tokens. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "gravity_fanin.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")


def selftest() -> int:
    import json
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ["gravity_fanin.py", "hookkit.py"]
        assert (hooks / "gravity_fanin.py").read_bytes() == (HERE / "gravity_fanin.py").read_bytes()
        assert (hooks / "hookkit.py").read_bytes() == (settings_merge.LOADOUT / "kits" / "hookkit.py").read_bytes()
        install(repo)                                    # twice is safe: same two files
        assert sorted(p.name for p in hooks.iterdir()) == ["gravity_fanin.py", "hookkit.py"]
        assert sorted(p.name for p in repo.iterdir()) == [".claude"]
    with tempfile.TemporaryDirectory() as t:
        ghost = Path(t) / "ghost-dir"
        try:
            install(ghost)
        except SystemExit as e:
            assert str(e.code).startswith("REFUSED"), e.code
        else:
            raise AssertionError("a path that is no folder was not refused")
        assert not ghost.exists() and not list(Path(t).iterdir()), "refusal left something behind"
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("gravity.fanin installed")

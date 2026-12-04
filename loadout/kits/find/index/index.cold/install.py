"""Folders no commit has touched in a year, kept out of a session's Glob and Grep through ripgrep's own .ignore.

    python <GithubMaster>/loadout/kits/find/index/index.cold/install.py <repo>
    python install.py --selftest

Copies cold_files.py to .claude/hooks/ and prints its plan for <repo>: the cold folders it would hide. It writes no
.ignore: that is `python .claude/hooks/cold_files.py . --write`, run when the owner has read the plan, and taken back
with `--undo`. Refuses, before writing, a folder that is not a git repository. Cost every session: nothing; no hook.
Safe to run again.
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    if not Path(repo).is_dir():                # a mistyped path, or `--help` taken for one, is not made
        raise SystemExit(f"REFUSED: {repo} is not a folder. Nothing was written.")
    repo = Path(repo).resolve()
    if not (repo / ".git").exists():
        raise SystemExit(f"index.cold: {repo} is not a git repository; nothing installed")
    tool = settings_merge.place(HERE, repo, "cold_files.py")
    subprocess.run([sys.executable, "-B", str(tool), str(repo)])


def selftest() -> int:
    import json
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t) / "repo"
        repo.mkdir()
        try:
            install(repo)
        except SystemExit as e:
            assert "not a git repository" in str(e.code), e.code
        else:
            raise AssertionError("a folder that is no git repository was not refused")
        assert not list(repo.iterdir()), "refusal left something behind"
        (repo / ".git").mkdir()
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert [p.name for p in hooks.iterdir()] == ["cold_files.py"]
        assert (hooks / "cold_files.py").read_bytes() == (HERE / "cold_files.py").read_bytes()
        assert not (repo / ".ignore").exists()           # it prints a plan, it writes no .ignore
        install(repo)                                    # twice is safe
        assert [p.name for p in hooks.iterdir()] == ["cold_files.py"] and not (repo / ".ignore").exists()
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
    install(Path(sys.argv[1]))
    print("index.cold installed")

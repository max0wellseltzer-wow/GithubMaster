"""Folders no commit has touched in a year, kept out of a session's Grep through ripgrep's own .ignore, and named in CLAUDE.md.

    python <GithubMaster>/loadout/kits/find/index/index.cold/install.py <repo>
    python install.py --selftest

Copies cold_files.py to .claude/hooks/ and prints its plan for <repo>: the cold folders it would hide. It writes no
.ignore: that is `python .claude/hooks/cold_files.py . --write`, run when the owner has read the plan, and taken back
with `--undo`. Refuses, before writing, a folder that is not a git repository. Cost every session: nothing, no hook; after
--write, the one line in CLAUDE.md that says which folders a Grep skips.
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
    done = subprocess.run([sys.executable, "-B", str(tool), str(repo)], capture_output=True, text=True)
    print(done.stdout, end="")
    if done.returncode:
        raise SystemExit(f"index.cold: the plan failed: {done.stderr.strip()}")


def selftest() -> int:
    import contextlib
    import io
    import os
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t) / "repo"
        git = lambda *a, when=None: subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True,  # noqa: E731
                                                   env={**{k: v for k, v in os.environ.items() if not k.startswith("GIT_")}, **({"GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when} if when else {})})
        repo.mkdir()
        git("init", "-q"), git("config", "user.email", "t@t"), git("config", "user.name", "t")
        for n in range(6):
            (repo / "vendor").mkdir(exist_ok=True)
            (repo / "vendor" / f"lib{n}.py").write_text("x = 1\n", encoding="utf-8")
        git("add", "vendor"), git("commit", "-qm", "old", when="2020-01-01T00:00:00")
        snap = lambda: {p.relative_to(repo).as_posix(): p.read_bytes() for p in repo.rglob("*") if p.is_file() and ".git" not in p.relative_to(repo).parts}  # noqa: E731
        before = snap()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            install(repo)
        hooks = repo / ".claude" / "hooks"
        assert [p.name for p in hooks.iterdir()] == ["cold_files.py"]
        assert (hooks / "cold_files.py").read_bytes() == (HERE / "cold_files.py").read_bytes()
        assert not (repo / ".ignore").exists() and not (repo / ".graphifyignore").exists()   # a plan, no .ignore
        assert "vendor/  6 files" in out.getvalue() and "1 cold folders" in out.getvalue(), out.getvalue()   # the plan step ran
        assert set(snap()) - set(before) == {".claude/hooks/cold_files.py"}, "install wrote more than the hook"
        first = snap()
        again = io.StringIO()
        with contextlib.redirect_stdout(again):
            install(repo)                                # twice is safe: same bytes, same plan
        assert snap() == first and again.getvalue() == out.getvalue(), "a rerun changed something"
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
    print("index.cold installed")

"""Let a lead hand one subtree of the fractal to a herdr helper and read one card back.

    python <GithubMaster>/loadout/kits/find/fractal/fractal.herdr/install.py <repo>
    python install.py --selftest

Copies fractal_helper.py to .claude/hooks/ (its docstring is the manual). No hook, so no cost per turn or
per command. Needs fractal.base (the cards). Helpers are started through herdr-core's `hc` where it is installed
(with herdr.verbs the line it prints is one that guard allows), and by `claude -p` where it is not (a cloud session). scratch/briefs and scratch/reports hold what it
writes. Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    if not Path(repo).is_dir():                # a mistyped path, or `--help` taken for one, is not made
        raise SystemExit(f"REFUSED: {repo} is not a folder. Nothing was written.\nusage:\n"
                         + "\n".join(line for line in (__doc__ or "").splitlines() if line.startswith("    python ")))
    repo = Path(repo).resolve()
    hooks = repo / ".claude" / "hooks"
    hooks.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "fractal_helper.py", hooks / "fractal_helper.py")
    if not (hooks / "fractal.py").is_file():
        shutil.copyfile(HERE.parent / "fractal.base" / "fractal.py", hooks / "fractal.py")


def selftest() -> int:
    import json
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ["fractal.py", "fractal_helper.py"]
        assert (hooks / "fractal_helper.py").read_bytes() == (HERE / "fractal_helper.py").read_bytes()
        assert (hooks / "fractal.py").read_bytes() == (HERE.parent / "fractal.base" / "fractal.py").read_bytes()
        install(repo)                                    # twice is safe
        assert sorted(p.name for p in hooks.iterdir()) == ["fractal.py", "fractal_helper.py"]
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
    print("fractal.herdr installed")

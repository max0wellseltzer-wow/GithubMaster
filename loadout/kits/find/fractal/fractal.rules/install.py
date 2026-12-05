"""Put each top folder's card in front of a session when it first touches a file there, at no cost before.

    python <GithubMaster>/loadout/kits/find/fractal/fractal.rules/install.py <repo>
    python install.py --selftest

Copies fractal_rules.py to .claude/hooks/ and writes .claude/rules/fractal/ (one path-scoped rule per top
folder, at most 40; fractal_rules.py's docstring says how they load). No hook. Needs fractal.base and
its cards: with none yet it installs the tool and writes nothing; run
`python .claude/hooks/fractal_rules.py write` after the first build, and again when the cards change
much. .claude/rules/fractal/ is rebuilt, never committed. Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(HERE.parent / "fractal.base"))


def install(repo: Path) -> None:
    if not Path(repo).is_dir():                # a mistyped path, or `--help` taken for one, is not made
        raise SystemExit(f"REFUSED: {repo} is not a folder. Nothing was written.\nusage:\n"
                         + "\n".join(line for line in (__doc__ or "").splitlines() if line.startswith("    python ")))
    repo = Path(repo).resolve()
    hooks = repo / ".claude" / "hooks"
    hooks.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "fractal_rules.py", hooks / "fractal_rules.py")
    if not (hooks / "fractal.py").is_file():
        shutil.copyfile(HERE.parent / "fractal.base" / "fractal.py", hooks / "fractal.py")
    ignore = repo / ".gitignore"
    lines = ignore.read_text(encoding="utf-8").splitlines() if ignore.is_file() else []
    if ".claude/rules/fractal/" not in lines:
        ignore.write_text("\n".join([*lines, ".claude/rules/fractal/"]) + "\n", encoding="utf-8")
    import fractal_rules
    fractal_rules.write(repo)


def selftest() -> int:
    import json
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        install(repo)                                    # no cards yet: the tool and the ignore line, nothing exported
        hooks = repo / ".claude" / "hooks"
        assert (hooks / "fractal_rules.py").read_bytes() == (HERE / "fractal_rules.py").read_bytes()
        assert (hooks / "fractal.py").read_bytes() == (HERE.parent / "fractal.base" / "fractal.py").read_bytes()
        ignore = repo / ".gitignore"
        assert ignore.read_text(encoding="utf-8").splitlines() == [".claude/rules/fractal/"]
        install(repo)                                    # twice is safe: the ignore line stays one
        assert ignore.read_text(encoding="utf-8").splitlines() == [".claude/rules/fractal/"]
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
    print("fractal.rules installed")

"""Install the pycache sweep (sweep_pycache.py): after a command runs Python, the __pycache__ it left is removed.

    python <GithubMaster>/loadout/checks/sweep/sweep.pycache/install.py <repo>
    python install.py --selftest

Copies sweep_pycache.py and kits/hookkit.py to .claude/hooks/ and adds it as a PostToolUse hook on Bash. Only
folders holding nothing but .pyc files go; virtual environments and .git are never walked. Says nothing. Stacks
on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "sweep_pycache.py", {"PostToolUse": "Bash"})


def selftest() -> int:
    import tempfile

    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ["hookkit.py", "sweep_pycache.py"]
        assert (hooks / "sweep_pycache.py").read_text(encoding="utf-8") == (HERE / "sweep_pycache.py").read_text(encoding="utf-8")
        settings = (repo / ".claude" / "settings.json").read_text(encoding="utf-8")
        assert settings.count("hooks/sweep_pycache.py") == 1 and '"PostToolUse"' in settings, settings
        install(repo)                                                    # again: the same, not doubled
        assert (repo / ".claude" / "settings.json").read_text(encoding="utf-8") == settings
        assert sorted(p.name for p in hooks.iterdir()) == ["hookkit.py", "sweep_pycache.py"]
        try:
            install(repo / "ghost")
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
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("sweep.pycache installed")

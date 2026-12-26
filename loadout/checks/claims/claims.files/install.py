"""Install the file-claim check (claims_files.py): "I created `x`" is not said about a file that does not exist, and a file
the person's list asked for is not dropped in silence.

    python <GithubMaster>/loadout/checks/claims/claims.files/install.py <repo>
    python install.py --selftest

Copies claims_files.py and kits/hookkit.py to .claude/hooks/ and adds it as a Stop, SubagentStop and SubagentHandback hook. claims.tests'
twin. One process per stop; no tokens unless it blocks, and then once. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "claims_files.py", {"Stop": "", "SubagentStop": "", "PreToolUse": "SubagentHandback"})


def selftest() -> int:
    import tempfile

    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ["claims_files.py", "hookkit.py"]
        assert (hooks / "claims_files.py").read_text(encoding="utf-8") == (HERE / "claims_files.py").read_text(encoding="utf-8")
        settings = (repo / ".claude" / "settings.json").read_text(encoding="utf-8")
        assert settings.count("hooks/claims_files.py") == 3 and '"Stop"' in settings, settings
        install(repo)                                                    # again: the same, not doubled
        assert (repo / ".claude" / "settings.json").read_text(encoding="utf-8") == settings
        assert sorted(p.name for p in hooks.iterdir()) == ["claims_files.py", "hookkit.py"]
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
    print("claims.files installed")

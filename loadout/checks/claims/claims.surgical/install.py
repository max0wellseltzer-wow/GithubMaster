"""Install the surgical-change check (claims_surgical.py): lines rewritten without changing what they do (quotes, spacing,
type hints), unasked, are sent back once at Stop.

    python <GithubMaster>/loadout/checks/claims/claims.surgical/install.py <repo>
    python install.py --selftest

Copies claims_surgical.py and kits/hookkit.py to .claude/hooks/ and adds it as a Stop, SubagentStop and SubagentHandback
hook. One process per stop and one git diff per edited code file; no tokens unless it blocks, and then once. Stacks on
anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "claims_surgical.py", {"Stop": "", "SubagentStop": "", "PreToolUse": "SubagentHandback"})


def selftest() -> int:
    import tempfile

    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ["claims_surgical.py", "hookkit.py"]
        assert (hooks / "claims_surgical.py").read_text(encoding="utf-8") == (HERE / "claims_surgical.py").read_text(encoding="utf-8")
        settings = (repo / ".claude" / "settings.json").read_text(encoding="utf-8")
        assert settings.count("hooks/claims_surgical.py") == 3 and '"Stop"' in settings, settings
        install(repo)                                                    # again: the same, not doubled
        assert (repo / ".claude" / "settings.json").read_text(encoding="utf-8") == settings
        assert sorted(p.name for p in hooks.iterdir()) == ["claims_surgical.py", "hookkit.py"]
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
    print("claims.surgical installed")

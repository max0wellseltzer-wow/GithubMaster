"""Install the live-pointer check (cite_live.py): a `path:N` in the reply lands on code, not on a blank line, a comment
or past the end.

    python <GithubMaster>/loadout/checks/cite/cite.live/install.py <repo>
    python install.py --selftest

Copies cite_live.py, claims.files' claims_files.py (read, not wired) and kits/hookkit.py to .claude/hooks/ and adds it as a Stop, SubagentStop and SubagentHandback hook.
One process per stop; no tokens unless it blocks, and then once. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE.parents[1] / "claims" / "claims.files", Path(repo), "claims_files.py")
    settings_merge.kit(HERE, repo, "cite_live.py", {"Stop": "", "SubagentStop": "", "PreToolUse": "SubagentHandback"})


def selftest() -> int:
    import tempfile

    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ["cite_live.py", "claims_files.py", "hookkit.py"]
        assert (hooks / "cite_live.py").read_text(encoding="utf-8") == (HERE / "cite_live.py").read_text(encoding="utf-8")
        settings = (repo / ".claude" / "settings.json").read_text(encoding="utf-8")
        assert settings.count("hooks/cite_live.py") == 3 and '"Stop"' in settings, settings
        install(repo)                                                    # again: the same, not doubled
        assert (repo / ".claude" / "settings.json").read_text(encoding="utf-8") == settings
        assert sorted(p.name for p in hooks.iterdir()) == ["cite_live.py", "claims_files.py", "hookkit.py"]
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
    print("cite.live installed")

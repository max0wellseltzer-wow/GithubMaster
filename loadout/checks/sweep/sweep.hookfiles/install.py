"""Install the hook-file sweep (sweep_hookfiles.py): files hooks write under .claude/ stop showing in `git status`.

    python <GithubMaster>/loadout/checks/sweep/sweep.hookfiles/install.py <repo>
    python install.py --selftest

Copies sweep_hookfiles.py and kits/hookkit.py to .claude/hooks/ and adds it as a Stop and a SessionStart hook.
Untracked hook files directly in .claude/ (error-atlas.jsonl, prompts.log, *-state.json, names in GHM_HOOKFILES)
go to .git/info/exclude: this clone's own ignore list, never committed. Tracked files are never touched. One line
of context per file, once. Files a session leaves uncommitted on purpose: `python .claude/hooks/sweep_hookfiles.py
keep PATH...` lists them in <git dir>/info/keep-uncommitted and hides them from git status (untracked: exclude;
tracked: skip-worktree), so no Stop check sends the session back for them; `unkeep` undoes it.
Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "sweep_hookfiles.py", {"Stop": "", "SessionStart": ""})


def selftest() -> int:
    import tempfile

    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ["hookkit.py", "sweep_hookfiles.py"]
        assert (hooks / "sweep_hookfiles.py").read_text(encoding="utf-8") == (HERE / "sweep_hookfiles.py").read_text(encoding="utf-8")
        settings = (repo / ".claude" / "settings.json").read_text(encoding="utf-8")
        assert settings.count("hooks/sweep_hookfiles.py") == 2 and '"Stop"' in settings and '"SessionStart"' in settings, settings
        install(repo)                                                    # again: the same, not doubled
        assert (repo / ".claude" / "settings.json").read_text(encoding="utf-8") == settings
        assert sorted(p.name for p in hooks.iterdir()) == ["hookkit.py", "sweep_hookfiles.py"]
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
    print("sweep.hookfiles installed")

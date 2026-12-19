"""Install the plugin drift note (plugins_drift.py): an edit a plugin is built from says which plugin to rebuild.

    python <GithubMaster>/loadout/kits/limit/plugins/plugins.drift/install.py <repo>
    python install.py --selftest

Copies plugins_drift.py and kits/hookkit.py to .claude/hooks/ and adds it as a PostToolUse hook on file edits.
Only speaks in a repo with loadout/plugins/pluginGHM.py (GithubMaster and its clones), once per plugin per
session. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "plugins_drift.py", {"PostToolUse": "Write|Edit|MultiEdit|NotebookEdit"})


def selftest() -> int:
    import json
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t) / "r"
        repo.mkdir()
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ["hookkit.py", "plugins_drift.py"]
        assert (hooks / "plugins_drift.py").read_bytes() == (HERE / "plugins_drift.py").read_bytes()
        first = (repo / ".claude" / "settings.json").read_text(encoding="utf-8")
        found = json.loads(first)["hooks"]
        want = {"PostToolUse": "Write|Edit|MultiEdit|NotebookEdit"}
        assert sorted(found) == sorted(want)
        for event, matcher in want.items():
            assert len(found[event]) == 1 and found[event][0].get("matcher", "") == matcher, event
            assert "plugins_drift.py" in found[event][0]["hooks"][0]["command"], event
        install(repo)
        assert (repo / ".claude" / "settings.json").read_text(encoding="utf-8") == first   # twice is safe
        assert sorted(p.name for p in hooks.iterdir()) == ["hookkit.py", "plugins_drift.py"]
        ghost = Path(t) / "ghost"
        try:
            install(ghost)
        except SystemExit as e:
            assert str(e).startswith("REFUSED"), e
        else:
            raise AssertionError("a path that is no folder was not refused")
        assert not ghost.exists() and list(Path(t).iterdir()) == [repo]
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("plugins.drift installed")

"""Have /model ask, with the cost, before a mid-session switch empties a warm prompt cache.

    python <GithubMaster>/loadout/kits/limit/cache/cache.keep/install.py <repo>
    python install.py --selftest

Copies cache_keep.py to .claude/hooks/ and adds one PreModelSwitch hook (its docstring says when it asks
and when it stays silent). It runs only when a model switch is attempted: no cost per turn, per command
or at session start. Needs a Claude Code that has the PreModelSwitch event; on an older one the hook is
never called and nothing changes. Stacks on anything. Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/cache_keep.py"'


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "cache_keep.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "cache_keep.py", dest)
    settings_merge.merge(repo, {
        "PreModelSwitch": [{"hooks": [{"type": "command", "command": HOOK}]}],
    })


def selftest() -> int:
    import json
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t) / "r"
        repo.mkdir()
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ["cache_keep.py"]
        assert (hooks / "cache_keep.py").read_bytes() == (HERE / "cache_keep.py").read_bytes()
        first = (repo / ".claude" / "settings.json").read_text(encoding="utf-8")
        found = json.loads(first)["hooks"]
        want = {"PreModelSwitch": ""}
        assert sorted(found) == sorted(want)
        for event, matcher in want.items():
            assert len(found[event]) == 1 and found[event][0].get("matcher", "") == matcher, event
            assert "cache_keep.py" in found[event][0]["hooks"][0]["command"], event
        install(repo)
        assert (repo / ".claude" / "settings.json").read_text(encoding="utf-8") == first   # twice is safe
        assert sorted(p.name for p in hooks.iterdir()) == ["cache_keep.py"]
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
    install(Path(sys.argv[1]))
    print("cache.keep installed")

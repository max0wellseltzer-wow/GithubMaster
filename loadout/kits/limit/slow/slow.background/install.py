"""Install the slow-command check (slow_background.py): a command that took over 100 s before goes to the background.

    python <GithubMaster>/loadout/kits/limit/slow/slow.background/install.py <repo>
    python install.py --selftest

Copies slow_background.py and kits/hookkit.py to .claude/hooks/ and adds it on Bash as a PreToolUse,
PostToolUse and PostToolUseFailure hook. Refuses a slow kind once, with how to send it; costs nothing otherwise.
Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "slow_background.py",
                       {"PreToolUse": "Bash", "PostToolUse": "Bash", "PostToolUseFailure": "Bash"})


def selftest() -> int:
    import json
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t) / "r"
        repo.mkdir()
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ["hookkit.py", "slow_background.py"]
        assert (hooks / "slow_background.py").read_bytes() == (HERE / "slow_background.py").read_bytes()
        first = (repo / ".claude" / "settings.json").read_text(encoding="utf-8")
        found = json.loads(first)["hooks"]
        want = {"PreToolUse": "Bash", "PostToolUse": "Bash", "PostToolUseFailure": "Bash"}
        assert sorted(found) == sorted(want)
        for event, matcher in want.items():
            assert len(found[event]) == 1 and found[event][0].get("matcher", "") == matcher, event
            assert "slow_background.py" in found[event][0]["hooks"][0]["command"], event
        install(repo)
        assert (repo / ".claude" / "settings.json").read_text(encoding="utf-8") == first   # twice is safe
        assert sorted(p.name for p in hooks.iterdir()) == ["hookkit.py", "slow_background.py"]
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
    print("slow.background installed")

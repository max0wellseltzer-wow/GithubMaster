"""Install dry mode (dry_switch.py): a read-only switch for the checkout, flipped by a file, ended by the owner.

    python <GithubMaster>/loadout/kits/limit/dry/dry.switch/install.py <repo>
    python install.py --selftest

Copies dry_switch.py and kits/hookkit.py to .claude/hooks/ and adds it as a PreToolUse hook on the editing tools
and Bash, and as a UserPromptSubmit hook. The owner's message `dry: on` starts it and `dry: off` ends it (or, in a
terminal, `python .claude/hooks/dry_switch.py on|off|status [repo]`). While `.claude/dry` exists nothing is written;
without it the hook says nothing. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "dry_switch.py", {"UserPromptSubmit": "", "PreToolUse": "Write|Edit|MultiEdit|NotebookEdit|Bash"})


def selftest() -> int:
    import json
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t) / "r"
        repo.mkdir()
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ["dry_switch.py", "hookkit.py"]
        assert (hooks / "dry_switch.py").read_bytes() == (HERE / "dry_switch.py").read_bytes()
        first = (repo / ".claude" / "settings.json").read_text(encoding="utf-8")
        found = json.loads(first)["hooks"]
        want = {"UserPromptSubmit": "", "PreToolUse": "Write|Edit|MultiEdit|NotebookEdit|Bash"}
        assert sorted(found) == sorted(want)
        for event, matcher in want.items():
            assert len(found[event]) == 1 and found[event][0].get("matcher", "") == matcher, event
            assert "dry_switch.py" in found[event][0]["hooks"][0]["command"], event
        install(repo)
        assert (repo / ".claude" / "settings.json").read_text(encoding="utf-8") == first   # twice is safe
        assert sorted(p.name for p in hooks.iterdir()) == ["dry_switch.py", "hookkit.py"]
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
    print("dry.switch installed")

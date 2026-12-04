"""Give each session one goal, said once when it is set and again after a compaction, never on every prompt.

    python <GithubMaster>/loadout/kits/limit/goal/goal.line/install.py <repo>
    python install.py --selftest

Deep Work's time block, for a session: one task inside the wall. The owner starts a message with
`goal: <one line> | done: <command>`; the hook says it back once, keeps it in the checkout's git folder, puts it
in front of the session again right after a compaction, and tells the compaction summary to keep it word for
word. A second goal in the same session is named as one, with the reminder that /clear is free. It refuses
nothing and calls no model. What each hook does: goal_line.py's docstring. kits/remember/shutdown/shutdown.stub carries
the goal into the next session when both are installed. Stacks on anything. Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/goal_line.py"'


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "goal_line.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "goal_line.py", dest)
    settings_merge.merge(repo, {
        "UserPromptSubmit": [{"hooks": [{"type": "command", "command": HOOK + " --prompt"}]}],
        "SessionStart": [{"hooks": [{"type": "command", "command": HOOK + " --start"}]}],
        "PreCompact": [{"hooks": [{"type": "command", "command": HOOK + " --compact"}]}],
    })


def selftest() -> int:
    import json
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t) / "r"
        repo.mkdir()
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ["goal_line.py"]
        assert (hooks / "goal_line.py").read_bytes() == (HERE / "goal_line.py").read_bytes()
        first = (repo / ".claude" / "settings.json").read_text(encoding="utf-8")
        found = json.loads(first)["hooks"]
        want = {"UserPromptSubmit": "", "SessionStart": "", "PreCompact": ""}
        assert sorted(found) == sorted(want)
        for event, matcher in want.items():
            assert len(found[event]) == 1 and found[event][0].get("matcher", "") == matcher, event
            assert "goal_line.py" in found[event][0]["hooks"][0]["command"], event
        install(repo)
        assert (repo / ".claude" / "settings.json").read_text(encoding="utf-8") == first   # twice is safe
        assert sorted(p.name for p in hooks.iterdir()) == ["goal_line.py"]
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
    print("goal.line installed")

"""Tell every subagent what the session was told at its start: the rules, what exists, what waits on the owner.

    python <GithubMaster>/loadout/kits/limit/subagents/subagents.base/install.py <repo>
    python install.py --selftest

A subagent begins with a blank page. Whatever the workspace's SessionStart hooks print for the session
(house rules, the map of what exists, what the vault is for, memory, questions for Max) a subagent never
sees, so it is the instance most likely to build a second copy or decide what was Max's to decide.
subagent_start.py runs those same hooks when a subagent starts and gives it their output, cut to 4,000
bytes. It holds no rule of its own, so it stacks on anything and stays right as pieces are added.
Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/subagent_start.py"'


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "subagent_start.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "subagent_start.py", dest)
    settings_merge.merge(repo, {"SubagentStart": [{"hooks": [{"type": "command", "command": HOOK}]}]})


def selftest() -> int:
    import json
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t) / "r"
        repo.mkdir()
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ["subagent_start.py"]
        assert (hooks / "subagent_start.py").read_bytes() == (HERE / "subagent_start.py").read_bytes()
        first = (repo / ".claude" / "settings.json").read_text(encoding="utf-8")
        found = json.loads(first)["hooks"]
        want = {"SubagentStart": ""}
        assert sorted(found) == sorted(want)
        for event, matcher in want.items():
            assert len(found[event]) == 1 and found[event][0].get("matcher", "") == matcher, event
            assert "subagent_start.py" in found[event][0]["hooks"][0]["command"], event
        install(repo)
        assert (repo / ".claude" / "settings.json").read_text(encoding="utf-8") == first   # twice is safe
        assert sorted(p.name for p in hooks.iterdir()) == ["subagent_start.py"]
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
    print("subagents.base installed")

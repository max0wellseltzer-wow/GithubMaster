"""Install subagents.route: a general-purpose or Explore helper call is sent back once, to the small helper types.

    python <GithubMaster>/loadout/kits/limit/subagents/subagents.route/install.py <repo>
    python install.py --selftest

Copies agent_route.py and hookkit.py to <repo>/.claude/hooks/ and adds a PreToolUse hook on Agent|Task.
It routes to types subagents.lean installs (apex-reader, apex-worker; lean-* with --with-lean): without them
it stays silent, so stack it with subagents.lean. Cost: at most one extra turn per session and big type;
after that every call goes through. Not yet measured as an arm on the bench. Safe to run again.
"""

import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/agent_route.py"'


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "agent_route.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")
    settings_merge.merge(repo, {"PreToolUse": [{"matcher": "Agent|Task",
                                                "hooks": [{"type": "command", "command": HOOK}]}]})


def selftest() -> int:
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        install(repo)
        install(repo)                                   # twice: one hook, not two
        assert (repo / ".claude" / "hooks" / "agent_route.py").is_file()
        assert (repo / ".claude" / "hooks" / "hookkit.py").is_file()
        groups = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]["PreToolUse"]
        found = [g for g in groups if any(h["command"] == HOOK for h in g["hooks"])]
        assert len(found) == 1 and found[0]["matcher"] == "Agent|Task", groups
    print("selftest ok")
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]:
        sys.exit(selftest())
    if len(a) != 1 or a[0].startswith("--"):
        sys.exit(__doc__)
    install(Path(a[0]))
    print("subagents.route installed")

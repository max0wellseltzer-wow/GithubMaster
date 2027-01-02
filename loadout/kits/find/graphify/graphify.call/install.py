"""Add graphify.call to a repo: a search for a name also says where it is defined and what calls it, once a session.

    python <GithubMaster>/loadout/kits/find/graphify/graphify.call/install.py <repo>
    python install.py --selftest

Copies graph_call.py and hookkit.py to .claude/hooks/ and adds the hook on PostToolUse (Grep, Bash) and on
SessionStart after a clear or a compaction. It reads the graph graphify.base keeps; with no graph it says nothing.
Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/graph_call.py"'


def install(repo: Path) -> None:
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")
    settings_merge.place(HERE, repo, "graph_call.py")
    hook = [{"type": "command", "command": HOOK}]
    settings_merge.merge(Path(repo).resolve(), {
        "PostToolUse": [{"matcher": "Grep|Bash", "hooks": hook}],
        "SessionStart": [{"matcher": "clear|compact", "hooks": hook}],
    })


def selftest() -> int:
    import json
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        install(repo)
        before = {p.name: p.read_bytes() for p in repo.rglob("*") if p.is_file()}
        install(repo)
        assert before == {p.name: p.read_bytes() for p in repo.rglob("*") if p.is_file()}, "twice changed something"
        groups = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
        assert {k: g[0]["matcher"] for k, g in groups.items()} == {"PostToolUse": "Grep|Bash", "SessionStart": "clear|compact"}
        copy = repo / ".claude" / "hooks" / "graph_call.py"      # the installed copy runs on its own, as the hook does
        done = subprocess.run([sys.executable, "-S", "-B", str(copy)], input="{}", capture_output=True, text=True, encoding="utf-8")
        assert done.returncode == 0 and not done.stdout and not done.stderr, done
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("graphify.call installed")

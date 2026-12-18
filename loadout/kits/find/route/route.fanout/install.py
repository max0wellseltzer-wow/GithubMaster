"""route.fanout: Counts the live subagents and refuses a spawn once six are running.

Card 165, bred from route.pool x broadcast-spawn (pollination). Why: broadcast-spawn starts as many helpers as a brief
names, with no cap, and a runaway batch spends the session; this counts the live helpers and refuses the spawn over six.
Evidence: none yet; the card's dies-if is the test. Cost every session: two small hook runs per spawn; 0 at start.
Core only: the count is per checkout and a crashed helper keeps its slot until the count file is cleared. Measured: not measured.
The hook itself is route_fanout.py beside this file, built on loadout/kits/hookkit.py; its selftest is the proof.

    python -B install.py <repo>             copies route_fanout.py and hookkit.py to .claude/hooks/, wires the hooks
    python -B install.py --selftest         must print OK and exit 0
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "route_fanout.py", {"PreToolUse": "Task", "SubagentStop": ""}, "--hook")


def selftest() -> int:
    repo = Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    bad = [] if (repo / ".claude" / "hooks" / "route_fanout.py").is_file() else ["script not copied"]
    ran = subprocess.run([sys.executable, "-S", "-B", str(HERE / "route_fanout.py"), "--selftest"],
                         capture_output=True, text=True)
    bad += [] if ran.returncode == 0 else ["script selftest failed: " + ran.stdout[-200:]]
    for item in bad:
        print("  " + item)
    print("route.fanout FAILED" if bad else "route.fanout OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("route.fanout installed")

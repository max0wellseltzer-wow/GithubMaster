"""route.pastecap: Finds big pasted blocks in a subagent brief that match a file in the repo, and names the path to send instead.

Card 164, bred from subagents.base x subagent-loadout-trim (crossover). Why: a brief that pastes a file's text costs the
bytes twice, once in the brief and once when the worker reads the file; the hook names the path so the brief can point at
it. Evidence: none yet; the card's dies-if is the test. Cost every session: one hook run per Task spawn; 0 at start; one
line added only when a paste matches a file. Core only: the match is the first three non-blank lines of a block, not the
whole block. Measured: not measured.
The hook itself is route_pastecap.py beside this file, built on loadout/kits/hookkit.py; its selftest is the proof.

    python -B install.py <repo>             copies route_pastecap.py and hookkit.py to .claude/hooks/, wires the hook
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
    settings_merge.kit(HERE, repo, "route_pastecap.py", {"PreToolUse": "Task"}, "--hook")


def selftest() -> int:
    repo = Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    bad = [] if (repo / ".claude" / "hooks" / "route_pastecap.py").is_file() else ["script not copied"]
    ran = subprocess.run([sys.executable, "-S", "-B", str(HERE / "route_pastecap.py"), "--selftest"],
                         capture_output=True, text=True)
    bad += [] if ran.returncode == 0 else ["script selftest failed: " + ran.stdout[-200:]]
    for item in bad:
        print("  " + item)
    print("route.pastecap FAILED" if bad else "route.pastecap OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("route.pastecap installed")

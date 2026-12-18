"""route.briefsize: Counts the bytes of each subagent brief and flags a brief over 4000 bytes or with no file path in it.

Card 161, bred from route.dispatch x subagent-brief-memory (heterosis). Why: a brief that is long or names no file is
the usual cause of a worker reading the wrong files; the flag is cheap and does not block. Evidence: none yet; the
card's dies-if is the test. Cost every session: 0 bytes at start; one hook run per Task spawn; one line printed only
when a brief is flagged. Core only: the file test is a pattern, not a check that the file exists. Measured: not measured.
The hook itself is route_briefsize.py beside this file, built on loadout/kits/hookkit.py; its selftest is the proof.

    python -B install.py <repo>             copies route_briefsize.py and hookkit.py to .claude/hooks/, wires the hook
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
    settings_merge.kit(HERE, repo, "route_briefsize.py", {"PreToolUse": "Task"}, "--hook")


def selftest() -> int:
    repo = Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    bad = [] if (repo / ".claude" / "hooks" / "route_briefsize.py").is_file() else ["script not copied"]
    ran = subprocess.run([sys.executable, "-S", "-B", str(HERE / "route_briefsize.py"), "--selftest"],
                         capture_output=True, text=True)
    bad += [] if ran.returncode == 0 else ["script selftest failed: " + ran.stdout[-200:]]
    for item in bad:
        print("  " + item)
    print("route.briefsize FAILED" if bad else "route.briefsize OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("route.briefsize installed")

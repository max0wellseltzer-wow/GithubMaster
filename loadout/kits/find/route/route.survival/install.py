"""route.survival: Counts the helpers that returned a kept result, and the bytes each kept result cost.

Card 166, bred from broadcast-spawn x route.helpcost (heterosis). Why: a session that spawns helpers cannot see how many
of their results it kept, or what each kept result cost; the stop hook records both. Evidence: none yet; the card's
dies-if is the test. Cost every session: one hook run per subagent stop; 0 at start; nothing is printed. Core only: the
kept mark is a line "kept: yes" or "kept: no" in the helper's last message. Measured: not measured.
The hook itself is route_survival.py beside this file, built on loadout/kits/hookkit.py; its selftest is the proof.

    python -B install.py <repo>             copies route_survival.py and hookkit.py to .claude/hooks/, wires the hook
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
    settings_merge.kit(HERE, repo, "route_survival.py", {"SubagentStop": ""}, "--hook")


def selftest() -> int:
    repo = Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    bad = [] if (repo / ".claude" / "hooks" / "route_survival.py").is_file() else ["script not copied"]
    ran = subprocess.run([sys.executable, "-S", "-B", str(HERE / "route_survival.py"), "--selftest"],
                         capture_output=True, text=True)
    bad += [] if ran.returncode == 0 else ["script selftest failed: " + ran.stdout[-200:]]
    for item in bad:
        print("  " + item)
    print("route.survival FAILED" if bad else "route.survival OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("route.survival installed")

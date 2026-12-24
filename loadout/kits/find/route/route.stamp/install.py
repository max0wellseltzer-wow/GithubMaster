"""route.stamp: Records the model and effort at each session start, and says one line when a resumed session differs.

Card 162, bred from route.ladder x model-at-resume-check (crossover). Why: a resumed session keeps the model and effort it
started on, which may not be the ones the job was priced for; nothing records them today. Evidence: none yet; the card's
dies-if is the test. Cost every session: one hook run at start; about 200 bytes printed only on a mismatch. Core only:
the model and effort are read from the event when Claude Code gives them. Measured: not measured.
The hook itself is route_stamp.py beside this file, built on loadout/kits/hookkit.py; its selftest is the proof.

    python -B install.py <repo>             copies route_stamp.py and hookkit.py to .claude/hooks/, wires the hook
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
    settings_merge.kit(HERE, repo, "route_stamp.py", {"SessionStart": "", "PreCompact": ""}, "--hook")
    settings_merge.place(HERE, Path(repo), "prices.json")


def selftest() -> int:
    repo = Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    bad = [] if (repo / ".claude" / "hooks" / "route_stamp.py").is_file() else ["script not copied"]
    ran = subprocess.run([sys.executable, "-S", "-B", str(HERE / "route_stamp.py"), "--selftest"],
                         capture_output=True, text=True)
    bad += [] if ran.returncode == 0 else ["script selftest failed: " + ran.stdout[-200:]]
    for item in bad:
        print("  " + item)
    print("route.stamp FAILED" if bad else "route.stamp OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("route.stamp installed")

"""ledger.tries: Counts every arm tried on a sheet and prints best of N beside the winner.

Card 074, bred from the EVO harness 3(b) (every genome is counted). Why: a winner of 40 arms is not a winner of 2.
Adds tries.py: reads every `run` row of ledger.record's file, none left out, and prints per task the arms, the runs and
the arm that was right most surely (then the cheapest) with "best of N". Cost every session: 0 at start, no hook wired.
Measured: not measured.

    python -B install.py <repo>          adds; safe to run twice
    python -B install.py --selftest      proves it
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "tries.py")


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    bad += ["script not copied"] * (not (repo / ".claude" / "hooks" / "tries.py").is_file())
    done = subprocess.run([sys.executable, "-B", str(HERE / "tries.py"), "--selftest"], capture_output=True, text=True)
    bad += ["script selftest failed: " + done.stdout[-200:]] * (done.returncode != 0)
    for item in bad:
        print("  " + item)
    print("ledger.tries FAILED" if bad else "ledger.tries OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("ledger.tries installed")

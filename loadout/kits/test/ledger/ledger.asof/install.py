"""ledger.asof: Answers what the ledger said at a commit or date, by code.

Card 071, bred from system 5 and S11. Why: the tickets are the only way to learn what was believed at commit X.
Adds asof.py: `asof.py <commit or date>` prints, for each (kind, task, model, arm), the latest row of ledger.record's file
at or before that commit's date, with its line number. Core only: front end over ledger.record's L2 log; a row is tied to
a commit by date. The card's floor (20 blind questions against the tickets) is not run. Cost every session: 0 at start.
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
    settings_merge.place(HERE, repo, "asof.py")


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    bad += ["script not copied"] * (not (repo / ".claude" / "hooks" / "asof.py").is_file())
    done = subprocess.run([sys.executable, "-B", str(HERE / "asof.py"), "--selftest"], capture_output=True, text=True)
    bad += ["script selftest failed: " + done.stdout[-200:]] * (done.returncode != 0)
    for item in bad:
        print("  " + item)
    print("ledger.asof FAILED" if bad else "ledger.asof OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("ledger.asof installed")

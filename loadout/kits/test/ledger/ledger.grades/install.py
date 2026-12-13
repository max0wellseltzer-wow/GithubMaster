"""ledger.grades: Each ledger line carries a grade; a derived line takes the weakest; a one-run line is never printed as a result.

Card 070, bred from SPARK rule 2 and ticket 16 item 37. Why: a page can quote a lead as a result and nothing stops it.
Adds grades.py to .claude/hooks/: `grades.py check|results|quote FILE` over lines `id | grade | text | from: ids`;
grades are open, speculation, one run, measured(N runs, RANGE), proved; a derived line takes the weakest grade by code;
a one-run line is only ever LEAD, and `quote` refuses it. Core of the card: no hook reads pages, so the "nobody reads
the grade" kill test is open. Cost every session: 0 at start, no hook wired.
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
    settings_merge.place(HERE, repo, "grades.py")


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    bad += ["script not copied"] * (not (repo / ".claude" / "hooks" / "grades.py").is_file())
    done = subprocess.run([sys.executable, "-B", str(HERE / "grades.py"), "--selftest"], capture_output=True, text=True)
    bad += ["script selftest failed: " + done.stdout[-200:]] * (done.returncode != 0)
    for item in bad:
        print("  " + item)
    print("ledger.grades FAILED" if bad else "ledger.grades OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("ledger.grades installed")

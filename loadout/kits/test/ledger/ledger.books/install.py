"""ledger.books: Judges whether each piece of a preset pays for itself and the whole is no worse than bare.

Card 072, bred from far parent baladger and Max's two-sided quality budget (ticket 18, family 10). Why: a preset can carry
pieces that cost more than they buy. Adds books.py: rows `preset|piece|round|cost|bought|unit` in config/books.md;
`books.py <preset>` says PAYS or DOES NOT PAY a piece, exits 1 when the sum is worse than bare, and prints NOT JUDGED
(never balanced) with no rows. Core only: the commit-time check is not wired. Cost every session: 0 at start.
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
    settings_merge.place(HERE, repo, "books.py")


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    bad += ["script not copied"] * (not (repo / ".claude" / "hooks" / "books.py").is_file())
    done = subprocess.run([sys.executable, "-B", str(HERE / "books.py"), "--selftest"], capture_output=True, text=True)
    bad += ["script selftest failed: " + done.stdout[-200:]] * (done.returncode != 0)
    for item in bad:
        print("  " + item)
    print("ledger.books FAILED" if bad else "ledger.books OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("ledger.books installed")

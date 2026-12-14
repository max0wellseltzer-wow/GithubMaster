"""budget.plot: Plots cost a turn from a transcript and names the biggest jump with the output before it.

Card 079, bred from far parent bintext (the plot, not the bisection). Why: a bill says a session was dear, not where.
Adds plot.py: `plot.py <transcript>` draws cost a turn as a text chart and names the largest jump with the tool result
that came before it. It overlaps budget.bill's grown-most turn (the card's kill test). Cost every session: 0 at start.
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
    settings_merge.place(HERE, repo, "plot.py")


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    bad += ["script not copied"] * (not (repo / ".claude" / "hooks" / "plot.py").is_file())
    done = subprocess.run([sys.executable, "-B", str(HERE / "plot.py"), "--selftest"], capture_output=True, text=True)
    bad += ["script selftest failed: " + done.stdout[-200:]] * (done.returncode != 0)
    for item in bad:
        print("  " + item)
    print("budget.plot FAILED" if bad else "budget.plot OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("budget.plot installed")

"""budget.forecast: Forecasts a task's cost from its levers and records how far it missed.

Card 078, bred from language assignment 11 (ops-token-cost-simulator in the brain repo). Why: cost is learned only after
the run. Adds forecast.py: a two-lever fit (turns, start tokens) over rows in config/forecast.jsonl; `forecast` prints
the estimate (refused under 3 rows), `miss` stores the signed percent as it is. Builds the core only: the brain repo's
simulator is not copied. Cost every session: 0 at start.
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
    settings_merge.place(HERE, repo, "forecast.py")


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    bad += ["script not copied"] * (not (repo / ".claude" / "hooks" / "forecast.py").is_file())
    done = subprocess.run([sys.executable, "-B", str(HERE / "forecast.py"), "--selftest"], capture_output=True, text=True)
    bad += ["script selftest failed: " + done.stdout[-200:]] * (done.returncode != 0)
    for item in bad:
        print("  " + item)
    print("budget.forecast FAILED" if bad else "budget.forecast OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("budget.forecast installed")

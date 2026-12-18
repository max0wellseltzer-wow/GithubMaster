"""nap.slice: runs queued background jobs in order, and starts none once the idle budget is spent.

    python nap_slice.py JOB [JOB...]     each JOB is one command line, run without a shell: "python -S -B tidy.py"
    python nap_slice.py --selftest

Card 268, bred from sleep.runner x timebox.minutes (symbiogenesis). The budget is the 20th percentile of the idle
gaps that nap.gap wrote to <git folder>/nap/gaps.csv. A job that would start after the budget is spent is appended
to <git folder>/nap/deferred.txt and not run. With no gaps yet the budget is 0, so nothing runs. Prints one line per
job it runs or defers, and nothing when given no jobs. Stdlib only; never calls a model or the network.
Cost every session: 0 bytes at start (it runs only when someone calls it). Measured: not measured.
"""

from __future__ import annotations

import shlex
import statistics
import subprocess
import sys
import time
from pathlib import Path


def gitdir_of(top: Path) -> Path:
    found = subprocess.run(["git", "rev-parse", "--absolute-git-dir"], cwd=str(top), capture_output=True,
                           text=True, encoding="utf-8", errors="replace").stdout.strip()
    return Path(found) if found else top / ".git"


def budget_from(top: Path) -> float:
    """Seconds a new job may start within: the 20th percentile of the gaps, 0 when there are none."""
    try:
        gaps = [float(x.split(",")[1]) for x in (gitdir_of(top) / "nap" / "gaps.csv").read_text(
            encoding="utf-8").splitlines() if "," in x]
    except (OSError, ValueError, IndexError):
        return 0.0
    if not gaps:
        return 0.0
    return statistics.quantiles(gaps, n=5)[0] if len(gaps) > 1 else gaps[0]


def run_in_slices(top: Path, jobs: list, budget: float) -> list:
    """Runs each job in order while the elapsed time is under budget; the rest are deferred. Returns (job, state)."""
    started, out, deferred = time.monotonic(), [], []
    for job in jobs:
        if time.monotonic() - started >= budget:
            deferred.append(job)
            out.append((job, "deferred"))
            continue
        subprocess.run(shlex.split(job), cwd=str(top), check=False)
        out.append((job, "ran"))
    if deferred:
        path = gitdir_of(top) / "nap" / "deferred.txt"
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as keep:
            keep.write("\n".join(deferred) + "\n")
    return out


def selftest() -> int:
    import tempfile
    bad, top = [], Path(tempfile.mkdtemp())
    subprocess.run(["git", "init", "-q", str(top)], check=False)
    make = 'python -S -c "import pathlib; pathlib.Path(\'%s\').write_text(\'1\')"'
    bad += ["a job ran with no gaps"] * (run_in_slices(top, [make % "silent.txt"], budget_from(top))[0][1] != "deferred")
    bad += ["a job ran with no gaps"] * ((top / "silent.txt").exists())
    done = run_in_slices(top, [make % "one.txt", make % "two.txt"], 1000.0)
    bad += ["jobs not run in order"] * ([state for _, state in done] != ["ran", "ran"])
    bad += ["a run job left no file"] * (not ((top / "one.txt").exists() and (top / "two.txt").exists()))
    spent = run_in_slices(top, [make % "late.txt"], 0.0)
    bad += ["a job past the budget ran"] * ((top / "late.txt").exists() or spent[0][1] != "deferred")
    bad += ["deferred job not kept"] * (make % "late.txt" not in (gitdir_of(top) / "nap" / "deferred.txt").read_text(
        encoding="utf-8"))
    for item in bad:
        print("  " + item)
    print("nap.slice FAILED" if bad else "nap.slice OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    jobs = sys.argv[1:]
    if not jobs:
        sys.exit(0)
    top = Path.cwd()
    for job, state in run_in_slices(top, jobs, budget_from(top)):
        print(f"{state}: {job}")

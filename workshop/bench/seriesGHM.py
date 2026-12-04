"""Run an exam series that survives restarts: N runs of one sheet per arm, picked up where it left off.

Why (2026-12-02, compaction exam rounds 4-7): a cloud container is reclaimed when its session sits idle, and every
process dies with it, `setsid` and `nohup` included. A long series started in the background died again and again.
This runner keeps no state of its own: each launch counts the runs each arm already has in exams.txt (one line per
finished run; a run killed midway writes none) and runs the arm with the fewest, one run at a time, until every arm
has --runs. Relaunching it after a restart is all a session has to do.

    python workshop/bench/seriesGHM.py --sheet <exam.toml> --arm A --arm B --runs 5 [--since 2026-12-02T04:50]
        [--model sonnet] [-- more benchGHM --exam flags]

In a cloud session, keep the session's turn busy while it runs (a blocking wait that returns every few minutes), or
the container is reclaimed: a scheduled check-in alone wakes a fresh container with the runner dead.

It stops when an arm's run wrote no line (the reason is in benchGHM's output above it), so a broken arm is looked at,
not retried forever. Prints `SERIES DONE` when every arm has its runs. --selftest checks the counting and stopping
with a fake bench: no session, no tokens.
"""
import argparse
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXAMS = HERE / "exams.txt"
BENCH = HERE / "benchGHM.py"


def count(exams: Path, sheet: str, arms: list[str], since: str) -> dict[str, int]:
    """Finished runs per arm: exams.txt lines after `since` that name the sheet's file and end `| arm <arm>`."""
    name, have = Path(sheet).name, {a: 0 for a in arms}
    try:
        lines = exams.read_text(encoding="utf-8").splitlines()
    except OSError:
        return have
    for line in lines:
        cells = [c.strip() for c in line.split("|")]
        if len(cells) < 2 or cells[0] <= since or not any(c.split(" ")[0] == name for c in cells):
            continue
        arm = cells[-1][4:] if cells[-1].startswith("arm ") else None
        if arm in have:
            have[arm] += 1
    return have


def series(sheet: str, arms: list[str], runs: int, since: str, run_one, exams: Path = EXAMS, say=print) -> int:
    """0 when every arm has `runs` runs; 1 when an arm's run wrote no line. `run_one(arm)` runs one exam."""
    while True:
        have = count(exams, sheet, arms, since)
        say(f"{time.strftime('%m-%dT%H:%M', time.gmtime())} runs so far: {have}")
        short = [a for a in arms if have[a] < runs]
        if not short:
            say(f"=== SERIES DONE {time.strftime('%m-%dT%H:%M', time.gmtime())}")
            return 0
        arm = min(short, key=lambda a: (have[a], arms.index(a)))
        say(f"=== run {have[arm] + 1} of {runs} for {arm}")
        code = run_one(arm)
        if count(exams, sheet, arms, since)[arm] == have[arm]:
            say(f"=== {arm} wrote no run (exit {code}); stopping so a person can look")
            return 1


def selftest() -> bool:
    """A fake bench that writes a line per run: the series runs each arm to N, fewest first, and resumes from what
    exams.txt holds; an arm whose run writes nothing stops it with 1; lines before --since and other sheets don't count."""
    with tempfile.TemporaryDirectory(prefix="series-test-") as tmp:
        exams, order = Path(tmp) / "exams.txt", []
        exams.write_text("2026-01-01T00:00 | r | m | 1/1 right | x.toml abc | arm a\n"          # before --since
                         "2026-06-01T00:00 | r | m | 1/1 right | other.toml abc | arm a\n"      # another sheet
                         "2026-06-01T00:00 | r | m | 1/1 right | x.toml abc | arm b\n", encoding="utf-8")
        def run_one(arm):
            order.append(arm)
            if arm != "broken":
                with exams.open("a", encoding="utf-8") as f:
                    f.write(f"2026-06-02T00:00 | r | m | 1/1 right | x.toml abc | arm {arm}\n")
            return 0
        done = series("dir/x.toml", ["a", "b"], 2, "2026-05-01", run_one, exams, say=lambda s: None)
        resumed = series("dir/x.toml", ["a", "b"], 2, "2026-05-01", run_one, exams, say=lambda s: None)
        stopped = series("x.toml", ["a", "broken"], 3, "2026-05-01", run_one, exams, say=lambda s: None)
        return (done, order[:3], resumed, stopped, order[3:]) == (0, ["a", "a", "b"], 0, 1, ["broken"])


def main() -> int:
    if "--selftest" in sys.argv:
        ok = selftest()
        print("SERIES OK" if ok else "SERIES FAILED")
        return 0 if ok else 1
    argv, extra = (sys.argv[1:], [])
    if "--" in argv:
        argv, extra = argv[:argv.index("--")], argv[argv.index("--") + 1:]
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--sheet", required=True, help="the exam sheet (.toml)")
    ap.add_argument("--arm", action="append", required=True, help="a preset to sit it as; repeat for each arm")
    ap.add_argument("--runs", type=int, default=5, help="runs per arm (default 5: rule 2 asks five before a verdict)")
    ap.add_argument("--since", default="", help="count only runs after this time (YYYY-MM-DDTHH:MM), to start fresh")
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--repo", default=".", help="the checkout to examine (the main one: a worktree copy lacks core.hooksPath)")
    a = ap.parse_args(argv)
    def run_one(arm):
        return subprocess.run([sys.executable, "-B", str(BENCH), "--exam", a.repo, "--questions", a.sheet,
                               "--model", a.model, "--arm", arm, *extra]).returncode
    return series(a.sheet, a.arm, a.runs, a.since, run_one, say=lambda s: print(s, flush=True))


if __name__ == "__main__":
    sys.exit(main())

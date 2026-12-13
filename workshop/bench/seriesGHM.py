"""Run an exam series that survives restarts: N runs of one sheet per arm, picked up where it left off.

Why (2026-12-02, compaction exam rounds 4-7): a cloud container is reclaimed when its session sits idle, and every
process dies with it, `setsid` and `nohup` included. A long series started in the background died again and again.
This runner keeps no state of its own: each launch counts the runs each arm already has in exams.txt (one line per
finished run; a run killed midway writes none) and runs the arm with the fewest, one run at a time, until every arm
has --runs. Relaunching it after a restart is all a session has to do.

    python workshop/bench/seriesGHM.py --sheet <exam.toml> --arm A --arm B --runs 5 [--since 2026-12-02T04:50]
        [--model sonnet] [-- more benchGHM --exam flags]
    python workshop/bench/seriesGHM.py --grade --sheet <exam.toml> --arm A --arm B [--runs 5] [--since ...]
        [--min-compactions 1 --ceiling A]      the grade by code: per arm, runs counted, score, compactions a run,
                                               and VERDICT or NO VERDICT YET (rule 2: five counted runs an arm)
    python workshop/bench/seriesGHM.py --tournament workshop/bench/tournaments/open/<file>.txt [--status] [--repo R]
                                               every `series:` line of a tournament file in turn, its status block
                                               rewritten after each run; --status only rewrites the block

In a cloud session, keep the session's turn busy while it runs (a blocking wait that returns every few minutes), or
the container is reclaimed: a scheduled check-in alone wakes a fresh container with the runner dead.

It stops when an arm's run wrote no line (the reason is in benchGHM's output above it), so a broken arm is looked at,
not retried forever. Prints `SERIES DONE` when every arm has its runs. --selftest checks the counting and stopping
with a fake bench: no session, no tokens.
"""
import argparse
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXAMS = HERE / "exams.txt"
BENCH = HERE / "benchGHM.py"
USAGE = HERE / "usage.txt"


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


def series_runs(usage: Path, sheet: str, arms: list[str], since: str) -> list[list[dict]]:
    """usage.txt rows of the sheet after `since`, cut into runs. A run is a stretch of rows of one arm; a build exam's
    rows carry `phase` (1, 2, 3 ... per turn), so a phase that does not rise starts the next run of the same arm."""
    name, runs, prev = Path(sheet).name, [], None
    try:
        lines = usage.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    for line in lines:
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if not isinstance(r, dict) or r.get("arm") not in arms or str(r.get("t", "")) <= since \
                or str(r.get("sheet", "")).split(" ")[0] != name:
            continue
        if prev is None or r["arm"] != prev["arm"] or ("phase" in r and r["phase"] <= prev.get("phase", 0)):
            runs.append([])
        runs[-1].append(r)
        prev = r
    return runs


def grade(usage: Path, sheet: str, arms: list[str], since: str, need: int = 5, min_compactions: int = 0,
          ceilings: tuple = ()) -> tuple[list[str], dict]:
    """The series' grade, by code: per arm, its runs, how many count, the score and the compactions of each run.
    The score is the late questions (rows with `late_q`) where the sheet has them, else every row's verdict.
    A run of an arm not in `ceilings` with fewer than `min_compactions` compactions is void (it says nothing about
    compaction). Returns the report's lines and {arm: (right, asked, counted runs)}."""
    out, table = [], {}
    for arm in arms:
        mine = [run for run in series_runs(usage, sheet, [arm], since) if run[0]["arm"] == arm]
        counted, right, asked, notes = 0, 0, 0, []
        for run in mine:
            late = [r for r in run if str(r.get("late_q", "")).startswith("late")]
            scored = [(r.get("late_verdict") == "RIGHT") for r in late] if late else [(r.get("verdict") == "RIGHT") for r in run]
            comp = sum(int(r.get("compactions") or 0) for r in run)
            void = arm not in ceilings and comp < min_compactions
            notes.append(f"{sum(scored)}/{len(scored)} c{comp}" + (" VOID" if void else ""))
            if not void:
                counted, right, asked = counted + 1, right + sum(scored), asked + len(scored)
        table[arm] = (right, asked, counted)
        share = f"{right}/{asked}" if asked else "-"
        out.append(f"{arm}: {share} right over {counted} counted run(s) of {len(mine)}  [{', '.join(notes)}]")
    short = [a for a, (_, _, n) in table.items() if n < need]
    if short:
        out.append(f"NO VERDICT YET: under {need} counted runs for " + ", ".join(short) + " (rule 2)")
    else:
        best = max(table, key=lambda a: (table[a][0] / table[a][1]) if table[a][1] else -1)
        tied = [a for a in table if table[a][1] and table[a][0] * table[best][1] == table[best][0] * table[a][1]]
        out.append("VERDICT: " + (f"tie at the top: {', '.join(tied)} (the sheet cannot rank them)" if len(tied) > 1
                                  else f"{best} leads"))
    return out, table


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
        usage = Path(tmp) / "usage.txt"
        row = lambda arm, phase, ok, comp=0, late="late-x": json.dumps({"t": "2026-06-02T00:00", "arm": arm,
              "sheet": "x.toml abc", "phase": phase, "late_q": late, "late_verdict": "RIGHT" if ok else "WRONG",
              "compactions": comp})
        usage.write_text("\n".join([row("a", 1, True, 1, "fill-1"), row("a", 2, True), row("a", 3, False),   # run 1
                                    row("a", 1, True, 0, "fill-1"), row("a", 2, True),                     # run 2: no compaction
                                    row("c", 1, True), row("c", 2, True)]) + "\n", encoding="utf-8")
        lines, table = grade(usage, "x.toml", ["a", "c"], "2026-05-01", need=1, min_compactions=1, ceilings=("c",))
        graded = table == {"a": (1, 2, 1), "c": (2, 2, 1)} and "VOID" in lines[0] and lines[-1] == "VERDICT: c leads"
        plan = "# t\nseries: --sheet dir/x.toml --arm a --arm b --runs 2 --since 2026-05-01\n"
        block, finished = status(plan, usage, exams)
        once = with_status(plan, block)
        toured = (finished and "  a: 2/2 runs" in block and "DONE:" in block and with_status(once, block) == once
                  and not status(plan.replace("--runs 2", "--runs 3"), usage, exams)[1])
        windows = tournament_series("series: --sheet dir\\x.toml --arm a\n")[0].sheet == "dir/x.toml"
        return windows and graded and toured and (done, order[:3], resumed, stopped, order[3:]) == (0, ["a", "a", "b"], 0, 1, ["broken"])


def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--sheet", required=True, help="the exam sheet (.toml)")
    ap.add_argument("--arm", action="append", required=True, help="a preset to sit it as; repeat for each arm")
    ap.add_argument("--runs", type=int, default=5, help="runs per arm (default 5: rule 2 asks five before a verdict)")
    ap.add_argument("--since", default="", help="count only runs after this time (YYYY-MM-DDTHH:MM), to start fresh")
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--repo", default=".", help="the checkout to examine (the main one: a worktree copy lacks core.hooksPath)")
    ap.add_argument("--grade", action="store_true", help="grade the series from usage.txt instead of running it")
    ap.add_argument("--min-compactions", type=int, default=0,
                    help="with --grade: a run with fewer compactions is void (for compaction exams)")
    ap.add_argument("--ceiling", action="append", default=[], help="with --grade: an arm that never compacts by design")
    return ap


# ------------------------------------------------------------------ tournaments
# A tournament is a file in tournaments/open/ (workshop/maps/HOMES.txt): its plan written once by a person, each
# `series:` line a seriesGHM command, and a status block this file rewrites after every run. One command resumes all of
# it after a restart, one series at a time (four side by side made each run ~50 minutes, 2026-12-12).
STATUS = ("<!-- status: written by workshop/bench/seriesGHM.py after every run; never edit inside -->", "<!-- /status -->")


def tournament_series(text: str) -> list:
    """The parsed arguments of each `series:` line, in order."""
    import shlex
    # A Windows path (workshop\\bench\\x.toml) is read as written: shlex would eat its backslashes into a name no sheet has.
    return [parser().parse_args(shlex.split(line.split(":", 1)[1].replace("\\", "/"))) for line in text.splitlines()
            if line.startswith("series:")]


def run_checks(run: list) -> str:
    """A run's questions right: the `checks` of its last row that has one (hard exams score 0/1 but checks separate)."""
    return next((str(r["checks"]) for r in reversed(run) if r.get("checks")), "-")


def costs(exams: Path, sheet: str, arm: str, since: str) -> list:
    name, out = Path(sheet).name, []
    try:
        lines = exams.read_text(encoding="utf-8").splitlines()
    except OSError:
        return out
    for line in lines:
        cells = [c.strip() for c in line.split(" | ")]
        if cells and cells[0] > since and any(c.startswith(name) for c in cells) and cells[-1] == "arm " + arm:
            out += [c for c in cells if c.startswith("$")]
    return out


def status(text: str, usage: Path = USAGE, exams: Path = EXAMS) -> tuple:
    """(the status block, every series done?) from usage.txt and exams.txt: nothing in it is typed by hand."""
    lines, done = [STATUS[0], "status at " + time.strftime("%Y-%m-%dT%H:%M", time.gmtime()) + "Z"], True
    for a in tournament_series(text):
        have = count(exams, a.sheet, a.arm, a.since)
        done = done and all(have[arm] >= a.runs for arm in a.arm)
        lines.append(f"{Path(a.sheet).name} ({a.model}, {a.runs} runs an arm, since {a.since or 'ever'}):")
        for arm in a.arm:
            runs = [run for run in series_runs(usage, a.sheet, [arm], a.since) if run[0]["arm"] == arm]
            lines.append(f"  {arm}: {have[arm]}/{a.runs} runs; checks {', '.join(run_checks(r) for r in runs) or '-'};"
                         f" cost {', '.join(costs(exams, a.sheet, arm, a.since)) or '-'}")
        lines += ["  " + line for line in grade(usage, a.sheet, a.arm, a.since, a.runs, a.min_compactions,
                                                tuple(a.ceiling))[0][-1:]]
    lines.append("DONE: write the verdict block in PROOF.md, then git mv this file to tournaments/done/"
                 if done else "OPEN: resume with python -B workshop/bench/seriesGHM.py --tournament <this file>")
    return "\n".join(lines + [STATUS[1]]), done


def with_status(text: str, block: str) -> str:
    if STATUS[0] in text and STATUS[1] in text:
        return text[:text.index(STATUS[0])] + block + text[text.index(STATUS[1]) + len(STATUS[1]):]
    return text.rstrip("\n") + "\n\n" + block + "\n"


def tournament(path: Path, run=True, repo: str = ".") -> int:
    """Rewrite the status; with `run`, sit every series in turn, rewriting the status after each run."""
    def write():
        text = path.read_text(encoding="utf-8")
        block, done = status(text)
        path.write_text(with_status(text, block), encoding="utf-8", newline="\n")
        return done
    if write() or not run:
        print(path.read_text(encoding="utf-8").split(STATUS[0])[-1].split(STATUS[1])[0].strip())
        return 0
    for a in tournament_series(path.read_text(encoding="utf-8")):
        def run_one(arm, a=a):
            code = subprocess.run([sys.executable, "-B", str(BENCH), "--exam", repo, "--questions", a.sheet,
                                   "--model", a.model, "--arm", arm]).returncode
            write()
            return code
        if series(a.sheet, a.arm, a.runs, a.since, run_one, say=lambda s: print(s, flush=True)):
            return 1
    write()
    print("=== TOURNAMENT DONE: " + path.as_posix())
    return 0


def main() -> int:
    if "--selftest" in sys.argv:
        ok = selftest()
        print("SERIES OK" if ok else "SERIES FAILED")
        return 0 if ok else 1
    if "--tournament" in sys.argv:
        after = lambda flag: sys.argv[sys.argv.index(flag) + 1] if sys.argv.index(flag) + 1 < len(sys.argv) else None
        file, repo = after("--tournament"), after("--repo") if "--repo" in sys.argv else "."
        if not file or not repo or file.startswith("--") or repo.startswith("--"):
            print("usage: seriesGHM.py --tournament <file> [--status] [--repo <checkout>]", file=sys.stderr)
            return 2
        return tournament(Path(file), run="--status" not in sys.argv, repo=repo)
    argv, extra = (sys.argv[1:], [])
    if "--" in argv:
        argv, extra = argv[:argv.index("--")], argv[argv.index("--") + 1:]
    a = parser().parse_args(argv)
    if a.grade:
        lines, _ = grade(USAGE, a.sheet, a.arm, a.since, a.runs, a.min_compactions, tuple(a.ceiling))
        print("\n".join(lines))
        return 0
    def run_one(arm):
        return subprocess.run([sys.executable, "-B", str(BENCH), "--exam", a.repo, "--questions", a.sheet,
                               "--model", a.model, "--arm", arm, *extra]).returncode
    return series(a.sheet, a.arm, a.runs, a.since, run_one, say=lambda s: print(s, flush=True))


if __name__ == "__main__":
    sys.exit(main())

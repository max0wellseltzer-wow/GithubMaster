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
    python workshop/bench/seriesGHM.py --tournament workshop/bench/tournaments/open/<file>.txt [--status] [--repo R] [-- flags]
                                               every `series:` line of a tournament file in turn, its status block
                                               rewritten after each run; --status only rewrites the block

In a cloud session, keep the session's turn busy while it runs, or the container is reclaimed: a scheduled check-in
alone wakes a fresh container with the runner dead. The three calls that do it, with the same --sheet and --arm flags:

    seriesGHM.py ... --start          launch detached (a second --start while one runs does nothing)
    seriesGHM.py ... --wait 570       block until a run finishes, the runner dies, or 570 s pass; repeat it
    seriesGHM.py ... --status         counts, and RUNNER GONE when it must be started again

It stops when an arm's run wrote no line (the reason is in benchGHM's output above it), so a broken arm is looked at,
not retried forever. Prints `SERIES DONE` when every arm has its runs. --selftest checks the counting and stopping
with a fake bench: no session, no tokens.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rowsGHM  # noqa: E402  the append-only logs, one file per row

HERE = Path(__file__).resolve().parent
EXAMS = HERE / "exams.txt"
BENCH = HERE / "benchGHM.py"
USAGE = HERE / "usage.txt"


def dead_questions(sheet: str, usage: Path = USAGE) -> tuple[list[str], int]:
    """(the sheet's questions itemsGHM calls dead, how many of its questions it judged). Dead: past runs of every arm
    parted on neither RIGHT nor cost, so another run buys no proof (itemsGHM, 2026-12-14: 197 of 1,690 runs were)."""
    sys.path.insert(0, str(HERE))
    import armsGHM
    import itemsGHM
    try:
        rows = armsGHM.load(usage)
    except OSError:
        return [], 0
    exam = Path(sheet.replace("\\", "/")).name.removesuffix(".toml")
    found = [r for r in itemsGHM.items_report(itemsGHM.item_rows(rows), "", itemsGHM.item_costs(rows)) if r["exam"] == exam]
    return [r["item"] for r in found if r["dead"]], len(found)


def dead_refusal(sheet: str, anyway: bool, usage: Path = USAGE) -> str:
    """'' to go on; else why this series is not run. Every judged question dead: refused unless --anyway. Some: told."""
    dead, judged = dead_questions(sheet, usage)
    if not dead:
        return ""
    names = ", ".join(dead)
    if len(dead) < judged or anyway:
        print(f"seriesGHM: dead by itemsGHM (parts no arms on RIGHT or cost): {names}; its runs buy no proof", flush=True)
        return ""
    return (f"REFUSED: every judged question of {Path(sheet).name} is dead by itemsGHM ({names}): past runs of every arm "
            "parted on neither RIGHT nor cost, so these runs would buy no proof. Harden the question (itemsGHM.py says "
            "how), or add --anyway when a NEW arm is the point")


def count(exams: Path, sheet: str, arms: list[str], since: str) -> dict[str, int]:
    """Finished runs per arm: exams.txt lines after `since` that name the sheet's file and end `| arm <arm>`."""
    name, have = Path(sheet).name, {a: 0 for a in arms}
    try:
        lines = rowsGHM.lines(exams)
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
        lines = rowsGHM.lines(usage)
    except OSError:
        return []
    for line in lines:
        try:
            r = json.loads(line)
        except ValueError:
            continue
        # api_error: a run the API killed is no verdict (armsGHM.load)
        if not isinstance(r, dict) or r.get("stop") == "api_error" or r.get("arm") not in arms or str(r.get("t", "")) <= since \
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
        counted, right, asked, notes, missed = 0, 0, 0, [], {}
        for run in mine:
            late = [r for r in run if str(r.get("late_q", "")).startswith("late")]
            scored = [(r.get("late_verdict") == "RIGHT") for r in late] if late else [(r.get("verdict") == "RIGHT") for r in run]
            comp = sum(int(r.get("compactions") or 0) for r in run)
            void = arm not in ceilings and comp < min_compactions
            notes.append(f"{sum(scored)}/{len(scored)} c{comp}" + (" VOID" if void else ""))
            if not void:
                counted, right, asked = counted + 1, right + sum(scored), asked + len(scored)
                for r in (late or run):
                    if (r.get("late_verdict") if late else r.get("verdict")) != "RIGHT":
                        key = r.get("late_q") if late else r.get("q")
                        missed[key] = missed.get(key, 0) + 1
        table[arm] = (right, asked, counted)
        share = f"{right}/{asked}" if asked else "-"
        out.append(f"{arm}: {share} right over {counted} counted run(s) of {len(mine)}  [{', '.join(notes)}]")
        if missed:
            out.append("    missed: " + ", ".join(f"{q} x{n}" for q, n in sorted(missed.items(), key=lambda kv: -kv[1])))
    short = [a for a, (_, _, n) in table.items() if n < need]
    if short:
        out.append(f"NO VERDICT YET: under {need} counted runs for " + ", ".join(short) + " (rule 2)")
    else:
        best = max(table, key=lambda a: (table[a][0] / table[a][1]) if table[a][1] else -1)
        tied = [a for a in table if table[a][1] and table[a][0] * table[best][1] == table[best][0] * table[a][1]]
        out.append("VERDICT: " + (f"tie at the top: {', '.join(tied)} (the sheet cannot rank them)" if len(tied) > 1
                                  else f"{best} leads"))
    return out, table


def runners(sheet: str, procs: Path = Path("/proc")) -> list[int]:
    """Process ids of series runners for this sheet that are running (not --wait, --status, --grade, --start). A
    tournament runner counts when its file has a series of this sheet: unseen, --status said RUNNER GONE while one
    ran, and --start would have put a second runner on the same sheet (2026-12-13)."""
    name, found = Path(sheet).name, []
    for proc in procs.glob("[0-9]*"):
        try:
            argv = (proc / "cmdline").read_bytes().split(b"\0")
        except OSError:
            continue
        words = [w.decode("utf-8", "replace") for w in argv]
        if not any(w.endswith("seriesGHM.py") for w in words) or {"--wait", "--status", "--grade", "--start"} & set(words) \
                or int(proc.name) == os.getpid():
            continue
        if any(Path(w).name == name for w in words):
            found.append(int(proc.name))
        elif "--tournament" in words and words.index("--tournament") + 1 < len(words):
            try:
                plan = (proc / "cwd" / words[words.index("--tournament") + 1]).read_text(encoding="utf-8")
            except OSError:
                continue
            if any(Path(a.sheet).name == name for a in tournament_series(plan)):
                found.append(int(proc.name))
    return found


def wait_for(counter, alive, timeout: float, step: float = 10.0, sleep=time.sleep, clock=time.monotonic) -> str:
    """Block until the run counts change ("changed"), no runner is left ("gone") or `timeout` seconds pass ("waiting").
    Why: a cloud container is reclaimed while its session sits idle, so a session keeps a long series alive by
    keeping its own turn busy; this is the blocking call it makes, in place of a hand-written sleep loop."""
    first, end = counter(), clock() + timeout
    while clock() < end:
        sleep(min(step, max(0.0, end - clock())))
        if counter() != first:
            return "changed"
        if not alive():
            return "gone"
    return "waiting"


def start(argv: list[str], log: Path) -> int:
    """Launch this series detached from the session (its own process group), output appended to `log`."""
    with log.open("a", encoding="utf-8") as out:
        child = subprocess.Popen([sys.executable, "-u", "-B", str(Path(__file__).resolve()), *argv], stdout=out,
                                 stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
    return child.pid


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
        with usage.open("a", encoding="utf-8") as f:       # an api_error row is no run
            f.write(json.dumps({"t": "2026-06-02T00:00", "arm": "c", "sheet": "x.toml abc", "phase": 1, "stop": "api_error"}) + "\n")
        lines, table = grade(usage, "x.toml", ["a", "c"], "2026-05-01", need=1, min_compactions=1, ceilings=("c",))
        graded = table == {"a": (1, 2, 1), "c": (2, 2, 1)} and "VOID" in lines[0] and lines[1] == "    missed: late-x x1" \
            and lines[-1] == "VERDICT: c leads"
        # wait_for, with a fake clock: counts change on the 3rd look; a runner gone; nothing happening until timeout
        now, looks = [0.0], iter([{"a": 0}, {"a": 0}, {"a": 0}, {"a": 1}])
        tick = lambda seconds: now.__setitem__(0, now[0] + seconds)
        waited = (wait_for(lambda: next(looks), lambda: True, 100, 10, tick, lambda: now[0]),
                  wait_for(lambda: {"a": 0}, lambda: False, 100, 10, tick, lambda: now[0]),
                  wait_for(lambda: {"a": 0}, lambda: True, 25, 10, tick, lambda: now[0]))
        plan = "# t\nseries: --sheet dir/x.toml --arm a --arm b --runs 2 --since 2026-05-01\n"
        block, finished = status(plan, usage, exams)
        once = with_status(plan, block)
        toured = (finished and "  a: 2/2 runs" in block and "DONE:" in block and with_status(once, block) == once
                  and not status(plan.replace("--runs 2", "--runs 3"), usage, exams)[1])
        procs = Path(tmp) / "proc"
        for pid, argv in (("101", ["python", "seriesGHM.py", "--tournament", "t.txt"]),
                          ("102", ["python", "seriesGHM.py", "--tournament", "t.txt", "--status"])):
            (procs / pid).mkdir(parents=True)
            (procs / pid / "cmdline").write_bytes("\0".join(argv).encode() + b"\0")
            (procs / pid / "cwd").mkdir()
            (procs / pid / "cwd" / "t.txt").write_text(plan, encoding="utf-8")
        seen = runners("other/x.toml", procs) == [101] and runners("y.toml", procs) == []
        windows = tournament_series("series: --sheet dir\\x.toml --arm a\n")[0].sheet == "dir/x.toml"
        # a sheet whose one question every arm passes at one price is refused; --anyway runs it; a live one runs
        dead_usage = Path(tmp) / "dead-usage.txt"
        dead_usage.write_text("\n".join(json.dumps({"t": "2026-06-02T00:00", "arm": arm, "model": "m", "sheet": "d.toml s",
                                                    "q": "q", "verdict": "RIGHT", "cost_list_usd": 0.1})
                                        for arm in ("a", "b", "c") for _ in range(4)) + "\n", encoding="utf-8")
        gated = (dead_refusal("dir/d.toml", False, dead_usage).startswith("REFUSED")
                 and dead_refusal("dir/d.toml", True, dead_usage) == ""
                 and dead_refusal("dir/live.toml", False, dead_usage) == "")
        # a tournament hands the flags after `--` (e.g. --plan-stop 0.85) to every bench run; a run that writes nothing stops it
        tour, sat = Path(tmp) / "tour.txt", []
        tour.write_text("series: --sheet dir/zz-selftest-only.toml --arm a --runs 1\n", encoding="utf-8")
        fake = lambda cmd: (sat.append(cmd), subprocess.CompletedProcess(cmd, 0))[1]
        passed = tournament(tour, repo="r", extra=("--plan-stop", "0.85"), sit=fake) == 1 \
            and len(sat) == 1 and sat[0][-4:] == ["--arm", "a", "--plan-stop", "0.85"]
        return gated and passed and seen and windows and graded and toured and waited == ("changed", "gone", "waiting") \
            and (done, order[:3], resumed, stopped, order[3:]) == (0, ["a", "a", "b"], 0, 1, ["broken"])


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
    ap.add_argument("--start", action="store_true", help="launch the series detached and return; output to --log")
    ap.add_argument("--anyway", action="store_true",
                    help="run even when itemsGHM calls every judged question of the sheet dead (a NEW arm is the point)")
    ap.add_argument("--log", default="", help="with --start: where its output goes (default: series-<sheet>.log in the temp folder)")
    ap.add_argument("--status", action="store_true", help="the run counts and whether a runner is alive, then return")
    ap.add_argument("--wait", type=float, metavar="SECONDS",
                    help="block until a run finishes, the runner is gone, or SECONDS pass (keeps a cloud session busy)")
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
        lines = rowsGHM.lines(exams)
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


def tournament(path: Path, run=True, repo: str = ".", extra=(), sit=None) -> int:
    """Rewrite the status; with `run`, sit every series in turn, rewriting the status after each run. `extra` goes to
    every `benchGHM --exam` as is (the flags after `--`, e.g. `--plan-stop 0.85`); `sit` stands in for subprocess.run."""
    sit = sit or subprocess.run
    def write():
        text = path.read_text(encoding="utf-8")
        block, done = status(text)
        path.write_text(with_status(text, block), encoding="utf-8", newline="\n")
        return done
    if write() or not run:
        print(path.read_text(encoding="utf-8").split(STATUS[0])[-1].split(STATUS[1])[0].strip())
        return 0
    for a in tournament_series(path.read_text(encoding="utf-8")):
        refused = dead_refusal(a.sheet, a.anyway)
        if refused:
            print(refused, file=sys.stderr)
            return 2
        def run_one(arm, a=a):
            code = sit([sys.executable, "-B", str(BENCH), "--exam", repo, "--questions", a.sheet,
                        "--model", a.model, "--arm", arm, *extra]).returncode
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
    argv, extra = (sys.argv[1:], [])
    if "--" in argv:
        argv, extra = argv[:argv.index("--")], argv[argv.index("--") + 1:]
    if "--tournament" in argv:
        after = lambda flag: argv[argv.index(flag) + 1] if argv.index(flag) + 1 < len(argv) else None
        file, repo = after("--tournament"), after("--repo") if "--repo" in argv else "."
        if not file or not repo or file.startswith("--") or repo.startswith("--"):
            print("usage: seriesGHM.py --tournament <file> [--status] [--repo <checkout>] [-- <benchGHM --exam flags>]",
                  file=sys.stderr)
            return 2
        return tournament(Path(file), run="--status" not in argv, repo=repo, extra=extra)
    a = parser().parse_args(argv)
    # the records of the checkout examined, not of the folder this file sits in: run from a worktree, --wait read the
    # worktree's own exams.txt and never saw the main checkout's runs finish (2026-12-04)
    bench = Path(a.repo).resolve() / "workshop" / "bench"
    exams, usage = (bench / "exams.txt", bench / "usage.txt") if rowsGHM.exists(bench / "exams.txt") else (EXAMS, USAGE)
    counts = lambda: count(exams, a.sheet, a.arm, a.since)
    if a.start:
        refused = dead_refusal(a.sheet, a.anyway, usage)
        if refused:
            print(refused, file=sys.stderr)
            return 2
        if runners(a.sheet):
            print(f"already running: {runners(a.sheet)}")
            return 0
        log = Path(a.log or Path(tempfile.gettempdir()) / f"series-{Path(a.sheet).stem}.log")
        rest = [w for w in sys.argv[1:] if w not in ("--start",)]
        rest = [w for i, w in enumerate(rest) if not (w == "--log" or (i and rest[i - 1] == "--log"))]
        print(f"started pid {start(rest, log)}; log {log}")
        return 0
    if a.status or a.wait is not None:
        state = wait_for(counts, lambda: bool(runners(a.sheet)), a.wait) if a.wait else ""
        alive = runners(a.sheet)
        done = all(n >= a.runs for n in counts().values())
        print(f"{time.strftime('%m-%dT%H:%M', time.gmtime())} {state + ' ' if state else ''}runs: {counts()} of {a.runs} "
              + ("SERIES DONE" if done else f"runner {alive}" if alive else "RUNNER GONE: relaunch with --start"))
        return 0
    if a.grade:
        lines, _ = grade(usage, a.sheet, a.arm, a.since, a.runs, a.min_compactions, tuple(a.ceiling))
        print("\n".join(lines))
        return 0
    refused = dead_refusal(a.sheet, a.anyway, usage)
    if refused:
        print(refused, file=sys.stderr)
        return 2
    def run_one(arm):
        return subprocess.run([sys.executable, "-B", str(BENCH), "--exam", a.repo, "--questions", a.sheet,
                               "--model", a.model, "--arm", arm, *extra]).returncode
    return series(a.sheet, a.arm, a.runs, a.since, run_one, exams, say=lambda s: print(s, flush=True))


if __name__ == "__main__":
    sys.exit(main())

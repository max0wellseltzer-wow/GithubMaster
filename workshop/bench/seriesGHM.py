"""Run an exam series that survives restarts: N runs of one sheet per arm, picked up where it left off.

Why (2026-12-02, compaction exam rounds 4-7): a cloud container is reclaimed when its session sits idle, and every
process dies with it, `setsid` and `nohup` included. A long series started in the background died again and again.
This runner keeps no state of its own: each launch counts the runs each arm already has in exams.txt (one line per
finished run; a run killed midway writes none) and runs the arm with the fewest, one run at a time, until every arm
has --runs. Relaunching it after a restart is all a session has to do.

    python workshop/bench/seriesGHM.py --sheet <exam.toml> --arm A --arm B --runs 5 [--since 2026-12-02T04:50]
        [--model sonnet] [-- more benchGHM --exam flags]      only runs of --model count toward --runs
    python workshop/bench/seriesGHM.py --grade --sheet <exam.toml> --arm A --arm B [--runs 5] [--since ...]
        [--min-compactions 1 --ceiling A]      the grade by code: per arm, runs counted, score, compactions a run,
        [--model haiku]                        and VERDICT or NO VERDICT YET (rule 2: five counted runs an arm).
                                               With --model, that model's runs only; with none, every model's runs
                                               as one arm: the first line names the models read, and says MODELS
                                               POOLED when there are two or more
    python workshop/bench/seriesGHM.py --tournament workshop/bench/tournaments/open/<file>.txt [--status] [--repo R] [-- flags]
                                               every `series:` line of a tournament file in turn, its status block
                                               rewritten after each run; --status only rewrites the block
    python workshop/bench/seriesGHM.py --tournament <file> --cap 70
                                               paid runs: every run bills the API key in CONSOLE_API_KEY (or
                                               ANTHROPIC_API_KEY), never the plan, and none starts once the
                                               tournament's spend plus the next run's price would pass $70 (exit 3).
                                               No key: refused before any run. A series line counts only its --model.

In a cloud session, keep the session's turn busy while it runs, or the container is reclaimed: a scheduled check-in
alone wakes a fresh container with the runner dead. The three calls that do it, with the same --sheet, --arm and
--model flags:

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
import re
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


def count(exams: Path, sheet: str, arms: list[str], since: str, model: str = "") -> dict[str, int]:
    """Finished runs per arm: exams.txt lines after `since` that name the sheet's file and end `| arm <arm>`; with
    `model`, only lines of that model (third cell), so one sheet can run on two models in one tournament."""
    name, have = Path(sheet).name, {a: 0 for a in arms}
    try:
        lines = rowsGHM.lines(exams)
    except OSError:
        return have
    for line in lines:
        cells = [c.strip() for c in line.split("|")]
        if len(cells) < 2 or cells[0] <= since or not any(c.split(" ")[0] == name for c in cells) \
                or (model and (len(cells) < 3 or cells[2] != model)):
            continue
        arm = cells[-1][4:] if cells[-1].startswith("arm ") else None
        if arm in have:
            have[arm] += 1
    return have


def series(sheet: str, arms: list[str], runs: int, since: str, run_one, exams: Path = EXAMS, say=print,
           model: str = "", allow=None) -> int:
    """0 when every arm has `runs` runs; 1 when an arm's run wrote no line; 3 when `allow(arm)` names a reason not to
    start the next run (the dollar cap). `run_one(arm)` runs one exam."""
    while True:
        have = count(exams, sheet, arms, since, model)
        say(f"{time.strftime('%m-%dT%H:%M', time.gmtime())} runs so far: {have}")
        short = [a for a in arms if have[a] < runs]
        if not short:
            say(f"=== SERIES DONE {time.strftime('%m-%dT%H:%M', time.gmtime())}")
            return 0
        arm = min(short, key=lambda a: (have[a], arms.index(a)))
        held = allow(arm) if allow else ""
        if held:
            say(f"=== {held}")
            return 3
        say(f"=== run {have[arm] + 1} of {runs} for {arm}")
        code = run_one(arm)
        if count(exams, sheet, arms, since, model)[arm] == have[arm]:
            say(f"=== {arm} wrote no run (exit {code}); stopping so a person can look")
            return 1


def series_runs(usage: Path, sheet: str, arms: list[str], since: str, model: str = "") -> list[list[dict]]:
    """usage.txt rows of the sheet after `since`, cut into runs. A run is a stretch of rows of one arm; a build exam's
    rows carry `phase` (1, 2, 3 ... per turn), so a phase that does not rise starts the next run of the same arm; a
    question sheet's rows carry none, so there a question the run has already asked does."""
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
                or str(r.get("sheet", "")).split(" ")[0] != name or (model and r.get("model") != model):
            continue
        if prev is None or r["arm"] != prev["arm"] or ("phase" in r and r["phase"] <= prev.get("phase", 0)) \
                or ("phase" not in r and any(r.get("q") == x.get("q") for x in runs[-1])):
            runs.append([])
        runs[-1].append(r)
        prev = r
    return runs


def grade(usage: Path, sheet: str, arms: list[str], since: str, need: int = 5, min_compactions: int = 0,
          ceilings: tuple = (), model: str = "") -> tuple[list[str], dict]:
    """The series' grade, by code: per arm, its runs, how many count, the score and the compactions of each run.
    The score is the late questions (rows with `late_q`) where the sheet has them, else every row's verdict.
    A run of an arm not in `ceilings` with fewer than `min_compactions` compactions is void (it says nothing about
    compaction). Only runs of the newest version count (the sheet's text and the arm's pieces, as nextGHM reads them): an
    older one measured something else. Returns the report's lines and {arm: (right, asked, counted runs)}."""
    out, table, older = [], {}, {}
    version = lambda run: (run[0].get("sheet"), run[0].get("pieces_sha") or "")  # noqa: E731
    for arm in arms:
        mine = [run for run in series_runs(usage, sheet, [arm], since, model) if run[0]["arm"] == arm]
        counted, right, asked, notes, missed = 0, 0, 0, [], {}
        for run in mine:
            late = [r for r in run if str(r.get("late_q", "")).startswith("late")]
            scored = [(r.get("late_verdict") == "RIGHT") for r in late] if late else [(r.get("verdict") == "RIGHT") for r in run]
            comp = sum(int(r.get("compactions") or 0) for r in run)
            void = arm not in ceilings and comp < min_compactions
            old = version(run) != version(mine[-1])
            older[arm] = str(run[-1].get("t")) if old else older.get(arm)
            notes.append(f"{sum(scored)}/{len(scored)} c{comp}" + (" VOID" if void else "") + (" OLDER" if old else ""))
            if not void and not old:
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
        out.append(f"NO VERDICT YET: under {need} counted runs for " + ", ".join(short) + " (rule 2)"
                   + "".join(f"; {a} has runs of older pieces or an older sheet: buy the missing with --arm {a} --since {older[a]}"
                             for a in short if older.get(a)))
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
        asked = Path(tmp) / "asked.txt"                     # a question sheet's rows have no phase: 3 runs of 2 questions
        asked.write_text("\n".join(json.dumps({"t": "2026-06-02T00:00", "arm": "a", "sheet": "x.toml abc", "q": q, "verdict": v})
                                   for q, v in (("q1", "RIGHT"), ("q2", "WRONG")) * 3) + "\n", encoding="utf-8")
        graded = graded and grade(asked, "x.toml", ["a"], "", need=3)[1] == {"a": (3, 6, 3)}
        # runs of older pieces do not count toward the verdict, and the line says how to buy the missing ones
        mixed = Path(tmp) / "mixed.txt"
        mixed.write_text("\n".join(json.dumps({"t": f"2026-06-0{i}T00:00", "arm": "a", "sheet": "x.toml abc", "q": "q1",
                                               "verdict": v, "pieces_sha": sha})
                                   for i, (v, sha) in enumerate((("WRONG", "old"), ("RIGHT", "new"), ("RIGHT", "new")), 1)) + "\n",
                         encoding="utf-8")
        said, table = grade(mixed, "x.toml", ["a"], "", need=3)
        graded = graded and table == {"a": (2, 2, 2)} and said[-1].endswith("--arm a --since 2026-06-01T00:00") \
            and grade(mixed, "x.toml", ["a"], "", need=2)[0][-1] == "VERDICT: a leads"
        # wait_for, with a fake clock: counts change on the 3rd look; a runner gone; nothing happening until timeout
        now, looks = [0.0], iter([{"a": 0}, {"a": 0}, {"a": 0}, {"a": 1}])
        tick = lambda seconds: now.__setitem__(0, now[0] + seconds)
        waited = (wait_for(lambda: next(looks), lambda: True, 100, 10, tick, lambda: now[0]),
                  wait_for(lambda: {"a": 0}, lambda: False, 100, 10, tick, lambda: now[0]),
                  wait_for(lambda: {"a": 0}, lambda: True, 25, 10, tick, lambda: now[0]))
        plan = "# t\nseries: --sheet dir/x.toml --model m --arm a --arm b --runs 2 --since 2026-05-01\n"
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
        # one sheet on two models: each model counts only its own runs
        exams.write_text("2026-06-02T00:00 | r | sonnet | 1/1 right | $1.00 | m.toml abc | arm k\n"
                         "2026-06-02T00:01 | r | opus | 1/1 right | $4.00 | m.toml abc | arm k\n"
                         "2026-06-02T00:02 | r | opus | 1/1 right | $6.00 | m.toml abc | arm k\n", encoding="utf-8")
        modelled = (count(exams, "m.toml", ["k"], "", "opus") == {"k": 2} and count(exams, "m.toml", ["k"], "") == {"k": 3}
                    and run_price("m.toml", "opus", "k", exams) == 5.0 and run_price("m.toml", "opus", "new", exams) == 5.0
                    and run_price("m.toml", "haiku", "k", exams) == round(5 * 11 / 3, 4)
                    and run_price("none.toml", "opus", "k", exams) == FIRST_RUN)
        # main() hands --model on. --grade reads only the --model typed; with none typed it reads every model and its first
        # line says they are pooled. --status and the runner count only the lines of --model (here 1 sonnet, 2 opus)
        two = Path(tmp) / "two" / "workshop" / "bench"
        two.mkdir(parents=True)
        (two / "exams.txt").write_text(exams.read_text(encoding="utf-8"), encoding="utf-8")
        (two / "usage.txt").write_text("\n".join(json.dumps({"t": f"2026-06-0{i}T00:00", "arm": "k", "model": m, "sheet": "m.toml abc",
                                                             "q": "q", "phase": 1, "verdict": v})
                                                 for i, (m, v) in enumerate((("haiku", "WRONG"), ("haiku", "WRONG"), ("sonnet", "RIGHT")), 1))
                                       + "\n", encoding="utf-8")
        def main_says(*flags):
            import contextlib
            import io
            # no exam can start from here: a run main() would buy is counted in the last line, not sat
            kept, begun = (sys.argv, subprocess.run), []
            sys.argv = ["seriesGHM.py", "--repo", str(Path(tmp) / "two"), "--sheet", "m.toml", "--arm", "k", *flags]
            subprocess.run = lambda cmd, **kw: (begun.append(cmd), subprocess.CompletedProcess(cmd, 1))[1]
            try:
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    main()
            finally:
                sys.argv, subprocess.run = kept
            return out.getvalue().splitlines() + [f"exams begun: {len(begun)}"]
        graded_as = lambda *flags: main_says("--grade", "--runs", "1", *flags)
        one, other, none, pooled = graded_as("--model", "haiku"), graded_as("--model=sonnet"), graded_as("--model", "opus"), graded_as()
        modelled = (modelled and one[0] == "model haiku only: haiku 2 run(s)" and one[1].startswith("k: 0/2 right over 2 counted run(s) of 2")
                    and other[0] == "model sonnet only: sonnet 1 run(s)" and other[1].startswith("k: 1/1 right over 1 counted run(s) of 1")
                    and none[0] == "model opus only: no runs" and none[1].startswith("k: - right over 0 counted run(s) of 0")
                    and pooled[0].startswith("MODELS POOLED, each arm's runs graded as one: haiku 2 run(s), sonnet 1 run(s)")
                    and pooled[1].startswith("k: 1/3 right over 3 counted run(s) of 3"))
        counted = lambda *flags: main_says("--status", "--runs", "2", *flags)[0].split(" ", 1)[-1]
        ran = main_says("--runs", "2", "--model", "opus")
        modelled = (modelled and counted("--model", "opus") == "runs: {'k': 2} of 2 SERIES DONE"
                    and counted("--model", "haiku").startswith("runs: {'k': 0} of 2 ")
                    and counted().startswith("runs: {'k': 1} of 2 ")                 # no --model: the runner's own, sonnet
                    and len(ran) == 3 and ran[0].endswith(" runs so far: {'k': 2}") and ran[1].startswith("=== SERIES DONE")
                    and ran[2] == "exams begun: 0")
        # --cap: no key refuses before any run; a key bills it (and no oauth token rides along); the cap stops the run
        # whose price would pass it, with exit 3
        paid_usage = Path(tmp) / "paid-usage.txt"
        paid_usage.write_text(json.dumps({"t": "2026-06-02T00:01", "arm": "k", "model": "opus", "sheet": "m.toml abc",
                                          "q": "q", "cost_list_usd": 10.0}) + "\n", encoding="utf-8")
        paid, envs, checks = Path(tmp) / "paid.txt", [], []
        paid.write_text("series: --sheet dir/m.toml --model opus --arm k --runs 5 --since 2026-06-01\n", encoding="utf-8")
        def fake_paid(cmd, env=None, **kw):
            if "-p" in cmd:                       # the key check
                checks.append(env["ANTHROPIC_API_KEY"])
                return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps({"is_error": False, "subtype": "success",
                                                                               "result": "OK"}))
            envs.append(env)
            with exams.open("a", encoding="utf-8") as f:
                f.write("2026-06-03T00:00 | r | opus | 1/1 right | $5.00 | m.toml abc | arm k\n")
            with paid_usage.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"t": "2026-06-03T00:00", "arm": "k", "model": "opus", "sheet": "m.toml abc",
                                    "q": "q", "cost_list_usd": 4.0, "helpers_usd": 1.0}) + "\n")
            return subprocess.CompletedProcess(cmd, 0)
        no_key = tournament(paid, cap=20, environ={"PATH": "x"}, sit=fake_paid, usage=paid_usage, exams=exams) == 2 \
            and envs == [] and paid_env({"CONSOLE_API_KEY": "k", "CLAUDE_CODE_REMOTE": "true"})[0] is None
        refusing = lambda cmd, env=None, **kw: subprocess.CompletedProcess(cmd, 1, stdout=json.dumps(
            {"is_error": True, "subtype": "success", "result": "Credit balance is too low",
             "usage": {"output_tokens": 0}}))
        broke = tournament(paid, cap=20, environ={"CONSOLE_API_KEY": "sk-test", "PATH": os.environ.get("PATH", "")},
                           sit=refusing, usage=paid_usage, exams=exams) == 2
        capped = tournament(paid, cap=20, environ={"CONSOLE_API_KEY": "sk-test", "CLAUDE_CODE_OAUTH_TOKEN": "t",
                                                   "PATH": os.environ.get("PATH", "")},
                            sit=fake_paid, usage=paid_usage, exams=exams, extra=("--model-x",)) == 3
        billed = (len(envs) == 2 and envs[0]["ANTHROPIC_API_KEY"] == "sk-test" and "CLAUDE_CODE_OAUTH_TOKEN" not in envs[0]
                  and spent(tournament_series(paid.read_text(encoding="utf-8")), paid_usage) == 20.0)
        return purse_selftest() and modelled and no_key and broke and checks == ["sk-test"] and capped and billed and gated and passed and seen and windows and graded and toured and waited == ("changed", "gone", "waiting") \
            and (done, order[:3], resumed, stopped, order[3:]) == (0, ["a", "a", "b"], 0, 1, ["broken"])


def fooled_graders(vault: Path = HERE.parent / "vaults" / "wayfinder" / "first-whole-preset") -> tuple[list[str], int]:
    """(the exams' hidden graders that call a file RIGHT when it only ends the grade early, how many were tried). Every
    program a grader names is replaced by `raise SystemExit(0)`: imported into the grader, it ended nine of ten graders
    with exit 0, which the bench reads as RIGHT (2026-12-24)."""
    fooled, tried = [], 0
    for grader in sorted(vault.glob("*/hidden_test_*.py")):
        beside = [*grader.parent.glob("hidden_test_*.py"), vault / "read-task" / "hidden_test_rent_csv.py"]
        named = {p for g in beside for p in re.findall(r"(?:loadout|workshop)/[\w./-]+\.py", g.read_text(encoding="utf-8"))}
        part = re.search(r'PARTS = (?:set\(sys\.argv\[1:\]\) or )?\{"(\w+)"', grader.read_text(encoding="utf-8"))
        if grader.name == "hidden_test_momentum.py":       # a pytest file of another repo: pytest itself says how it ended
            continue
        with tempfile.TemporaryDirectory(prefix="graders-") as tmp:
            for g in beside:
                (Path(tmp) / g.name).write_bytes(g.read_bytes())
            for name in named:
                (Path(tmp) / name).parent.mkdir(parents=True, exist_ok=True)
                (Path(tmp) / name).write_text("raise SystemExit(0)\n", encoding="utf-8")
            done = subprocess.run([sys.executable, "-B", grader.name, *([part.group(1)] if part else [])], cwd=tmp,
                                  capture_output=True, stdin=subprocess.DEVNULL, timeout=120)
        tried += 1
        fooled += [grader.name] if done.returncode == 0 else []
    return fooled, tried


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


def costs(exams: Path, sheet: str, arm: str, since: str, model: str = "") -> list:
    name, out = Path(sheet).name, []
    try:
        lines = rowsGHM.lines(exams)
    except OSError:
        return out
    for line in lines:
        cells = [c.strip() for c in line.split(" | ")]
        if cells and cells[0] > since and any(c.startswith(name) for c in cells) and cells[-1] == "arm " + arm \
                and (not model or (len(cells) > 2 and cells[2] == model)):
            out += [c for c in cells if c.startswith("$")]
    return out


def status(text: str, usage: Path = USAGE, exams: Path = EXAMS) -> tuple:
    """(the status block, every series done?) from usage.txt and exams.txt: nothing in it is typed by hand."""
    lines, done, open_ = [STATUS[0], "status at " + time.strftime("%Y-%m-%dT%H:%M", time.gmtime()) + "Z"], True, False
    for a in tournament_series(text):
        have = count(exams, a.sheet, a.arm, a.since, a.model)
        done = done and all(have[arm] >= a.runs for arm in a.arm)
        lines.append(f"{Path(a.sheet).name} ({a.model}, {a.runs} runs an arm, since {a.since or 'ever'}):")
        for arm in a.arm:
            runs = [run for run in series_runs(usage, a.sheet, [arm], a.since, a.model) if run[0]["arm"] == arm]
            lines.append(f"  {arm}: {have[arm]}/{a.runs} runs; checks {', '.join(run_checks(r) for r in runs) or '-'};"
                         f" cost {', '.join(costs(exams, a.sheet, arm, a.since, a.model)) or '-'}")
        lines += ["  " + line for line in grade(usage, a.sheet, a.arm, a.since, a.runs, a.min_compactions,
                                                tuple(a.ceiling), a.model)[0][-1:]]
        open_ = open_ or "NO VERDICT YET" in lines[-1]
    lines.append("DONE: every run is in, but a line above says NO VERDICT YET and why: that first" if done and open_ else
                 "DONE: write the verdict block in PROOF.md, then git mv this file to tournaments/done/"
                 if done else "OPEN: resume with python -B workshop/bench/seriesGHM.py --tournament <this file>")
    return "\n".join(lines + [STATUS[1]]), done


def with_status(text: str, block: str) -> str:
    if STATUS[0] in text and STATUS[1] in text:
        return text[:text.index(STATUS[0])] + block + text[text.index(STATUS[1]) + len(STATUS[1]):]
    return text.rstrip("\n") + "\n\n" + block + "\n"


# ------------------------------------------------------------------ paid runs (--cap)
# Max, 2026-12-19: spend a Claude Platform credit grant on bench runs. The runs bill an API key, never the plan, and
# stop before a dollar cap. Cloud sessions refuse a key of another organization (403 from api.anthropic.com), so a
# capped tournament runs on Max's PC.
KEY_VARS = ("CONSOLE_API_KEY", "ANTHROPIC_API_KEY")     # fleetGHM's name first, then the CLI's own
NOT_THE_KEY = ("ANTHROPIC_AUTH_TOKEN", "CLAUDE_CODE_OAUTH_TOKEN", "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX",
               "ANTHROPIC_BASE_URL")                   # each would bill something other than the key
FIRST_RUN = 5.0                                         # $ guessed for a run of a sheet no model has a price for


def paid_env(environ) -> tuple:
    """(the env every bench run gets so it bills the API key, '') or (None, why nothing may start)."""
    if environ.get("CLAUDE_CODE_REMOTE") == "true":
        return None, ("REFUSED: this is a Claude Code cloud session. The API refuses the Platform key from here (403), "
                      "yet `claude -p` with that key still answered (2026-12-19): the session's own sign-in carried it, "
                      "so the credit would not be what pays. Run it on your own PC.")
    key = next((environ[v] for v in KEY_VARS if environ.get(v)), "")
    if not key:
        return None, ("REFUSED: --cap spends API credits, and no key is set, so every run would bill the plan instead. "
                      "Set CONSOLE_API_KEY (or ANTHROPIC_API_KEY) to the Platform key first.")
    env = {k: v for k, v in environ.items() if k not in NOT_THE_KEY}
    env.update(ANTHROPIC_API_KEY=key, ANTHROPIC_BASE_URL="https://api.anthropic.com")
    return env, ""


class Purse:
    """One book of paid sessions that makes a cap a TOTAL: across restarts, clones, days and crashes (2026-12-24: the
    evolver's `--cap 120` started from $0 at every launch). A session first writes down the most it may cost, which is
    also its --max-budget-usd; when it ends, the line is settled to what it did cost. One that never reports a price
    (killed, timed out) stays charged in full, and a line that cannot be read counts as a whole session. The CLI looks
    at its budget between turns, so MARGIN of the cap is never handed out: it pays for a last turn that runs over."""
    MARGIN, LEAST, EACH = 2.0, 0.05, 5.0     # $ held back; too little to start on; the most one session may be given

    def __init__(self, path, cap: float, each: float = EACH):
        self.path, self.cap, self.each = Path(path), float(cap), float(each)

    @classmethod
    def of(cls, environ):
        """The purse the environment names (GHM_PURSE, GHM_PURSE_CAP and, for one session's most, GHM_PURSE_EACH), else
        None. One with no cap raises."""
        if not environ.get("GHM_PURSE"):
            return None
        return cls(environ["GHM_PURSE"], environ["GHM_PURSE_CAP"], environ.get("GHM_PURSE_EACH") or cls.EACH)

    def rows(self) -> dict:
        """{id: its last line}."""
        found = {}
        text = self.path.read_text(encoding="utf-8", errors="replace") if self.path.is_file() else ""
        for n, line in enumerate(text.splitlines()):
            if line.strip():
                try:
                    row = json.loads(line)
                    row["usd"] = max(0.0, float(row["usd"]))
                    found[row["id"]] = row
                except (ValueError, KeyError, TypeError):
                    found[f"unreadable-{n}"] = {"usd": self.EACH}
        return found

    def total(self) -> float:
        return round(sum(r["usd"] for r in self.rows().values()), 4)

    def left(self) -> float:
        """What may still be handed out."""
        return round(self.cap - self.MARGIN - self.total(), 4)

    def write(self, row: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(row) + "\n")
            f.flush()
            os.fsync(f.fileno())

    def take(self, what: str, most: float | None = None) -> tuple | None:
        """(id, dollars) for one session, already written down; None when the cap is reached. A lock file keeps two
        runners from handing out the same dollars."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        lock, until = self.path.with_name(self.path.name + ".lock"), time.time() + 20
        while True:
            try:
                os.close(os.open(lock, os.O_CREAT | os.O_EXCL))
                break
            except OSError:                     # held (on Windows also PermissionError, while it is being deleted)
                if time.time() > until:
                    raise SystemExit(f"REFUSED: {lock} is held. If no paid run is going, delete that file.") from None
                time.sleep(0.1)
        try:
            usd = round(min(self.each if most is None else most, self.left()), 4)
            if usd < self.LEAST:
                return None
            name = f"{time.strftime('%Y%m%dT%H%M%S', time.gmtime())}-{os.urandom(4).hex()}"
            self.write({"id": name, "what": what, "usd": usd, "state": "held"})
            return name, usd
        finally:
            lock.unlink(missing_ok=True)

    def settle(self, name: str, usd, session: str | None = None, helpers: float = 0.0) -> None:
        """What the session did cost. None: not known, so it stays charged in full. A resumed session reports its whole
        life's cost, so what this book already holds for that session is taken off."""
        if usd is None:
            return
        rows, usd = self.rows(), float(usd)
        before = max((float(r.get("so_far") or 0) for r in rows.values() if session and r.get("session") == session),
                     default=0.0)
        self.write({**rows.get(name, {"id": name}), "usd": round(max(0.0, usd - before) + helpers, 6), "state": "paid",
                    **({"session": session, "so_far": usd} if session else {})})


def purse_selftest() -> bool:
    with tempfile.TemporaryDirectory() as tmp:
        book = Path(tmp) / "new" / "book.jsonl"
        purse = Purse(book, 10)                                   # $8 to hand out, $2 held back
        one, usd = purse.take("a")
        held = usd == 5.0 and purse.total() == 5.0 and purse.left() == 3.0
        purse.settle(one, 1.5, "s1")
        late, _ = purse.take("a, resumed")
        purse.settle(late, 2.0, "s1", helpers=0.25)               # its whole life: $0.50 of it is this turn's
        settled = purse.total() == 2.25
        purse.settle(purse.take("killed")[0], None)               # no price: charged in full, also for a later process
        again = Purse(book, 10)
        kept = again.total() == 7.25 and again.take("last")[1] == 0.75 and again.take("none left") is None
        with book.open("a", encoding="utf-8") as f:
            f.write('{"id": "torn", "us\n')
        torn = again.total() == 13.0 and Purse(book, 20).left() == 5.0
        named = Purse.of({}) is None and Purse.of({"GHM_PURSE": str(book), "GHM_PURSE_CAP": "20"}).left() == 5.0
        small = Purse.of({"GHM_PURSE": str(Path(tmp) / "small.jsonl"), "GHM_PURSE_CAP": "20", "GHM_PURSE_EACH": "1.0"})
        named = named and small.take("a")[1] == 1.0 and small.take("b", 1.5)[1] == 1.5
        # with a purse its book, not the tournament's own rows, decides whether the next run ($5, no history) starts
        a, none = argparse.Namespace(sheet="none.toml", model="haiku"), Path(tmp) / "none.txt"
        gate = all(bool(cap_check(cap, [], a, none, none, lambda text: None, Purse(book, cap))("k")) == stops
                   for cap, stops in ((20, False), (19, True)))
        return held and settled and kept and torn and named and gate


def spent(plans: list, usage: Path = USAGE) -> float:
    """Dollars the tournament's own runs cost so far: usage rows of its sheets, models and arms after each `since`."""
    total = 0.0
    try:
        lines = rowsGHM.lines(usage)
    except OSError:
        return total
    for line in lines:
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if isinstance(r, dict) and any(r.get("arm") in a.arm and r.get("model") == a.model and str(r.get("t", "")) > a.since
                                       and str(r.get("sheet", "")).split(" ")[0] == Path(a.sheet).name for a in plans):
            total += float(r.get("cost_list_usd") or 0) + float(r.get("helpers_usd") or 0)
    return round(total, 4)


def run_price(sheet: str, model: str, arm: str, exams: Path = EXAMS) -> float:
    """What the next run should cost: the mean of the arm's last 3 runs of the sheet on the model (exams.txt `$`), else
    of any arm's on the model, else 5x any model's (the dearest model is about 5x the cheapest), else FIRST_RUN."""
    name, mine, model_any, sheet_any = Path(sheet).name, [], [], []
    try:
        lines = rowsGHM.lines(exams)
    except OSError:
        lines = []
    for line in lines:
        cells = [c.strip() for c in line.split(" | ")]
        price = next((c for c in cells if c.startswith("$")), "")
        if len(cells) < 3 or not price or not any(c.split(" ")[0] == name for c in cells):
            continue
        try:
            dollars = float(price[1:].replace(",", ""))
        except ValueError:
            continue
        sheet_any.append(dollars)
        if cells[2] == model:
            model_any.append(dollars)
            if cells[-1] == "arm " + arm:
                mine.append(dollars)
    for found, times in ((mine[-3:], 1), (model_any[-3:], 1), (sheet_any[-3:], 5)):
        if found:
            return round(times * sum(found) / len(found), 4)
    return FIRST_RUN


def key_works(env: dict, sit) -> str:
    """'' when one tiny haiku call through the key answers (about $0.001), else why no run may start: no `claude` on
    PATH, a key the API refuses, or a credit that does not cover Claude Code. Asked once, before the first paid run."""
    import shutil
    claude = shutil.which("claude", path=env.get("PATH")) if sit is subprocess.run else "claude"   # a fake sit: none needed
    if not claude:
        return "REFUSED: no `claude` command on PATH; install Claude Code first (the bench runs every exam through it)."
    # from an empty folder: a repo's own hooks and settings would spend the one turn (2026-12-19); on Windows the folder
    # can still be held by claude's child processes when the call returns (WinError 32, 2026-12-23): left, not fatal
    try:
        with tempfile.TemporaryDirectory(prefix="keycheck-", ignore_cleanup_errors=True) as bare:
            done = sit([claude, "-p", "Reply with the single word OK.", "--model", "haiku", "--max-turns", "2",
                        "--output-format", "json"], env=env, capture_output=True, text=True, timeout=180,
                       stdin=subprocess.DEVNULL, cwd=bare)
    except (OSError, subprocess.TimeoutExpired) as e:
        return f"REFUSED: the key check could not run ({e}); nothing was spent."
    try:
        reply = json.loads(done.stdout or "{}")
    except ValueError:
        reply = {"is_error": True, "result": (done.stdout or "")[-300:]}
    # the API answered (the key and the credit work): a clean reply, or a turn limit, reached only after a reply
    answered = (reply.get("subtype") == "success" and not reply.get("is_error")) or reply.get("subtype") == "error_max_turns"
    if not answered:
        said = str(reply.get("result") or done.stderr or "no answer")[-300:].strip()
        return (f"REFUSED: the key check failed, so no run started: {said}\n"
                "If it names credit or billing, the credit does not cover Claude Code runs; if it names the key, "
                "set CONSOLE_API_KEY again from platform.claude.com (Settings, API keys).")
    print(f"--- key check: OK (${float(reply.get('total_cost_usd') or 0):.4f})", flush=True)
    return ""


def cap_check(cap: float, plans: list, a, usage: Path = USAGE, exams: Path = EXAMS, say=print, purse=None):
    """allow(arm) for series(): '' while spent + the next run's price stays within the cap, else CAP REACHED. With a
    purse, spent is all its book holds, and the margin it keeps back is not for runs."""
    def allow(arm):
        now, next_run = purse.total() if purse else spent(plans, usage), run_price(a.sheet, a.model, arm, exams)
        if now + next_run > cap - (purse.MARGIN if purse else 0):
            return (f"CAP REACHED: ${now:.2f} spent of ${cap:.2f}; the next run ({arm} on {Path(a.sheet).name}, {a.model})"
                    f" would cost about ${next_run:.2f}. Nothing more started.")
        say(f"--- money: ${now:.2f} spent of ${cap:.2f}; next run about ${next_run:.2f}")
        return ""
    return allow


def tournament(path: Path, run=True, repo: str = ".", extra=(), sit=None, cap: float | None = None,
               environ=None, usage: Path = USAGE, exams: Path = EXAMS) -> int:
    """Rewrite the status; with `run`, sit every series in turn, rewriting the status after each run. `extra` goes to
    every `benchGHM --exam` as is (the flags after `--`, e.g. `--plan-stop 0.85`); `sit` stands in for subprocess.run.
    With `cap` (dollars) every run bills the API key in `environ` (paid_env); none starts once the tournament's spend
    plus the next run's price would pass the cap (exit 3), and the plan's own stop is lifted (--plan-stop 99)."""
    sit = sit or subprocess.run
    env, say = None, lambda s: print(s, flush=True)
    if cap is not None and run:
        env, why = paid_env(os.environ if environ is None else environ)
        if why:
            print(why, file=sys.stderr)
            return 2
        why = key_works(env, sit)
        if why:
            print(why, file=sys.stderr)
            return 2
        extra = tuple(extra) + (() if "--plan-stop" in extra else ("--plan-stop", "99"))
    def write():
        text = path.read_text(encoding="utf-8")
        block, done = status(text, usage, exams)
        path.write_text(with_status(text, block), encoding="utf-8", newline="\n")
        return done
    if write() or not run:
        print(path.read_text(encoding="utf-8").split(STATUS[0])[-1].split(STATUS[1])[0].strip())
        return 0
    plans = tournament_series(path.read_text(encoding="utf-8"))
    for a in plans:
        refused = dead_refusal(a.sheet, a.anyway, usage)
        if refused:
            print(refused, file=sys.stderr)
            return 2
        def run_one(arm, a=a):
            cmd = [sys.executable, "-B", str(BENCH), "--exam", repo, "--questions", a.sheet, "--model", a.model,
                   "--arm", arm, *extra]
            code = (sit(cmd, env=env) if env is not None else sit(cmd)).returncode
            write()
            return code
        allow = cap_check(cap, plans, a, usage, exams, say, Purse.of(env)) if cap is not None else None
        stopped = series(a.sheet, a.arm, a.runs, a.since, run_one, exams, say, a.model, allow)
        if stopped:
            write()
            return stopped
    write()
    print("=== TOURNAMENT DONE: " + path.as_posix())
    return 0


def main() -> int:
    if "--selftest" in sys.argv:
        fooled, tried = fooled_graders()
        print("\n".join(f"{name}: a file that ends the grade early is graded RIGHT" for name in fooled) or f"{tried} graders not fooled")
        ok = selftest() and tried >= 10 and not fooled
        print("SERIES OK" if ok else "SERIES FAILED")
        return 0 if ok else 1
    argv, extra = (sys.argv[1:], [])
    if "--" in argv:
        argv, extra = argv[:argv.index("--")], argv[argv.index("--") + 1:]
    if "--tournament" in argv:
        after = lambda flag: argv[argv.index(flag) + 1] if argv.index(flag) + 1 < len(argv) else None
        file, repo = after("--tournament"), after("--repo") if "--repo" in argv else "."
        cap = after("--cap") if "--cap" in argv else None
        try:
            cap = None if cap is None else float(cap.lstrip("$"))
        except ValueError:
            cap = -1.0
        if not file or not repo or file.startswith("--") or repo.startswith("--") or (cap is not None and cap <= 0):
            print("usage: seriesGHM.py --tournament <file> [--status] [--repo <checkout>] [--cap DOLLARS]"
                  " [-- <benchGHM --exam flags>]", file=sys.stderr)
            return 2
        return tournament(Path(file), run="--status" not in argv, repo=repo, extra=extra, cap=cap)
    a = parser().parse_args(argv)
    # the records of the checkout examined, not of the folder this file sits in: run from a worktree, --wait read the
    # worktree's own exams.txt and never saw the main checkout's runs finish (2026-12-04)
    bench = Path(a.repo).resolve() / "workshop" / "bench"
    exams, usage = (bench / "exams.txt", bench / "usage.txt") if rowsGHM.exists(bench / "exams.txt") else (EXAMS, USAGE)
    # only runs of --model count, as in a tournament's series line: the runner buys on that model (default sonnet).
    # Until 2026-12-26 every model's runs counted: `--status --runs 6 --model opus` on headroom-exam read "runs: {'bare':
    # 35} of 6 SERIES DONE" from 25 haiku and 10 sonnet runs, and a runner with those flags would have bought no opus run
    counts = lambda: count(exams, a.sheet, a.arm, a.since, a.model)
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
        # Only the --model typed is graded. Until 2026-12-26 the flag was taken and not used: headroom-exam's bare read
        # "35 counted runs" for haiku, sonnet and opus alike (25 haiku runs, 10 sonnet, none opus). The flag's default
        # (sonnet) is for buying runs, so with none typed every model is still read, and the first line says which.
        typed = parser()
        typed.set_defaults(model="")
        model, seen = typed.parse_args(argv).model, {}
        for arm in a.arm:
            for run in series_runs(usage, a.sheet, [arm], a.since, model):
                seen[str(run[0].get("model"))] = seen.get(str(run[0].get("model")), 0) + 1
        said = ", ".join(f"{m} {n} run(s)" for m, n in sorted(seen.items())) or "no runs"
        head = (f"model {model} only: {said}" if model else f"model: {said}" if len(seen) < 2 else
                f"MODELS POOLED, each arm's runs graded as one: {said}; name one with --model")
        lines, _ = grade(usage, a.sheet, a.arm, a.since, a.runs, a.min_compactions, tuple(a.ceiling), model)
        print("\n".join([head, *lines]))
        return 0
    refused = dead_refusal(a.sheet, a.anyway, usage)
    if refused:
        print(refused, file=sys.stderr)
        return 2
    def run_one(arm):
        return subprocess.run([sys.executable, "-B", str(BENCH), "--exam", a.repo, "--questions", a.sheet,
                               "--model", a.model, "--arm", arm, *extra]).returncode
    return series(a.sheet, a.arm, a.runs, a.since, run_one, exams, say=lambda s: print(s, flush=True), model=a.model)


if __name__ == "__main__":
    sys.exit(main())

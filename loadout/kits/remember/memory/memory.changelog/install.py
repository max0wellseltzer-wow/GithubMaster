"""A memory file that code keeps: what is true now, every change with its reason, and what was true on any date.

    python <GithubMaster>/loadout/kits/remember/memory/memory.changelog/install.py <repo>
    python install.py --selftest

Copies changelog.py to <repo>/.claude/hooks/ (its docstring is the file form and the four commands: new, set,
asof, check). The form is indra's codebook form: current values in one table, history as a change log. Until now
that form was kept by hand (`TESTS.md` of the first-whole-preset map) and nothing checked it; here `set` writes
the value and its log row in one locked step, `check` fails a file a hand edit broke, and `asof DATE` answers
from the log with no model.

nearest: memory.base (dated notes, added and replaced whole); delta: one file of current values with a log, changed
a value at a time and answerable as of a date.
Cost every session: none. No hook, no setting, nothing read at start; one process when a command is run.
Quality floor, written before testing (card 002 of ticket 19): "`asof` is right on 20 of 20 dated questions about
`TESTS.md`; a file with two current values for one fact is refused."
Measured (the selftest): `asof` right on 20 of 20 dated questions about a history the test generates with a known
answer for every day, and on 4 questions that mix a day with a time of day; 180 of 180 lines from three writers
started together; 12 ways of breaking a file by hand each fail `check`. The floor as the card words it is NOT met:
`TESTS.md` is kept by hand in another form and was not converted, so no question about it was asked.
Not tested: that a write is atomic (a crash half way through one); anything on Windows (built on Linux; what was
done for Windows is by reading its rules, not by running there). Not measured: any saving in a session; no bench row.
A second review (2026-11-24) found 20 faults in this piece and the ledger built with it (ledger.run, not merged: ledger.record is the ledger); what it confirmed is fixed and tested here.
Safe to run again: the copy in the workspace is replaced by this one.
"""

import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

NAME = "changelog.py"


def install(repo: Path) -> Path:
    return settings_merge.place(HERE, repo, NAME)


def refused(act) -> str:
    """What a call was refused with, or "" when it went through."""
    try:
        act()
    except SystemExit as stop:
        return str(stop) or "refused"
    return ""


def selftest() -> int:
    import random
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    tool = install(repo)
    bad += ["a second install changed the copy"] * (install(repo).read_bytes() != (HERE / NAME).read_bytes())
    bad += ["a repo path that is no folder was installed into"] * (not refused(lambda: install(repo / "no" / "such")) or (repo / "no").exists())
    log = settings_merge.piece(tool)
    text_of = lambda path: path.read_text(encoding="utf-8")  # noqa: E731
    live = lambda state: {i: {f: v for f, v in vals.items() if v} for i, vals in state.items() if any(vals.values())}  # noqa: E731

    # 20 dated questions against a history whose every day is known.
    book, rng, truth, state = repo / "facts.md", random.Random(2), {}, {}
    log.new(book, "selftest history", ["price", "owner", "state"])
    for day in range(1, 29):
        for _ in range(rng.randint(0, 4)):
            item, field, value = f"item{rng.randint(1, 5)}", rng.choice(["price", "owner", "state", "note"]), str(rng.randint(0, 3) or "")
            log.change(book, [(item, field, value)], "selftest", f"2026-10-{day:02d}")
            state.setdefault(item, {})[field] = value
        truth[f"2026-10-{day:02d}"] = live(state)
    read = log.read(text_of(book))
    bad += [f"a file its own `set` wrote has faults: {read['faults'][:2]}"] * bool(read["faults"])
    days = rng.sample(sorted(truth), 20)
    wrong = [d for d in days if live(log.asof(read, d)) != truth[d]]
    bad += [f"asof was wrong on {len(wrong)} of 20 dated questions (first: {wrong[:1]})"] * bool(wrong)
    bad += ["the history was too thin to test anything"] * (len(read["log"]) < 30)
    bad += ["setting the value a fact already has wrote a log row"] * (
        log.change(book, [("item1", "price", read["now"]["item1"].get("price", ""))], "again", "2026-10-28") != 0)

    # A day and a time of day: a row with no time is the end of its day, in the log's order and in asof.
    mixed = repo / "mixed.md"
    log.new(mixed, "days and times", ["v"])
    log.change(mixed, [("A", "v", "1")], "selftest", "2026-10-05T10:00")
    log.change(mixed, [("B", "v", "2")], "selftest", "2026-10-05")
    bad += ["a 09:00 row was accepted after a row that is the end of the same day"] * (
        not refused(lambda: log.change(mixed, [("C", "v", "3")], "selftest", "2026-10-05T09:00")))
    bad += ["a date before the log's last row was accepted"] * (not refused(lambda: log.change(mixed, [("C", "v", "3")], "selftest", "2026-10-04")))
    log.change(mixed, [("C", "v", "3")], "selftest", "2026-10-06T08:00:30")
    seen = lambda date: sorted(log.asof(log.read(text_of(mixed)), date))  # noqa: E731
    for date, want in (("2026-10-05T09:00", []), ("2026-10-05T10:30", ["A"]), ("2026-10-05", ["A", "B"]), ("2026-10-06T08:00", ["A", "B"])):
        bad += [f"asof {date} holds {seen(date)}, not {want}"] * (seen(date) != want)

    # A file broken by hand fails `check`, each way it can be broken.
    text = text_of(book)
    lines = text.rstrip("\n").split("\n")
    first = next(line for line in lines if line.startswith("item1|"))
    last_row = lines[-1]
    chained = next(line for line in lines if re.match(r"2026-.*\|\d>", line))      # a log row whose `old` is not empty
    cells = chained.split("|")
    broken = {
        "an item on two rows": text.replace(first, first + "\n" + first, 1),
        "an L1 value the log does not show": text.replace(first, first + "9", 1),
        "a log out of order": text.replace(last_row, "2026-09-01|" + last_row.split("|", 1)[1]),
        "a missing section": text.replace("## L2 bhashya", "## history"),
        "a row of the wrong width": text.replace(first, first.rsplit("|", 1)[0], 1),
        "a log row that does not follow the one before it": text.replace(chained, "|".join(cells[:3] + ["7" + cells[3][1:]] + cells[4:]), 1),
        "a column named twice": text.replace("item|price|owner", "item|price|price", 1),
        "a second L1 section": text.replace("## L2 bhashya", "## L1 again\nitem|price\n\n## L2 bhashya"),
        "a row with no item name": text.replace(first, first + "\n|1|2|3|4", 1),
        "a date that is no date": text.replace(last_row, "2026-99-99|" + last_row.split("|", 1)[1]),
        "a log row for a field L1 lacks": text + "2026-10-28|item1|colour|>red|selftest\n",
        "a log row with no date": text.replace(last_row, "someday|" + last_row.split("|", 1)[1]),
        "a column with no name": text.replace("item|price|owner", "item|price||owner", 1),
    }
    names = {"an item on two rows": "two rows for", "an L1 value the log does not show": "the log's last value", "a log out of order": "out of order",
             "a missing section": "no ## L2", "a row of the wrong width": "values for", "a log row that does not follow the one before it": "goes from",
             "a column named twice": "twice", "a second L1 section": "two ## L1", "a row with no item name": "no item name",
             "a date that is no date": "real date", "a log row for a field L1 lacks": "a field L1 lacks", "a log row with no date": "real date",
             "a column with no name": "column with no name"}
    bad += [f"check did not name {what}: {log.read(body)['faults'][:3]}" for what, body in broken.items()
            if not any(names[what] in fault for fault in log.read(body)["faults"])]
    bad += ["a broken form could not be planted: the test would prove nothing"] * any(body == text for body in broken.values())
    bad += ["a file with a byte-order mark or CRLF line ends was faulted"] * bool(log.read("﻿" + text.replace("\n", "\r\n"))["faults"])

    # What is refused, and that a refusal writes nothing.
    before = text_of(book)
    tries = {"a | in a value": ("item1", "note", "a|b", "why"), "a > in a value": ("item1", "note", "a>b", "why"),
             "a line break in a value": ("item1", "note", "a\nb", "why"), "a | in a reason": ("item1", "note", "x", "a|b"),
             "an item that starts with #": ("#42", "note", "x", "why"), "an item with no name": ("", "note", "x", "why")}
    bad += [f"{what} was written" for what, (i, f, v, why) in tries.items()
            if not refused(lambda: log.change(book, [(i, f, v)], why, "2026-10-28"))]
    for date in ("2026-99-99", "2999-01-01", "tomorrow"):
        bad += [f"the date {date} was accepted"] * (not refused(lambda: log.change(book, [("item1", "note", "x")], "why", date)))
    bad += ["a refused change still changed the file"] * (text_of(book) != before)
    bad += ["`new` on a file that exists was accepted"] * (not refused(lambda: log.new(book, "again", ["a"])) or text_of(book) != before)
    bad += ["an L0 that is empty or starts with # was accepted"] * (
        not refused(lambda: log.new(repo / "e.md", " ", ["a"])) or not refused(lambda: log.new(repo / "h.md", "#1 thing", ["a"])))
    twice = repo / "broken.md"
    twice.write_text(broken["an item on two rows"], encoding="utf-8")
    bad += ["a broken file was written to"] * (not refused(lambda: log.change(twice, [("item1", "price", "7")], "selftest", "2026-10-29")))
    bad += ["`set` in a folder that does not exist was not a plain refusal"] * (
        "does not exist" not in refused(lambda: log.change(repo / "none" / "f.md", [("a", "b", "c")], "why")))

    # A lock that is held is waited for, then refused; it is never taken over.
    held = Path(str(book) + ".lock")
    held.write_text("", encoding="utf-8")
    log.LOCK_WAIT = 0.2
    said = refused(lambda: log.change(book, [("item1", "note", "locked")], "selftest", "2026-10-28"))
    bad += [f"a held lock was not refused with how to clear it: {said!r}"] * ("delete that file" not in said)
    bad += ["a held lock was taken over"] * (not held.exists() or text_of(book) != before)
    held.unlink()
    log.LOCK_WAIT = 60.0

    # Three writers started together lose no line (the floor a ledger on this form rests on).
    shared, go = repo / "shared.md", repo / "go"
    log.new(shared, "three writers", ["n"])
    script = ("import sys, time, pathlib; sys.path.insert(0, sys.argv[1]); import changelog\n"
              "while not pathlib.Path(sys.argv[4]).exists(): time.sleep(0.001)\n"
              "for n in range(60): changelog.change(sys.argv[2], [(sys.argv[3] + str(n), 'n', str(n))], 'selftest')")
    writers = [subprocess.Popen([sys.executable, "-S", "-B", "-c", script, str(tool.parent), str(shared), who, str(go)]) for who in "abc"]
    go.touch()
    codes = [w.wait() for w in writers]
    both = log.read(text_of(shared))
    bad += [f"a writer failed (exit codes {codes})"] * any(codes)
    bad += [f"three writers of 60 lines each left {len(both['log'])} lines, {len(both['faults'])} faults"] * (
        len(both["log"]) != 180 or bool(both["faults"]))
    bad += ["a lock file was left behind"] * Path(str(shared) + ".lock").exists()

    # The file is deleted while `set` waits for the lock: a plain refusal, not a traceback, and no lock left.
    victim = repo / "victim.md"
    log.new(victim, "deleted while waiting", ["v"])

    class vanishing(log.lock):
        def __enter__(self):
            victim.unlink()                                  # another hand removes it between the first look and the lock
            return super().__enter__()
    real_lock, log.lock = log.lock, vanishing
    try:
        said = refused(lambda: log.change(victim, [("a", "v", "1")], "selftest"))
    except Exception as why:                                 # noqa: BLE001  a crash is the fault looked for
        said = f"crashed: {why!r}"
    log.lock = real_lock
    bad += [f"a file deleted while `set` waited was not a plain refusal: {said!r}"] * (
        not said.endswith("does not exist; `new` makes it") or Path(str(victim) + ".lock").exists())
    # main() called in a process whose stdout is no console (a test, a pipe object): it runs, it does not crash.
    import contextlib
    import io
    shown = io.StringIO()
    try:
        with contextlib.redirect_stdout(shown):
            code = log.main(["check", str(book)])
    except Exception as why:                                 # noqa: BLE001
        code = f"crashed: {why!r}"
    bad += [f"`check` with stdout a StringIO: {code!r}, {shown.getvalue()[-60:]!r}"] * (code != 0 or "well formed" not in shown.getvalue())

    # The command line.
    run = lambda *args: subprocess.run([sys.executable, "-S", "-B", str(tool), *args], capture_output=True, text=True)  # noqa: E731
    bad += ["a misspelled option was accepted"] * (run("set", str(book), "item1", "price", "5", "--becuase", "x").returncode != 2)
    failed = run("check", str(twice))
    bad += [f"`check` on a broken file: exit {failed.returncode}, {failed.stdout.strip()[-60:]!r}"] * (
        failed.returncode != 1 or "two rows for `item1`" not in failed.stdout or "Traceback" in failed.stderr)
    bad += ["`check` failed a sound file"] * (run("check", str(book)).returncode != 0)
    bad += [f"`asof` on the command line: {run('asof', str(mixed), '2026-10-05T10:30').stdout!r}"] * (
        run("asof", str(mixed), "2026-10-05T10:30").stdout.strip() != "A|v=1")
    gone = run("set", str(repo / "none" / "f.md"), "a", "b", "c", "--because", "x")
    bad += ["`set` on a missing file was a traceback, not a refusal"] * ("REFUSED" not in gone.stderr or "Traceback" in gone.stderr)

    # `lost`: a line a git rewrite dropped (carried from recall.palimpsest).
    g = repo / "g"
    g.mkdir()
    env = {**{k: v for k, v in os.environ.items() if not k.startswith("GIT_")}, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    git = lambda *args: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *args],  # noqa: E731
                                       cwd=g, env=env, capture_output=True, check=True)
    git("init", "-q")
    for text, msg in (("keep A\nport 8080\nretry 3\n", "one"), ("keep A\nport 9090\nretry 3\n", "two"),
                      ("keep A\nport 9090\n", "three"), ("keep A\nport 9090\nretry 3\n", "four")):
        (g / "n.md").write_text(text, encoding="utf-8")
        git("add", "n.md")
        git("commit", "-q", "-m", msg)
    gone = run("lost", str(g / "n.md")).stdout
    bad += [f"`lost` did not find the dropped line only: {gone!r}"] * ("port 8080" not in gone or "retry 3" in gone)
    (g / "x.md").write_text("x\n", encoding="utf-8")
    bad += ["`lost` on a note git never saw did not say so"] * ("no history" not in run("lost", str(g / "x.md")).stdout)

    for item in bad:
        print("  " + item)
    print("MEMORY CHANGELOG FAILED" if bad else f"MEMORY CHANGELOG OK (asof 20 of 20 over {len(read['log'])} changes and 4 of 4 with times; "
          f"{len(broken)} broken forms caught; 180 of 180 lines from three writers)")
    return 1 if bad else 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", type=Path)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    print(f"memory.changelog installed: {install(a.repo)}")

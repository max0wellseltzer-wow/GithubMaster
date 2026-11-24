"""A memory file that code keeps: what is true now, every change with its reason, and what was true on any date.

    python <GithubMaster>/loadout/kits/memory/memory.changelog/install.py <repo>
    python install.py --selftest

Copies changelog.py to <repo>/.claude/hooks/ (its docstring is the file form and the four commands: new, set,
asof, check). The form is indra's codebook form: current values in one table, history as a change log. Until now
that form was kept by hand (`TESTS.md` of the first-whole-preset map) and nothing checked it; here `set` writes
the value and its log row in one locked step, `check` fails a file a hand edit broke, and `asof DATE` answers
from the log with no model. ledger.run keeps its ledger in this form.

nearest: memory.base (dated notes, added and replaced whole); delta: one file of current values with a log, changed
a value at a time and answerable as of a date.
Cost every session: none. No hook, no setting, nothing read at start; one process when a command is run.
Quality floor, written before testing (card 002 of ticket 19): `asof` is right on 20 of 20 dated questions, and a
file with two current values for one fact is refused.
Measured (the selftest, on a history it generates with a known answer for every day): 20 of 20; two writers at
once lose no line. Not measured: any saving in a session; no bench row exists. `TESTS.md` was not converted.
Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

NAME = "changelog.py"


def install(repo: Path) -> Path:
    dest = Path(repo).resolve() / ".claude" / "hooks" / NAME
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / NAME, dest)
    return dest


def selftest() -> int:
    import random
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    tool = install(repo)
    bad += ["a second install changed the copy"] * (install(repo).read_bytes() != (HERE / NAME).read_bytes())
    log = settings_merge.piece(tool)

    # 20 dated questions against a history whose every day is known: the floor of card 002.
    book, rng, truth, state = repo / "facts.md", random.Random(2), {}, {}
    log.new(book, "selftest history", ["price", "owner", "state"])
    for day in range(1, 29):
        for _ in range(rng.randint(0, 4)):
            item, field, value = f"item{rng.randint(1, 5)}", rng.choice(["price", "owner", "state", "note"]), str(rng.randint(0, 3) or "")
            log.change(book, [(item, field, value)], "selftest", f"2026-10-{day:02d}")
            state.setdefault(item, {})[field] = value
        truth[f"2026-10-{day:02d}"] = {i: {f: v for f, v in vals.items()} for i, vals in state.items() if any(vals.values())}
    read = log.read(book.read_text(encoding="utf-8"))
    bad += [f"a file its own `set` wrote has faults: {read['faults'][:2]}"] * bool(read["faults"])
    days = rng.sample(sorted(truth), 20)
    wrong = [d for d in days
             if {i: {f: v for f, v in vals.items() if v} for i, vals in log.asof(read, d).items()}
             != {i: {f: v for f, v in vals.items() if v} for i, vals in truth[d].items()}]
    bad += [f"asof was wrong on {len(wrong)} of 20 dated questions (first: {wrong[:1]})"] * bool(wrong)
    bad += ["the history was too thin to test anything"] * (len(read["log"]) < 30)
    bad += ["setting the value a fact already has wrote a log row"] * (
        log.change(book, [("item1", "price", read["now"]["item1"].get("price", ""))], "again", "2026-10-28") != 0)

    # A file broken by hand is refused, each way it can be broken.
    text = book.read_text(encoding="utf-8")
    first = next(line for line in text.split("\n") if line.startswith("item1|"))
    last_row = text.rstrip("\n").split("\n")[-1]
    broken = {
        "an item on two rows": text.replace(first, first + "\n" + first, 1),
        "an L1 value the log does not show": text.replace(first, first + "9", 1),
        "a log out of order": text.replace(last_row, "2026-09-01|" + last_row.split("|", 1)[1]),
        "a missing section": text.replace("## L2 bhashya", "## history"),
    }
    bad += [f"check passed {what}" for what, body in broken.items() if not log.read(body)["faults"]]
    for value in ("a|b", "a>b", "a\nb"):
        try:
            log.change(book, [("item1", "note", value)], "selftest", "2026-10-28")
            bad.append(f"the value {value!r} was written")
        except SystemExit:
            pass
    twice = repo / "broken.md"
    twice.write_text(broken["an item on two rows"], encoding="utf-8")
    try:
        log.change(twice, [("item1", "price", "7")], "selftest", "2026-10-29")
        bad.append("a broken file was written to")
    except SystemExit:
        pass

    # Two writers at once lose no line (what ledger.run's floor rests on).
    shared = repo / "shared.md"
    log.new(shared, "two writers", ["n"])
    script = ("import sys; sys.path.insert(0, sys.argv[1]); import changelog\n"
              "for n in range(40): changelog.change(sys.argv[2], [(sys.argv[3] + str(n), 'n', str(n))], 'selftest')")
    writers = [subprocess.Popen([sys.executable, "-S", "-B", "-c", script, str(tool.parent), str(shared), who]) for who in "ab"]
    codes = [w.wait() for w in writers]
    both = log.read(shared.read_text(encoding="utf-8"))
    bad += [f"a writer failed (exit codes {codes})"] * any(codes)
    bad += [f"two writers of 40 lines each left {len(both['log'])} lines, {len(both['faults'])} faults"] * (
        len(both["log"]) != 80 or bool(both["faults"]))
    bad += ["a lock file was left behind"] * Path(str(shared) + ".lock").exists()

    # The command line: a misspelled option is refused, check exits 1 on a broken file.
    run = lambda *args: subprocess.run([sys.executable, "-S", "-B", str(tool), *args], capture_output=True, text=True)  # noqa: E731
    bad += ["a misspelled option was accepted"] * (run("set", str(book), "item1", "price", "5", "--becuase", "x").returncode == 0)
    bad += ["`check` passed a broken file"] * (run("check", str(twice)).returncode != 1)
    bad += ["`check` failed a sound file"] * (run("check", str(book)).returncode != 0)
    bad += ["`asof` printed nothing for a day with values"] * (not run("asof", str(book), days[-1] if truth[days[-1]] else "2026-10-28").stdout.strip())

    for item in bad:
        print("  " + item)
    print("MEMORY CHANGELOG FAILED" if bad else f"MEMORY CHANGELOG OK (asof 20 of 20 over {len(read['log'])} changes; 80 of 80 lines from two writers)")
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

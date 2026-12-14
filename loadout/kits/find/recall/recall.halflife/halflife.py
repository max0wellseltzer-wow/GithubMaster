"""recall.halflife: how many days until a note stops being used? A fitted number from the recall ledger, not a guessed rate.

    python .claude/hooks/halflife.py <ledger dir>      one line each: the rank correlation at 1, 7 and 30 days, and the age
                                                       at which later use falls under 0.1; nothing when there is no ledger
    python -B halflife.py --selftest

Card 205, bred from memory.decay x ic-decay (crossover: decay uses a guessed rate; a rank correlation over horizons gives
a measured one).
Why: memory.decay ranks cold notes with a fixed rate nobody measured. The ledger (recall.ledger's .claude/ledger/*.tsv, one
row a file read or edited: "path<TAB>what") says which notes were used on which days. Each use of a note is a point:
its age is the days since the note's first use, and it is "later" for a horizon h when the note is used again within h
days. The ledger has no dates, so a row is dated by its file's last-write day: a session's uses share one day, which makes
ages rough. Spearman's rank correlation of age against later, for h = 1, 7 and 30, says how much age predicts a later use;
the age where the share of later uses (h = 30) falls under 0.1 is the number to use instead of the guess. Uses too recent
to see their horizon are left out. Needs at least 5 points at an age to name one. Read only; prints nothing with no ledger.
Cost every session: 0 at start; script on demand. Measured: not measured (the floor is none; the kill test, the fitted rate
no better than memory.decay's fixed rate at next-month use, is not run). Standard library only.
"""

import os
import sys
import tempfile
from datetime import date, datetime, timedelta
from pathlib import Path

HORIZONS = (1, 7, 30)
MIN_POINTS = 5


def uses(ledger: Path) -> dict:
    """{path: sorted days}: a row is a use on the day its file was last written."""
    out = {}
    for tsv in sorted(ledger.glob("*.tsv")):
        day = datetime.fromtimestamp(tsv.stat().st_mtime).date()
        for line in tsv.read_text(encoding="utf-8", errors="replace").splitlines():
            if "\t" in line:
                out.setdefault(line.split("\t", 1)[0], set()).add(day)
    return {path: sorted(days) for path, days in out.items()}


def points(used: dict, horizon: int, end: date) -> list:
    """(age, later) for each use that has its whole horizon behind it before `end`."""
    out = []
    for days in used.values():
        for day in days:
            if (end - day).days < horizon:
                continue
            later = any(day < other <= day + timedelta(days=horizon) for other in days)
            out.append(((day - days[0]).days, later))
    return out


def ranks(values: list) -> list:
    order = sorted(range(len(values)), key=lambda i: values[i])
    out = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        for k in range(i, j + 1):
            out[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return out


def spearman(pairs: list) -> float:
    xs, ys = ranks([a for a, _ in pairs]), ranks([float(b) for _, b in pairs])
    n = len(pairs)
    mx, my = sum(xs) / n, sum(ys) / n
    cov = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den = (sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys)) ** 0.5
    return cov / den if den else 0.0


def cut_age(pairs: list):
    """The smallest age from which the share of later uses is under 0.1 (at least MIN_POINTS points there)."""
    for age in sorted({a for a, _ in pairs}):
        tail = [later for a, later in pairs if a >= age]
        if len(tail) >= MIN_POINTS and sum(tail) / len(tail) < 0.1:
            return age
    return None


def report(ledger: Path, end: date) -> list:
    used = uses(ledger) if ledger.is_dir() else {}
    if not used:
        return []
    lines = [f"{len(used)} notes used"]
    for horizon in HORIZONS:
        pairs = points(used, horizon, end)
        lines.append(f"rank correlation of age and later use, {horizon} days: " +
                     (f"{spearman(pairs):.2f} on {len(pairs)} uses" if len(pairs) > 1 else "too few uses"))
    cut = cut_age(points(used, 30, end))
    lines.append("age where later use (30 days) falls under 0.1: " + (f"{cut} days" if cut is not None else "not reached"))
    return lines


def selftest() -> int:
    bad = []
    rising = spearman([(1, False), (2, False), (3, True), (4, True), (5, True)])
    falling = spearman([(1, True), (2, True), (3, True), (4, False), (5, False)])
    bad += [f"older uses are not later-used more: {rising:.2f}"] * (rising <= 0.5)
    bad += [f"a falling pair reads as rising: {falling:.2f}"] * (falling >= 0)
    bad += [f"ranks of ties wrong: {ranks([1.0, 1.0, 3.0])}"] * (ranks([1.0, 1.0, 3.0]) != [1.5, 1.5, 3.0])
    with tempfile.TemporaryDirectory() as tmp:
        ledger = Path(tmp) / "ledger"
        ledger.mkdir()
        start = date(2026, 1, 1)
        for n in range(40):
            path = ledger / f"s{n:02d}.tsv"
            path.write_text(f"/repo/note{n % 3}.md\tread whole\n", encoding="utf-8")
            when = datetime.combine(start + timedelta(days=n), datetime.min.time()).timestamp()
            os.utime(path, (when, when))
        got = report(ledger, date(2026, 3, 1))
        bad += [f"no report from a ledger with uses: {got}"] * (len(got) < 2)
        quiet = Path(tmp) / "none"
        quiet.mkdir()
        bad += ["an empty ledger printed lines"] * bool(report(quiet, date(2026, 3, 1)))
        bad += ["a missing ledger printed lines"] * bool(report(Path(tmp) / "absent", start))
    for item in bad:
        print("  " + item)
    print("recall.halflife FAILED" if bad else "recall.halflife OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    for line in report(Path(sys.argv[1]), date.today()):
        print(line)

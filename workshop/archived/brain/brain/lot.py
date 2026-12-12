"""Sortition: one note drawn by lot each day, the same draw for every session that day, to be re-read and graded. Nobody
chooses which note; rot is found by chance, evenly, the way Athens filled its offices. The draw is rendezvous hashing:
of the brain's own notes (no _archive, _me copies, _sleep, library/texts, handoffs/archive, no INDEX.md) the one whose
sha256 of date plus path is lowest wins, so a note added during the day changes the draw only if it wins outright (one
chance in the number of notes). The first design, sha256 of the date modulo the count, moved whenever a note was added,
and mis-filed its first grade on 2026-11-05. The grade goes to _lots.tsv: HOLDS (still true and useful), STALE (true
once; needs a date or a fix) or DEAD (wrong or useless; compost it); `--note` pins the note that was actually read.

Usage: python -I -B brain/lot.py [--date YYYY-MM-DD]                                       the day's draw
       python -I -B brain/lot.py grade HOLDS|STALE|DEAD "why" [--note REL] [--session ID] [--date YYYY-MM-DD]
       python -I -B brain/lot.py --selftest
"""
import datetime
import hashlib
import os
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent
SKIP = ("_archive/", "_me/", "_sleep/", "library/texts/", "handoffs/archive/")
GRADES = ("HOLDS", "STALE", "DEAD")


def candidates(root):
    return [p.relative_to(root).as_posix() for p in sorted(root.rglob("*.md"))
            if not p.relative_to(root).as_posix().startswith(SKIP) and p.name != "INDEX.md"]


def draw(root, date):
    c = candidates(root)
    return min(c, key=lambda rel: hashlib.sha256(f"{date}|{rel}".encode("utf8")).hexdigest()) if c else None


def grade(root, date, verdict, why, session, note=None):
    if verdict not in GRADES:
        print("the grade must be one of", " ".join(GRADES))
        return 2
    if note is not None and note not in candidates(root):
        print(f"{note} is not a candidate note")
        return 2
    rel = note or draw(root, date)
    log = root / "_lots.tsv"
    clean = why.replace("\t", " ").replace("\n", " ").strip()
    line = f"{date}\t{rel}\t{verdict}\t{clean}\t{session}\n"
    if not log.exists():
        line = "date\tnote\tgrade\twhy\tsession\n" + line
    with log.open("a", encoding="utf8", newline="\n") as f:
        f.write(line)
    print(f"graded {rel} {verdict} ({date})")
    return 0


def selftest():
    fails = []
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        (root / "ideas").mkdir()
        for n in "abcdefgh":
            (root / "ideas" / f"{n}.md").write_text(n, encoding="utf8")
        (root / "ideas/INDEX.md").write_text("x", encoding="utf8")
        (root / "_archive").mkdir()
        (root / "_archive/old.md").write_text("x", encoding="utf8")
        picks = {draw(root, f"2026-01-{d:02d}") for d in range(1, 29)}
        if draw(root, "2026-01-01") != draw(root, "2026-01-01"):
            fails.append("the same date draws the same note")
        if len(picks) < 4:
            fails.append(f"different dates draw different notes: {picks}")
        if any(p.startswith("_archive") or p.endswith("INDEX.md") for p in picks):
            fails.append("the archive and INDEX are never drawn")
        before = [draw(root, f"2026-01-{d:02d}") for d in range(1, 29)]
        (root / "ideas/new.md").write_text("added mid-day", encoding="utf8")
        after = [draw(root, f"2026-01-{d:02d}") for d in range(1, 29)]
        same = sum(1 for x, y in zip(before, after) if x == y)
        if same < 22:
            fails.append(f"adding a note keeps the draw on most days (one in nine moves): {same}/28 kept")
        if grade(root, "2026-01-03", "HOLDS", "pinned", "s1", note="ideas/a.md") != 0 or grade(root, "2026-01-03", "HOLDS", "x", "s1", note="nope.md") != 2:
            fails.append("--note pins a real candidate and refuses a stranger")
        if grade(root, "2026-01-01", "MAYBE", "x", "-") != 2:
            fails.append("an unknown grade is refused")
        grade(root, "2026-01-01", "STALE", "because\tof\nthis", "s1")
        grade(root, "2026-01-02", "HOLDS", "fine", "s1")
        log = (root / "_lots.tsv").read_text(encoding="utf8").splitlines()
        if len(log) != 4 or log[2].split("\t")[1:3] != [draw(root, "2026-01-01"), "STALE"] or len(log[2].split("\t")) != 5:
            fails.append(f"grades append one clean five-field line each under a header: {log}")
    for f in fails:
        print("FAIL", f)
    print("selftest", "OK 7/7" if not fails else f"FAIL {7 - len(fails)}/7")
    return 1 if fails else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]:
        sys.exit(selftest())
    date = a[a.index("--date") + 1] if "--date" in a else datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    session = a[a.index("--session") + 1] if "--session" in a else os.environ.get("CLAUDE_SESSION_ID", "-")
    note = a[a.index("--note") + 1] if "--note" in a else None
    if a[:1] == ["grade"]:
        sys.exit(grade(ROOT, date, a[1] if len(a) > 1 else "", a[2] if len(a) > 2 else "", session, note))
    rel = draw(ROOT, date)
    print(f"LOT {date}  {rel}  ({len(candidates(ROOT))} candidates). Read it, then: python -I -B brain/lot.py grade HOLDS|STALE|DEAD \"why\" --note {rel}")

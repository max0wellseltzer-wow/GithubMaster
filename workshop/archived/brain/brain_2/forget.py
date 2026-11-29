"""The forgetting organ: brain_2 keeps a bounded memory and sheds the rest on purpose.

Budget (charter.md): at most MAX_NOTES live notes and MAX_BYTES in live/. Over budget, the least-read note is
composted first, then the oldest. Its content leaves brain_2 (git and the parent brain still hold it); one line stays
in compost.md naming it, its size, its read count and its first line, so what it taught is one grep away.

Usage:
  forget.py admit PATH [PATH ...]    copy notes in (from the parent brain), then shed until within budget
  forget.py diet [--days N]          what the parent brain (../brain) could shed: never-read notes older than N days
  forget.py status
  forget.py --selftest
Read counts come from ../brain/note_reads.json (what sessions actually opened), never from guesses; a bare glob
read ("*.md") names no file and counts for none.
"""
from __future__ import annotations

import datetime as dt
import fnmatch
import json
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / "brain"
MAX_NOTES, MAX_BYTES = 30, 120_000
SKIP = ("_archive/", "_sleep/", "library/texts/", "_me/mods/")


def read_counts(parent: Path = PARENT) -> dict:
    f = parent / "note_reads.json"
    return json.loads(f.read_text(encoding="utf8")) if f.exists() else {}


def reads_of(rel: str, counts: dict) -> int:
    """Reads of one note. A glob key ("*.md": 2) names no file, so it counts for none; a folder glob ("_me/*.md") counts
    for the files in that folder, since a session opened them by that pattern."""
    exact = counts.get(rel, 0)
    by_folder = sum(v for k, v in counts.items() if "*" in k and "/" in k and fnmatch.fnmatch(rel, k))
    return exact + by_folder


def first_line(p: Path) -> str:
    for line in p.read_text(encoding="utf8", errors="replace").splitlines():
        t = line.strip().lstrip("#").strip()
        if t:
            return t[:90]
    return ""


def _ledger(home: Path) -> dict:
    f = home / "ledger.json"
    return json.loads(f.read_text(encoding="utf8")) if f.exists() else {}


def _save(home: Path, ledger: dict) -> None:
    (home / "ledger.json").write_text(json.dumps(ledger, indent=0, sort_keys=True), encoding="utf8")


def status(home: Path = HERE) -> tuple[int, int]:
    live = [p for p in (home / "live").glob("*") if p.is_file()]
    return len(live), sum(p.stat().st_size for p in live)


def admit(paths, home: Path = HERE, parent: Path = PARENT, max_notes=MAX_NOTES, max_bytes=MAX_BYTES) -> dict:
    counts, ledger = read_counts(parent), _ledger(home)
    (home / "live").mkdir(exist_ok=True)
    offered = 0
    for src in paths:
        src = Path(src)
        if not src.is_file():
            continue
        try:
            rel = src.resolve().relative_to(parent.resolve()).as_posix()
        except ValueError:
            rel = src.name
        name = rel.replace("/", "__")
        data = src.read_bytes()
        offered += len(data)
        (home / "live" / name).write_bytes(data)
        ledger[name] = {"src": rel, "reads": reads_of(rel, counts), "bytes": len(data), "mtime": src.stat().st_mtime,
                        "title": first_line(src)}
    shed = []
    while True:
        n, b = status(home)
        if n <= max_notes and b <= max_bytes:
            break
        victim = min(ledger, key=lambda k: (ledger[k]["reads"], ledger[k]["mtime"]))
        v = ledger.pop(victim)
        (home / "live" / victim).unlink(missing_ok=True)
        shed.append(v)
        with (home / "compost.md").open("a", encoding="utf8") as f:
            f.write(f"- {dt.date.today()}: shed `{v['src']}` ({v['bytes']} bytes, read {v['reads']} times): {v['title']}\n")
    _save(home, ledger)
    n, b = status(home)
    return {"offered_bytes": offered, "live_notes": n, "live_bytes": b, "shed": len(shed)}


def diet(parent: Path = PARENT, days: int = 14) -> list[tuple[int, int, str]]:
    counts, cutoff, rows = read_counts(parent), time.time() - days * 86400, []
    for p in parent.rglob("*"):
        if not p.is_file() or p.suffix not in (".md", ".txt"):
            continue
        rel = p.relative_to(parent).as_posix()
        if rel.startswith(SKIP) or any(part.startswith(".") for part in p.parts):
            continue
        st = p.stat()
        if reads_of(rel, counts) == 0 and st.st_mtime < cutoff:
            rows.append((st.st_size, int((time.time() - st.st_mtime) / 86400), rel))
    return sorted(rows, reverse=True)


def _selftest() -> bool:
    ok = {}
    with tempfile.TemporaryDirectory() as d:
        home, parent = Path(d) / "child", Path(d) / "brain"
        (parent / "ideas").mkdir(parents=True); home.mkdir()
        (parent / "note_reads.json").write_text(json.dumps({"ideas/read_9.md": 7}), encoding="utf8")
        for i in range(12):
            (parent / "ideas" / f"read_{i}.md").write_text(f"# note {i}\n" + "x" * 1000, encoding="utf8")
        r = admit(sorted((parent / "ideas").glob("*.md")), home, parent, max_notes=5, max_bytes=10_000)
        ok["over budget it sheds down to the note cap"] = r["live_notes"] == 5 and r["shed"] == 7
        ok["it weighs less than what was offered"] = r["live_bytes"] < r["offered_bytes"]
        ok["the most-read note survives"] = (home / "live" / "ideas__read_9.md").exists()
        ok["every shed note has an epitaph with its read count"] = (home / "compost.md").read_text(encoding="utf8").count("read 0 times") == 7
        old = parent / "ideas" / "old_unread.md"; old.write_text("# old\nbody", encoding="utf8")
        import os; os.utime(old, (time.time() - 40 * 86400,) * 2)
        ok["diet names the old never-read note and not the read one"] = (
            [r[2] for r in diet(parent, 14)] == ["ideas/old_unread.md"])
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"{sum(ok.values())}/{len(ok)}")
    return all(ok.values())


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return 0 if _selftest() else 1
    cmd = argv[0] if argv else "status"
    if cmd == "admit":
        r = admit(argv[1:])
        print(f"offered {r['offered_bytes']} bytes; live {r['live_notes']} notes, {r['live_bytes']} bytes; shed {r['shed']} (see compost.md)")
    elif cmd == "diet":
        days = int(argv[argv.index("--days") + 1]) if "--days" in argv else 14
        rows = diet(PARENT, days)
        total = sum(r[0] for r in rows)
        out = HERE / "diet" / f"{dt.date.today()}.tsv"
        out.parent.mkdir(exist_ok=True)
        out.write_text("bytes\tdays_old\tpath\n" + "".join(f"{b}\t{a}\t{p}\n" for b, a, p in rows), encoding="utf8")
        print(f"the parent brain could shed {len(rows)} never-read notes older than {days} days, {total} bytes; list in {out.relative_to(HERE.parent).as_posix()}")
        for b, a, p in rows[:12]:
            print(f"  {b:>8} B  {a:>3} d  {p}")
    else:
        n, b = status()
        print(f"brain_2 weighs {n} notes, {b} bytes (budget {MAX_NOTES} notes, {MAX_BYTES} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

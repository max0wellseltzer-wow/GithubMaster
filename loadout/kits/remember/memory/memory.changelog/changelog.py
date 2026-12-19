"""A memory file in indra's codebook form, kept by code: what is true now, every change, and "as of DATE".
Installed by memory.changelog as .claude/hooks/changelog.py. Standard library only. No model reads or writes it.

    python changelog.py new <file> --l0 "<one line>" --fields <field> [<field> ...]
    python changelog.py set <file> <item> <field> <value> --because "<why>" [--date YYYY-MM-DD]
    python changelog.py asof <file> <date> [<item>]
    python changelog.py check <file>          # exit 1 and one line a fault

The form (workshop/vaults/languages/indra.md, "Big memories: codebook form"):

    ## L0 bindu
    <one line: the whole file in a sentence>
    ## L1 sutra
    item|<field>|<field>            the header, then one row an item: its CURRENT values, and only those
    ## L2 bhashya
    date|item|field|old>new|reason  one row a change, oldest first; an empty old is a first value

`set` writes the new value into L1 and the change into L2 in one step, under a lock, so the two cannot drift
and two processes cannot lose each other's line. `check` fails a file a hand edit broke: an item on two rows
(two current values for one fact), a row of the wrong width, an item with no name, a column or a section that
appears twice, a date that is no date, a change log whose last value for a fact is not the one L1 shows, or
whose rows for one fact do not follow each other. `asof` undoes, newest first, every change dated after DATE.

    python changelog.py lost <note>           # lines an earlier git commit removed that the note no longer has

Carries the lost-fact search from recall.palimpsest (folded 2026-12-18): `lost` reads `git log -p --follow` of any
note (no codebook form needed) and prints each line some commit removed that the current text lacks, with the commit
date and subject; a line removed and later put back is not listed. Read only; same cost, no new hook.

What the file cannot know, and neither command pretends to: a fact that had a value before its first row in the
log reads the same at every earlier date; an L1 value with no row in the log at all is taken as it stands.

Dates. A row dated with a day and no time counts as the END of that day, everywhere: in the order of the log and
in `asof`. A `set` with no --date is stamped in UTC, so two machines in different time zones do not refuse each
other. A date earlier than the log's last row is refused (the log is oldest first), and so is a date more than
a day ahead of now, which would lock out every later undated `set`.

A value holds no `|`, no `>` and no line break, and no name starts with `#`: each is refused, because each would
be read as structure. Values are stripped of spaces at both ends. The file is written with LF line ends; a
file that had CRLF is read, and comes back with LF.

The lock is a file made with O_EXCL beside the memory file. A writer waits LOCK_WAIT seconds for it and is then
refused, with the lock's age: a lock is never taken over, because two waiters taking over one dead lock can both
end up holding it. A lock left by a writer that died is deleted by hand, and the refusal says so.
"""

from __future__ import annotations

import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

SECTIONS = ("L0", "L1", "L2")
LOG_HEAD = "date|item|field|old>new|reason"
DATE = re.compile(r"\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}(:\d{2})?)?\Z")
LOCK_WAIT = 60.0                          # seconds to wait for another writer before refusing
AHEAD = timedelta(days=1)                 # a date further ahead of now than this is refused


class Refused(SystemExit):
    def __init__(self, why: str):
        super().__init__("REFUSED: " + why)


def clean(value: str, what: str) -> str:
    value = str(value).strip()
    if re.search(r"[|>\r\n]", value):
        raise Refused(f"{what} {value!r} holds a |, a > or a line break, which the file reads as structure")
    if value.startswith("#") and what != "value":
        raise Refused(f"{what} {value!r} starts with #, which the file reads as a heading or a comment")
    return value


def dated(date: str) -> str:
    """The date if it is a real one in the form this file keeps, else a refusal."""
    try:
        if not DATE.match(date):
            raise ValueError
        datetime.fromisoformat(date)
    except ValueError:
        raise Refused(f"{date!r} is not a date like 2026-11-24 or 2026-11-24T08:40") from None
    return date


def moment(date: str) -> str:
    """A date as a string that sorts in time: a day with no time is the end of that day."""
    return date if "T" in date else date + "T99"


def earlier(one: str, other: str) -> bool:
    return moment(one) < moment(other)


def read(text: str) -> dict:
    """The file as {l0, fields, now: {item: {field: value}}, log: [(date, item, field, old, new, reason)], faults}."""
    parts, name, twice = {}, None, []
    for line in text.lstrip("\ufeff").replace("\r\n", "\n").split("\n"):
        head = re.match(r"## (L[012])\b", line)
        if head:
            name = head.group(1)
            twice += [f"two ## {name} sections"] * (name in parts)
            parts.setdefault(name, [])
        elif name and line.strip() and not line.startswith("#"):
            parts[name].append(line.strip())
    book = {"l0": "", "fields": [], "now": {}, "log": [], "faults": twice + [f"no ## {s} section" for s in SECTIONS if s not in parts]}
    faults = book["faults"]
    if faults:
        return book
    faults += [f"L0 is {len(parts['L0'])} lines, not one"] * (len(parts["L0"]) != 1)
    book["l0"] = " ".join(parts["L0"])
    header, *rows = parts["L1"] or ["item"]
    book["fields"] = [cell.strip() for cell in header.split("|")[1:]]
    faults += ["L1's header does not start with `item`"] * (header.split("|")[0].strip() != "item")
    faults += [f"L1's header names `{f}` twice" for f in sorted(set(book["fields"])) if book["fields"].count(f) > 1]
    faults += ["L1's header has a column with no name"] * ("" in book["fields"])
    for row in rows:
        item, *values = (cell.strip() for cell in row.split("|"))
        if not item:
            faults.append(f"L1 has a row with no item name: {row[:80]}")
        elif item in book["now"]:
            faults.append(f"L1 has two rows for `{item}`: two current values for one fact")
        elif len(values) != len(book["fields"]):
            faults.append(f"L1 row `{item}` has {len(values)} values for {len(book['fields'])} fields")
        else:
            book["now"][item] = dict(zip(book["fields"], values))
    last, before = {}, ""
    for row in parts["L2"][parts["L2"][:1] == [LOG_HEAD]:]:
        cells = [cell.strip() for cell in row.split("|")]
        try:
            ok = len(cells) == 5 and ">" in cells[3] and bool(dated(cells[0]))
        except SystemExit:
            ok = False
        if not ok:
            faults.append(f"L2 row is not `{LOG_HEAD}` with a real date: {row[:80]}")
            continue
        date, item, field, change, reason = cells
        old, new = (side.strip() for side in change.split(">", 1))
        faults += [f"L2 is out of order at {date} ({item})"] * bool(before and earlier(date, before))
        faults += [f"L2 names a field L1 lacks: {field}"] * (field not in book["fields"])
        if last.get((item, field), old) != old:
            faults.append(f"L2: `{item}` {field} goes from {last[item, field]!r} to a row that says it was {old!r}")
        last[item, field], before = new, date
        book["log"].append((date, item, field, old, new, reason))
    for (item, field), new in last.items():
        shown = book["now"].get(item, {}).get(field, "")
        faults += [f"`{item}` {field}: L1 shows {shown!r}, the log's last value is {new!r}"] * (shown != new)
    return book


def write(book: dict) -> str:
    lines = ["## L0 bindu", book["l0"], "", "## L1 sutra", "|".join(["item", *book["fields"]])]
    lines += ["|".join([item, *(values.get(f, "") for f in book["fields"])]) for item, values in book["now"].items()]
    lines += ["", "## L2 bhashya", LOG_HEAD]
    lines += [f"{d}|{i}|{f}|{old}>{new}|{why}" for d, i, f, old, new, why in book["log"]]
    return "\n".join(lines) + "\n"


def asof(book: dict, date: str) -> dict:
    """What L1 showed at the end of `date` (a day, or a day and a time): every later change undone."""
    date = dated(date)
    then = {item: dict(values) for item, values in book["now"].items()}
    for when, item, field, old, _new, _why in reversed(book["log"]):
        if moment(when) > moment(date):
            then.setdefault(item, {})[field] = old
    return {item: values for item, values in then.items() if any(values.values())}


class lock:
    """One writer at a time: a lock file made with O_EXCL. Never taken over (see the module's last paragraph)."""

    def __init__(self, path: Path):
        self.file, self.held = Path(str(path) + ".lock"), False

    def __enter__(self):
        until = time.monotonic() + LOCK_WAIT
        while True:
            try:
                os.close(os.open(self.file, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
                self.held = True
                return self
            except (FileExistsError, PermissionError):      # PermissionError: Windows, while another writer deletes its lock
                if time.monotonic() > until:
                    try:
                        age = f"{time.time() - self.file.stat().st_mtime:.0f} s old"
                    except OSError:
                        age = "age unknown"
                    raise Refused(f"{self.file} is held ({age}) after a wait of {LOCK_WAIT:g} s. If no writer is running, "
                                  "one died holding it: delete that file and run this again") from None
                time.sleep(0.01)

    def __exit__(self, *exc):
        if self.held:
            self.file.unlink(missing_ok=True)


def replace(tmp: Path, path: Path) -> None:
    """os.replace, tried again for a moment: on Windows it fails while a reader has the file open."""
    for attempt in range(50):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            if attempt == 49:
                raise
            time.sleep(0.05)


def new(path: Path, l0: str, fields: list) -> None:
    path = Path(path)
    book = {"l0": clean(l0, "L0"), "fields": [clean(f, "field") for f in fields], "now": {}, "log": []}
    if not book["l0"] or "" in book["fields"] or len(set(book["fields"])) != len(book["fields"]):
        raise Refused("L0 is one line that is not empty, and every field has a name of its own")
    path.parent.mkdir(parents=True, exist_ok=True)
    with lock(path):                      # two makers at once: the second is refused, it does not wipe the first's rows
        if path.exists():
            raise Refused(f"{path} exists; `set` changes it")
        path.write_text(write(book), encoding="utf-8", newline="\n")


def change(path: Path, changes, because: str, date: str = "") -> int:
    """Apply [(item, field, value), ...] as one step. Returns how many values really changed. A field L1 lacks
    becomes a new column. A file `check` would fail is not written to: it is refused, with its faults.
    `changes` may be a function of the file as read under the lock: it returns the list, so a value worked out
    from the current one (a count) cannot be overtaken by another writer."""
    path = Path(path)
    ahead = (datetime.now(timezone.utc) + AHEAD).strftime("%Y-%m-%dT%H:%M:%S")
    if date and dated(date)[:10] > ahead[:10]:
        raise Refused(f"{date} is more than a day ahead of now (UTC): it would lock out every later `set` with no --date")
    because = clean(because, "reason")
    if not path.is_file():
        raise Refused(f"{path} does not exist; `new` makes it")
    with lock(path):
        # UTC, read once the lock is held: a writer that waited is not early, and no time zone is before another
        date = date or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
        if not path.is_file():
            raise Refused(f"{path} does not exist; `new` makes it")
        book = read(path.read_text(encoding="utf-8-sig"))
        if book["faults"]:
            raise Refused(f"{path} is not well formed: " + "; ".join(book["faults"][:3]))
        if book["log"] and earlier(date, book["log"][-1][0]):
            raise Refused(f"{date} is before the log's last row ({book['log'][-1][0]}): the log is oldest first")
        done = 0
        for item, field, value in (changes(book) if callable(changes) else changes):
            item, field, value = clean(item, "item"), clean(field, "field"), clean(value, "value")
            if not item or not field:
                raise Refused("an item and a field are both needed")
            if field not in book["fields"]:
                book["fields"].append(field)
            old = book["now"].setdefault(item, {}).get(field, "")
            if old != value:
                book["now"][item][field] = value
                book["log"].append((date, item, field, old, value, because))
                done += 1
        if done:
            tmp = Path(str(path) + ".tmp")
            tmp.write_text(write(book), encoding="utf-8", newline="\n")
            replace(tmp, path)
    return done


def lost(note: Path) -> list:
    """(date, subject, line) for each line a commit removed that the note's current text lacks, newest first."""
    import subprocess
    sep = "COMMIT\x1f"
    done = subprocess.run(["git", "-c", "diff.noprefix=false", "-c", "color.ui=never", "-c", "log.showSignature=false", "log", "-p", "--follow", "--date=short", f"--format={sep}%ad\x1f%s", "--", note.name],
                          cwd=note.parent, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode != 0:
        return []
    now = set(note.read_text(encoding="utf-8", errors="replace").splitlines())
    out = []
    for chunk in done.stdout.split(sep)[1:]:
        head, _, body = chunk.partition("\n")
        date, _, subject = head.partition("\x1f")
        out += [(date, subject, l[1:]) for l in body.splitlines() if l.startswith("-") and not l.startswith("---") and l[1:] not in now]
    return out


def main(argv: list) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="a memory file in indra's codebook form, kept by code")
    sub = ap.add_subparsers(dest="verb", required=True)
    make = sub.add_parser("new")
    make.add_argument("file", type=Path)
    make.add_argument("--l0", required=True)
    make.add_argument("--fields", nargs="+", required=True)
    put = sub.add_parser("set")
    put.add_argument("file", type=Path)
    put.add_argument("item")
    put.add_argument("field")
    put.add_argument("value")
    put.add_argument("--because", required=True)
    put.add_argument("--date", default="")
    ask = sub.add_parser("asof")
    ask.add_argument("file", type=Path)
    ask.add_argument("date")
    ask.add_argument("item", nargs="?")
    look = sub.add_parser("check")
    look.add_argument("file", type=Path)
    gone = sub.add_parser("lost")
    gone.add_argument("file", type=Path)
    a = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):           # a value outside the console's code page is shown as ?, not a crash
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    if a.verb == "new":
        new(a.file, a.l0, a.fields)
        return 0
    if a.verb == "set":
        print("changed" if change(a.file, [(a.item, a.field, a.value)], a.because, a.date) else "unchanged: it already says that")
        return 0
    if a.verb == "lost":
        if not a.file.is_file():
            raise Refused(f"{a.file} does not exist")
        found = lost(a.file.resolve())
        for date, subject, line in found:
            print(f"{date}  {subject}  LOST: {line}")
        if not found:
            print(f"lost: git has no history of a dropped line for {a.file} (no history, or nothing lost)")
        return 0
    if not a.file.is_file():
        raise Refused(f"{a.file} does not exist")
    book = read(a.file.read_text(encoding="utf-8-sig"))
    for fault in book["faults"]:
        print(fault)
    if a.verb == "check" or book["faults"]:
        print(f"{a.file}: " + (f"{len(book['faults'])} faults" if book["faults"] else
                               f"well formed ({len(book['now'])} items, {len(book['log'])} changes)"))
        return 1 if book["faults"] else 0
    then = asof(book, a.date)
    for item, values in then.items():
        if a.item in (None, item):
            print("|".join([item, *(f"{f}={v}" for f, v in values.items() if v)]))
    if a.item and a.item not in then:
        print(f"`{a.item}` had no value at {a.date}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

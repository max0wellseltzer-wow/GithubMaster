"""Anchors: the `file:line` and commit pointers in a note, followed across every edit since the note was written.

Today's lesson: handoffs and notes go stale. A pointer like deck/sessions/live.py:412 is right the minute it is written and
wrong after the next edit above it; the next session opens the wrong line, or spends a search turn finding it again.
Git already knows how every line moved: the diff from the commit the note was written at (its pin) to now maps each
old line to its new number exactly, the way a code review carries a comment across pushes. So nothing is guessed:
    unchanged  the line is where it was
    moved      same line, new number (the diff says so): deck/sessions/live.py:412 -> deck/sessions/live.py:431
    renamed    the file moved (git's rename detection), line followed too
    edited     the line itself was rewritten in place: pointed at its new text, flagged
    gone       the line or file was deleted
A commit pointer (7-40 hex) is checked to exist and to be in the current branch.

    deck anchor check FILE [--at REV]          one line per pointer, exit 1 when any is gone
    deck anchor heal FILE [--at REV] [--write] the note with every moved pointer rewritten
The pin is --at, else a line `pin: SHA` in the note, else the last commit at or before the note's mtime.
"""
import os
import re
import subprocess

POINTER = re.compile(r"(?<![\w/.-])((?:[\w.-]+/)*[\w.-]+\.[A-Za-z0-9]{1,8}):(\d+)(?:-(\d+))?(?![\d])")
SHA = re.compile(r"(?<![\w/])([0-9a-f]{7,40})(?![\w])")
PIN = re.compile(r"^\s*pin:\s*([0-9a-f]{7,40})\s*$", re.M)
HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", re.M)


def git(root: str, *args) -> str:
    p = subprocess.run(["git", "-C", root, *args], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", stdin=subprocess.DEVNULL)
    return p.stdout if p.returncode == 0 else ""


def ok(root: str, *args) -> bool:
    return subprocess.run(["git", "-C", root, *args], capture_output=True, stdin=subprocess.DEVNULL).returncode == 0


def pin_of(root: str, note: str, text: str, at: str = "") -> str:
    m = PIN.search(text)
    rev = at or (m.group(1) if m else "")
    if not rev:
        stamp = int(os.path.getmtime(note)) if os.path.exists(note) else 0
        rev = git(root, "rev-list", "-1", f"--before={stamp}", "HEAD").strip() if stamp else ""
    return git(root, "rev-parse", "--verify", "--quiet", rev + "^{commit}").strip() if rev else ""


def renames(root: str, pin: str) -> dict:
    out = {}
    for ln in git(root, "diff", "-M", "--name-status", pin, "--").splitlines():
        parts = ln.split("\t")
        if parts[0].startswith("R") and len(parts) == 3:
            out[parts[1]] = parts[2]
        elif parts[0] == "D" and len(parts) == 2:
            out[parts[1]] = None
    return out


def hunks(root: str, pin: str, old: str, new: str) -> list:
    """[(old_start, old_len, new_start, new_len)] from the pin to the working tree, zero context."""
    diff = git(root, "diff", "-M", "-U0", pin, "--", old, new) if old != new else git(root, "diff", "-U0", pin, "--", old)
    out = []
    for m in HUNK.finditer(diff):
        a, b, c, d = m.groups()
        out.append((int(a), 1 if b is None else int(b), int(c), 1 if d is None else int(d)))
    return out


def follow(line: int, hs: list) -> tuple:
    """(new line, how): how is 'unchanged', 'moved', 'edited' (inside a rewritten hunk) or 'gone' (deleted)."""
    shift = 0
    for a, b, c, d in hs:
        last = a + b - 1 if b else a  # a pure insertion (b == 0) sits after old line a
        if b == 0:
            if a < line:
                shift += d
            continue
        if line < a:
            break
        if line <= last:
            if d == 0:
                return c, "gone"
            return c + min(line - a, d - 1), "edited"
        shift += d - b
    return line + shift, "moved" if shift else "unchanged"


def resolve(root: str, text: str, pin: str) -> list:
    """One row per pointer: {at (span in text), old, new, how}."""
    rn = renames(root, pin) if pin else {}
    rows, cache = [], {}
    for m in POINTER.finditer(text):
        path, a, b = m.group(1), int(m.group(2)), m.group(3)
        if not pin:
            here = os.path.isfile(os.path.join(root, path))
            rows.append({"at": m.span(), "old": m.group(0), "new": m.group(0), "how": "unpinned" if here else "gone"})
            continue
        if not ok(root, "cat-file", "-e", f"{pin}:{path}"):
            continue  # not a repo file at the pin: a version number or a URL piece, not a pointer
        new_path = rn.get(path, path)
        if new_path is None or not os.path.isfile(os.path.join(root, new_path)):
            rows.append({"at": m.span(), "old": m.group(0), "new": m.group(0), "how": "gone"})
            continue
        key = (path, new_path)
        if key not in cache:
            cache[key] = hunks(root, pin, path, new_path)
        na, how = follow(a, cache[key])
        new = f"{new_path}:{na}"
        if b:
            nb, how_b = follow(int(b), cache[key])
            new += f"-{nb}"
            how = how if how_b in ("unchanged", "moved") else how_b
        if new_path != path and how in ("unchanged", "moved"):
            how = "renamed"
        rows.append({"at": m.span(), "old": m.group(0), "new": new, "how": how})
    for m in SHA.finditer(text):
        if PIN.search(text) and m.group(1) == PIN.search(text).group(1):
            continue
        full = git(root, "rev-parse", "--verify", "--quiet", m.group(1) + "^{commit}").strip()
        if not full:
            continue  # hex that is no commit here: an id, a hash of something else
        inside = ok(root, "merge-base", "--is-ancestor", full, "HEAD")
        rows.append({"at": m.span(), "old": m.group(1), "new": m.group(1),
                     "how": "commit in branch" if inside else "commit NOT in branch"})
    return rows


def heal(text: str, rows: list) -> str:
    out, last = [], 0
    for r in sorted(rows, key=lambda r: r["at"]):
        s, e = r["at"]
        out.append(text[last:s] + (r["new"] if r["how"] != "gone" else r["old"]))
        last = e
    return "".join(out) + text[last:]


def main(a: list) -> int:
    from deck.base.args import boolean, flag
    at, write = flag(a, "--at", ""), boolean(a, "--write")
    if len(a) != 2 or a[0] not in ("check", "heal"):
        print(__doc__.split("\n\n")[-2])
        return 2
    note = a[1]
    with open(note, encoding="utf-8") as f:
        text = f.read()
    root = git(os.path.dirname(os.path.abspath(note)) or ".", "rev-parse", "--show-toplevel").strip() or os.getcwd()
    if not git(root, "rev-parse", "--show-toplevel").strip():
        root = os.getcwd()
    pin = pin_of(root, note, text, at)
    rows = resolve(root, text, pin)
    if a[0] == "heal":
        healed = heal(text, rows)
        if write:
            with open(note, "w", encoding="utf-8", newline="") as f:
                f.write(healed)
            print(f"anchor: {sum(r['old'] != r['new'] for r in rows)} pointer(s) rewritten in {note}")
        else:
            print(healed, end="" if healed.endswith("\n") else "\n")
        return 0
    print(f"pin {pin[:12] or 'none (pointers checked to exist only)'}: {len(rows)} pointer(s)")
    for r in rows:
        print(f"  {r['how']:<20} {r['old']}" + (f" -> {r['new']}" if r["new"] != r["old"] else ""))
    return 1 if any(r["how"] in ("gone", "commit NOT in branch") for r in rows) else 0

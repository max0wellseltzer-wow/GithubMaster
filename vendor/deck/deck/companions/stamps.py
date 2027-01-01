"""stamps: pointers that can still be found when the history that `deck anchor` follows is gone.

Companion to self-healing pointers (`deck anchor`). That one follows a `file:line` through git, from the note's pin
commit to now, which is exact while the pin is in the branch. A pin goes missing after a squash merge (the branch is
deleted), and a note copied to another repo has no pin there. A stamp also carries an 8-hex hash of the line's text
(spaces collapsed) and the text, so the line is found again by what it says. The pointer part is the same `file:line`
that `deck anchor` reads, so both work on the same note, and `make` prints the `pin:` line `deck anchor` uses.

  python -m deck.companions stamps make FILE:LINE [FILE:LINE ...] [--root DIR]   a pin line, then one stamp each
  python -m deck.companions stamps check NOTE.md [--root DIR] [--fix]           re-find every stamp in a note

A stamp looks like:  deck/sessions/live.py:120 #a1b2c3d4 "def claim(sid, repo):"
check prints OK, MOVED (the new line number) or LOST for each one; --fix rewrites MOVED line numbers in the note.
Exit 1 when any stamp is LOST.
"""
import hashlib
import os
import re
import subprocess
import sys

ANCHOR = re.compile(r"(?P<file>[\w./\\-]+\.\w+):(?P<line>\d+) #(?P<hash>[0-9a-f]{8})(?: \"(?P<text>[^\"]*)\")?")


def stamp(text: str) -> str:
    """8 hex of the line with whitespace collapsed, so re-indenting a line keeps its stamp."""
    return hashlib.sha1(" ".join(text.split()).encode("utf-8")).hexdigest()[:8]


def _lines(path: str) -> list:
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read().splitlines()


def make(pointer: str, root: str = ".") -> str:
    rel, _, num = pointer.rpartition(":")
    n = int(num)
    lines = _lines(os.path.join(root, rel))
    if not 1 <= n <= len(lines):
        raise ValueError(f"{pointer}: {rel} has {len(lines)} lines")
    text = lines[n - 1].strip()
    if not text:
        raise ValueError(f"{pointer}: blank line; point at a line with text")
    return f'{rel.replace(os.sep, "/")}:{n} #{stamp(text)} "{text[:60].replace(chr(34), chr(39))}"'


def find(rel: str, n: int, h: str, root: str = ".") -> tuple:
    """('OK'|'MOVED'|'LOST', line). MOVED picks the same-hash line nearest the old number."""
    path = os.path.join(root, rel)
    if not os.path.isfile(path):
        return "LOST", 0
    hits = [i for i, ln in enumerate(_lines(path), 1) if stamp(ln.strip()) == h]
    if n in hits:
        return "OK", n
    if hits:
        return "MOVED", min(hits, key=lambda i: abs(i - n))
    return "LOST", 0


def check(note: str, root: str = ".", fix: bool = False) -> list:
    with open(note, encoding="utf-8", errors="replace") as f:
        body = f.read()
    rows = []

    def swap(m):
        state, line = find(m["file"], int(m["line"]), m["hash"], root)
        rows.append((state, m.group(0), line))
        if fix and state == "MOVED":
            return m.group(0).replace(f':{m["line"]} #', f":{line} #", 1)
        return m.group(0)

    new = ANCHOR.sub(swap, body)
    if fix and new != body:
        with open(note, "w", encoding="utf-8", newline="") as f:
            f.write(new)
    return rows


def main(argv: list) -> int:
    if not argv or argv[0] not in ("make", "check"):
        print(__doc__)
        return 2
    root = argv[argv.index("--root") + 1] if "--root" in argv else "."
    args = [a for i, a in enumerate(argv[1:], 1) if not a.startswith("--") and argv[i - 1] != "--root"]
    if argv[0] == "make":
        head = subprocess.run(["git", "-C", root, "rev-parse", "HEAD"], capture_output=True, text=True,
                              encoding="utf-8", errors="replace").stdout.strip()
        if head:
            print(f"pin: {head}")
        for p in args:
            print(make(p, root))
        return 0
    lost = 0
    for note in args:
        for state, text, line in check(note, root, "--fix" in argv):
            lost += state == "LOST"
            print(f"{state:5} {text}" + (f"  -> line {line}" if state == "MOVED" else ""))
    return 1 if lost else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

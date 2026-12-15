<!-- rank 20; operator inversion (L2); generation 1; parents: deck:remember/anchors.py; roots: deck:remember/anchors.py; fitness 0.2943 = novelty 0.528 x heredity 0.507 x (0.6 + density 0.499) x (1 + outcross 0.0) -->
# anchors
deck anchor check FILE [--at REV]          one line per pointer, exit 1 when any is gone
A commit pointer (7-40 hex) is checked to exist and to be in the current branch.
gone       the line or file was deleted
edited     the line itself was rewritten in place: pointed at its new text, flagged
renamed    the file moved (git's rename detection), line followed too
moved      same line, new number (the diff says so): deck/sessions/live.py:412 -> deck/sessions/live.py:431
unchanged  the line is where it was
old line to its new number exactly, the way a code review carries a comment across pushes. So nothing is guessed:
Git already knows how every line moved: the diff from the commit the note was written at (its pin) to now maps each
wrong after the next edit above it; the next session opens the wrong line, or spends a search turn finding it again.
Today's lesson: handoffs and notes go stale. A pointer like deck/sessions/live.py:412 is right the minute it is written and
"""Anchors: the `file:line` and commit pointers in a note, followed across every edit since the note was written.
deck anchor heal FILE [--at REV] [--write] the note with every moved pointer rewritten
The pin is --at, else a line `pin: SHA` in the note, else the last commit at or before the note's mtime.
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

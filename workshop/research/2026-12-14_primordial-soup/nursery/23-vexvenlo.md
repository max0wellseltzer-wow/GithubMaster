<!-- rank 23; operator epigenetic (L2); generation 1; parents: deck:remember/anchors.py x piece:claims.files; roots: deck:remember/anchors.py, piece:claims.files; fitness 0.3007 = novelty 0.62 x heredity 0.388 x (0.6 + density 0.485) x (1 + outcross 0.15) -->
# claiims
## expressed when
Install the file-claim check (claims_files.py): "I created `x`" is not said about a file that does not exist.
python <GithubMaster>/loadout/checks/claims/claims.files/install.py <repo>
python install.py --selftest
Copies claims_files.py and kits/hookkit.py to .claude/hooks/ and adds it as a Stop hook. claims.tests' twin. One

## genome (unchanged)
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

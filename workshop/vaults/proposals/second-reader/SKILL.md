---
name: second-reader
description: A second reader for a new piece, given its code and not the author's opinion. It reproduces each fault by script, checks every number in the docstring true or false, plants at least eight bugs and says caught or missed, and checks Windows traps. Use on any new piece before its commit, and before a piece is called tested.
---

PROPOSAL. Not installed. This file is in `workshop/vaults/proposals/` on purpose: Max asks to be asked before a new
rule or protocol is saved as a skill. Install it into `.claude/skills/second-reader/` only when Max says yes.

Three second readings of the repo's pieces (2026-11-24, ticket 19 "Corrections") found 20, 18 and 31 faults that the
author's own selftests had missed. The author's selftest was written to pass the author's code. A second reader was
not. Use this skill for that job, and only that job.

## Rules

- You are the reader, not the author. Work from the code and the docstring. Do not trust the piece's own selftest,
  its ticket, its "measured" lines or the author's summary. Run them only as things to test.
- Report faults. No rewrites of the code, no praise, no summary of what is good. A clean area gets one line: "no
  fault found here, and this is how it was checked".
- Every fault has a script that reproduces it. A fault with no reproduction is a LEAD, and is labelled LEAD.
- Put scripts and copies in a scratch folder outside the repo. Never edit the piece in place. Never leave
  `__pycache__` in the repo: run Python with `-B`.
- Every number you report is one you computed in this session with a command you can show.

## Steps

1. **Map the claims.** Read the piece's files. List every docstring statement that has a number (counts, sizes, times,
   percentages, "N of M", limits such as "under 600 tokens") and every statement of behaviour ("never", "always",
   "only when"). For each, write TRUE, FALSE or UNCHECKABLE, and the command that decides it. A number with no command
   that could decide it is UNCHECKABLE, and that is a fault in the docstring, not a pass.

2. **Reproduce faults.** Read each function for: off-by-one at a boundary; a condition whose two sides are swapped; a
   default that is wrong for the first run (empty file, missing folder, no transcript); state that is written and never
   read, or read and never written; a check that cannot fail; an exit code that the caller ignores; a mutable default;
   a message that names the wrong file; two writers at once. For each suspect write a script in the scratch folder that
   makes the fault happen and prints the wrong result. Keep the script and its output.

3. **Plant bugs.** Make at least eight planted bugs, one at a time, in a scratch copy of the piece. Use at least these
   kinds: a swapped comparison, an off-by-one, a dropped default, a lost write, a swallowed exception, an always-true
   check, a changed constant, a wrong key name, a path built with a hard-coded separator, a bare `except` around the
   thing being tested. For each planted bug, run the piece's selftest and then your own probe. Record CAUGHT (a
   selftest or probe fails) or MISSED (both pass). Report the count: "n of m caught", with the names of the missed ones.

4. **Windows traps.** Check each of these in the code, not in your head: a path with a backslash or a drive letter; a
   written file with `\n` line endings read back in a check that counts lines; `os.replace` or a rename of a file that
   is open; a case-only difference in a name; `python` against `py`; output printed with non-ASCII characters to a
   console that is not UTF-8 (cp1252); `subprocess` with a string and no shell, and quoting; a temp folder path that is
   not the system's; a file mode check that means nothing on Windows. For each one present, say whether it was
   reproduced here (Linux can reproduce some, not all; say which were not reproducible).

5. **Report.** Plain text, at most 40 lines, in this order:
   - FAULTS: one line each: id, what is wrong, the script that shows it (path), the output line, and REAL or LEAD.
   - PLANTED: "caught n of m", and each missed bug by name.
   - DOCSTRING NUMBERS: each number with TRUE, FALSE or UNCHECKABLE and its command.
   - WINDOWS: each trap, present or not, reproduced or not.
   - NOT CHECKED: what you did not look at, and why.

## What this reader does not do

- It does not decide whether a piece is worth keeping. It reports faults and the numbers that are wrong.
- It does not prove the piece correct. Ten clean probes are not a proof.
- It does not check the piece's measured value on real data. That needs the bench.
- A second reader can be wrong. A fault it names is REAL only after its script is run and its output read by a second
  pass (a skeptic), and the report says which faults that pass has not yet checked.

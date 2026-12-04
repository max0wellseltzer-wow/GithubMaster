type: research
status: open
blocked-by: 11

## Question

Can the native program be silent on Windows as safely as on Linux and macOS, or does Windows keep the Python hook alone?

Answered by a green `nerve.py --selftest` on the repo's Windows CI machine with the native program built and judged
there (the differential's "0 differences" and "ordinary prompts silent natively" at 95% or more), or by Max's
decision that Windows keeps the Python hook alone. Made 2026-12-04 by makeGHM.py.

## Why this ticket exists

Max's own PC is Windows. On 2026-12-04 the repo's CI ran the lace on Windows for the first time (commit 273f418d):

- `route.nerve`: the native program handed EVERY prompt off (`defer:top-path`: it reads a path the POSIX way, so a
  table whose top is `C:\...` is "not a plain path"). 0 of 300 ordinary prompts were silent natively, and a prompt
  cost 215 ms where the Python hook alone took 130 ms. It was never wrong, only useless and slower.
- Since then (the commit after a41082bf) the installer builds nothing on Windows, removes what a clone carried under
  the program's names and wires the same line, which runs the Python hook alone. `nerve.unproven()` holds the reason.

## What a port needs (read from the code, nothing built yet)

1. A Windows form of "a path pathlib would not rewrite": a drive letter, `\`, plain names, no `.` or `..` name, no
   `/`, no name ending in a dot or a space, and byte-equal to the table's top. Anything else is handed off.
2. The same for `transcript_path` (every real prompt carries one, so this decides whether the port is worth it).
3. The git folder test and the marker path with `\` joins.
4. The differential's events made for Windows: it builds links, pipes and `sh -c` lines that mean something else
   there. The reader, squash and timestamp probes already passed on Windows.
5. Proof only through CI (about 40 minutes a round) or on Max's PC: this container cannot run Windows, so the
   planted-bug runs that back the Linux proof cannot be repeated here.

Blocked by ticket 11 (one native floor or two): a port to Windows is written once, in whichever language stays.

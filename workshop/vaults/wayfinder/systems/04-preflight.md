type: prototype
status: claimed by fa0985e4
blocked-by: none

## Question

Build the already-done check run before work starts: code searches master, PRs, session cards and UNDONE.md for the task's words; hookkit.ask says done, partly or new

Evidence: 7+ cards found the task already on master (2026-11-29_iEnvLKeP: 2 of 8 "favorite tasks" real); the fix
queue of 2026-12-13 had to re-check every item by hand. Build on .claude/skills/already-done/already.py (commits
and PRs touching the same files) and graphify (`graphify query`). Answer: `preflight "<task words>"` prints
DONE / PARTLY / NEW with the commits, PRs, cards and UNDONE.md lines it matched; hookkit.ask decides only between
the matches. Check: the 10 fix-list items of 2026-12-13 (workshop/vaults/sessions/UNDONE.md "Probably done" group
has 57 to try) against a hand check.

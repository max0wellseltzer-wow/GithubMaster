type: prototype
status: closed 2026-12-15
blocked-by: none

## Question

Build the already-done check run before work starts: code searches master, PRs, session cards and UNDONE.md for the task's words; hookkit.ask says done, partly or new

Evidence: 7+ cards found the task already on master (2026-11-29_iEnvLKeP: 2 of 8 "favorite tasks" real); the fix
queue of 2026-12-13 had to re-check every item by hand. Build on .claude/skills/already-done/already.py (commits
and PRs touching the same files) and graphify (`graphify query`). Answer: `preflight "<task words>"` prints
DONE / PARTLY / NEW with the commits, PRs, cards and UNDONE.md lines it matched; hookkit.ask decides only between
the matches. Check: the 10 fix-list items of 2026-12-13 (workshop/vaults/sessions/UNDONE.md "Probably done" group
has 57 to try) against a hand check.

## Resolution

Built piece kits/limit/breath/breath.preflight (in the `systems` stack; installed here as .claude/bin/preflight.py):
`python .claude/bin/preflight.py "<task words>" [--files F ...] [--base master] [--no-prs]`. Code: `git log --grep`
on origin/<base>, the newest 200 PRs (gh api, any state, merged marked), session-card bullets, UNDONE.md lines, and
with --files the already-done skill's already.py (loaded by path). A line is kept when it holds half the task's
words (3+ letters, common words dropped), 8 per place. No match: NEW, no model call. Matches: one hookkit.ask call
says DONE / PARTLY / NEW with one line why; no verdict: UNJUDGED. Exit 3 on DONE, else 0.
Proof: `install.py --selftest` -> BREATH PREFLIGHT OK (PREFLIGHT OK: base, cards, UNDONE found; no match asks
nothing; no verdict is UNJUDGED); `benchGHM.py --stack kits/limit/breath/breath.preflight kits/limit/breath/breath.ship`
-> STACK OK; `benchGHM.py --stacks --only systems` -> ok; checkup 41 checks, 0 faults.
Check (live 2026-12-15, haiku): every 5th item of UNDONE.md's "Probably done" group, 10 items, against its
`[now: ...]` PR state checked by hand: 7 agree (5 DONE, 2 PARTLY where part was moot or closed). 2 wrong-ish: "Merge
PR #64" and "merge PR #81" (both closed unmerged) said NEW: the task is moot, not new; the verdicts lack a word for
"gone". 1 not countable: "task #8" was tagged "#8 merged" by collect.py (a task number read as a PR); preflight
said NEW and named the tag unverified.
Open: a fourth verdict (GONE: the PR it names was closed unmerged) if wave 5's bench shows sessions redo moot work.

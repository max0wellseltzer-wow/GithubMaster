---
name: referent-check
description: Before citing or acting on an identifier recorded earlier - a pid to kill, a sha from `git log -1` after a commit, a file:line from an old note, a count from an old run - check it still names the same thing - pid by image and start time (SAME / REUSED / GONE), sha by your own subject and a --before sha (MINE / NOT-MINE / NO-COMMIT), pushed sha by asking the remote (ON-REMOTE / NOT-ON-REMOTE), line by its text (SAME / MOVED / GONE), count by the exact command that made it (SAME-RULER / DIFFERENT-RULER). Use this whenever you are about to kill a pid from an earlier turn or session, quote a commit sha in a report or on the issue-41 mailbox, a `pull --rebase` fails right after a push, point Max at a line number from a note, or compare a count with an older count. Pairs with numbers-pass, receipt-report and consent-scope.
---

# referent-check

## The problem
An identifier outlives what it named, and still looks valid. All four happened in session 354b5502 (2026-10-27):
- pid 11008 (an old max-3f helper) had been reused by a new claude.exe, so killing it would have killed a live window;
- `git commit` did nothing (the pointers were already bumped), `git log -1` printed a peer's 1bb62e5, and that sha
  went onto #41 as "mine";
- the to-do note said the whisper hook was at settings.json L783; it was at L1274;
- "178 lint findings" vs "3912" was a different ruler (`--exclude "tv-*,experiments,data,ideas"` dropped), not growth.

## Procedure
1. When you record an identifier, record its fingerprint too: `python -I referent.py pid PID` prints image and
   start time; for a commit, note the HEAD sha *before* committing.
2. Before you use it:
   - `referent.py pid PID --image claude --start 2026-10-25T20:04:45Z` -> act only on SAME.
   - `referent.py sha REPO --subject "<your commit subject>" --before <old HEAD>` -> cite the sha only on MINE.
   - `referent.py line FILE LINE --text "<a unique piece of the line>"` -> on MOVED, cite the new line.
   - `referent.py ruler "<old command>" "<new command>"` -> compare counts only on SAME-RULER; otherwise re-run
     the old command exactly.
   - `referent.py pushed REPO <sha>` -> say "pushed" only on ON-REMOTE. It asks the remote with `git ls-remote`,
     so a failed `pull --rebase` after a push that did land is not mistaken for a failed push.
3. Exit 1 means drift: say so in the report instead of using the old identifier.

## Proof
`--selftest` 15/15 PASS (own pid SAME / wrong start REUSED / dead pid GONE; temp repo NO-COMMIT, NOT-MINE, MINE;
temp bare remote NOT-ON-REMOTE before the push, ON-REMOTE after it and for an older commit; line SAME / MOVED / GONE; ruler SAME and DIFFERENT naming `--exclude`). Real run 2026-10-27: root sha check
NOT-MINE against fb56c49, whisper_gate.py GONE from settings.json, "moment-whisper" L702 -> L704, the ruff pair
DIFFERENT-RULER, `pushed C:\Autotrade fb56c49` ON-REMOTE (origin main, tip c54d547), pid 10112 fingerprint `claude` started 2026-10-26T01:04:45Z.

## Limits
pid start times come from PowerShell's Get-Process on Windows (about 1 s per call). `sha` matches the first line
of your message exactly, so a hook that rewrites subjects reads NOT-MINE. `ruler` compares tokens, not meaning:
two spellings of one scope read DIFFERENT. A SAME line verdict only means the text is still there.

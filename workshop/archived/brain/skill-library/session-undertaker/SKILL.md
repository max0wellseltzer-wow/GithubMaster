---
name: session-undertaker
description: Decide whether a Claude Code session is finished by reading only the tail of its transcript - the last three messages Max typed, the last reply, open promises in it ("I'll", "next I", "not yet", "remaining"), tool calls that never got a result (died mid-call) and who spoke last - and give REOPEN (unfinished), HARVEST (finished, but its shas, paths or PR numbers should go to the mailbox first) or CLOSE (nothing left). Use this whenever Max asks which sessions can be closed, which ones died, whether a peer finished its job, before closing terminals to free RAM (idle-load-sweeper), or before archiving transcripts. Reads only; it never closes, archives or deletes - a transcript is deleted only after it is archived.
---

# session-undertaker

## The problem
2026-10-26: five sessions were open on a 3.9 GB PC. Deciding which could close meant opening each transcript by
hand - and one (612018fd) had died before answering Max's last ask, which only showed up by luck.

## Procedure
1. `python undertaker.py --days 1` (all recent) or `python undertaker.py 612018fd` (one, by id prefix).
2. REOPEN: say why (Max spoke last / unanswered tool call / the promise words) and what the last ask was.
   The session running this check is always REOPEN (its own call is in flight) - ignore that row.
3. HARVEST: copy the listed outputs to the #41 mailbox note (mailbox-post) before anyone closes it.
4. CLOSE: tell Max it can close. Closing the window is his click; session-roster `--idle-plan` gives the PID.

## Proof
`--selftest` 6/6 PASS. Live 2026-10-27, 1 day, 11 transcripts: this session REOPEN (own Bash call open); aa34c23a
REOPEN (last reply says "I'll"); cf7844fb, cda4f400, dd4bf7d7 HARVEST; 6 CLOSE.

## Limits
Reads the last 400 KB only. Promise words are a word list, so "I'll explain if you want" also counts - read the
`end:` line before reopening. A reply Max pasted back counts as his typing.

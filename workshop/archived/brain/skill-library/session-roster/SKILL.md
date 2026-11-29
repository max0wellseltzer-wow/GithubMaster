---
name: session-roster
description: List the Claude Code sessions on this PC - session id, name (custom title, agent name or AI title), working folder, last activity (ACTIVE / RECENT / IDLE, judged by the last user or assistant message, not the file's mtime) and the exact resume command for each - and say which session holds the pen by matching the open writer claim's label to the session names. Reads only the head and tail of each transcript, so it is instant. Ships roster.py. Use this whenever Max asks "who has the pen", "which session is that", "give me the session name of the instance that has the pen", "how do I use the session ID to open it back up", "is max-a1 running right now?", or before asking a peer on the mailbox issue to release the pen.
---
# session-roster

## The problem
A stuck pen blocks every landing, and Max had to hunt the holder by hand. e4e41a0f 10-09T04:19 "wait you don't have
the pen? some other claude code has the pen?", 05:42 "give me the session name of the instance that has not
released the pen", 05:43 "How do I use session ID to open it back up?"; 085faced 10-15T23:16 "max-a1 is operating
right now?"; 6317367e 10-06T04:14. writer-pen names the label of the holder, never the session or how to reopen it.
A run on 2026-10-16 listed 3 sessions active in the last 12 hours and "PEN: free".

## Procedure
1. `python roster.py --pen-chain C:\Autotrade\shared\writer.chain.jsonl` (add `--hours 72` or `--all` to look back).
2. The PEN line names the label and the matching session(s). If no name matches, the label's first word is the
   only clue: ask on #41 (mailbox-post) - never force-release (writer-pen).
3. To reopen a session for Max: give him the printed `cd "<folder>"; claude --resume <id>` line exactly
   (max-inbox: one action per step). A session with status ACTIVE is still running - do not resume it twice.
4. To close idle windows: `--idle-plan`, then run session-undertaker on each before Max says close.
5. The chain's hashes are not verified here; for a landing decision run `python -m tv_core.writer status`.

## Usage
```
python roster.py --pen-chain C:\Autotrade\shared\writer.chain.jsonl --hours 12
ACTIVE 10-16 01:26  4443f5bc  land-c4-followup-branch                             C--Users-Max
         cd "C:\Users\Max"; claude --resume 4443f5bc-3467-49bf-bde7-783800f0d15c
PEN: held by 'max-a1 land E81' since 2026-10-16T03:40:00Z (pid 1688) -> session aaaa1234
     (never force-release; writer-pen)
python roster.py --find max-a1 --all        # find one session by name, id or folder
python roster.py --idle-plan                # IDLE sessions with a live process, own process chain spared; prints a Stop-Process line, runs nothing
python roster.py --selftest
```
`--projects DIR` for another transcript folder (default ~/.claude/projects), `--json`. Exit 0. Reads only.

## Proof
`--selftest`: 11 checks (24-hour window, subagent folders skipped, name priority, ACTIVE/RECENT, resume command, a
1.3 MB transcript read by head+tail only with the newest title from the tail, a truncated last line, pen holder by
the writer's CLAIM/RELEASE/OVERRIDE rule matched to the max-a1 session, --all/--find). Planted 6, caught 4 on the
first run; the survivors (reading the whole file; RELEASE ignored) got a byte-count test and a release test, and
the rerun caught 6 of 6. 2026-10-27: status by last message (a fresh file whose last message is 30h old is IDLE) and the idle plan sparing its own process chain.

Pairs with writer-pen (the lock itself), check-under-concurrent-writers, mailbox-post, momentum, autotrade-start.

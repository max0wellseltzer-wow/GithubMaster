# The handover drill

Question: when a session is cleared midway and a fresh Claude goes on from GHM's note alone (packet.state, checked by
packet.receipts), what is lost? Goal: three in a row that lose nothing that mattered.

## Outcome

| Job | Old note | New note |
|---|---|---|
| shop (practice) | lost 1 of 7 | kept the rule it had lost; 1 of 7 open, as it asked before committing |
| sales (practice) | lost 0 of 4 | not run again |
| find (practice) | lost 0 of 6 | not run again |
| page (final) | lost 4 of 8 | lost 0 of 8 |
| rota (final) | lost 3 of 7: it asked for the plan again and built nothing | lost 0 of 7 |
| move (final) | lost 5 of 5: it moved the one customer that was not to be touched | lost 0 of 5, over two /clears |

The three finals were run once each, in a row, and none was run again. The new note is longer: see `notes/`.

## What was lost, and what changed in packet.state

1. **Only the last message was given.** A rule typed two messages earlier was gone. Now every message is given, a short one with what it answers.
2. **A second /clear lost the job**, since the last message was then "Go on." What was typed is now carried over.
3. **A reply stopped halfway has no Stop**, so the note was one message old, and packet.receipts told the next session
   to ignore the true task line. SessionEnd now writes the note too. A compaction mid-reply had the same fault.
4. **The last reply was cut at 400 characters**, at its start, where "what is left" is said last. Now its start and end, 1,000 characters.
5. **An answer picked in a question box, and a slash command's own words, were not counted as typed.** A skill's text was.
   These came from reading the code, not from a lost check; the selftest holds them.

## How

`arenas.py` holds the jobs, the person's messages and the checks; `python -B arenas.py grade NAME DIR` marks a folder.
`sessions/` holds the first sessions' replies word for word, `notes/` every note given. `drill.py` makes the notes.
First and second sessions were helpers of the same model (lean-worker); the second got the note and "Go on." once.
Sales got it twice, and so did move with the new note, with a /clear in between.

## Limits

- The helpers' transcripts are not kept on this machine, so each was put back together from the messages, the replies
  and the files edited. The hooks were run by `drill.py`, not by a real /clear.
- One run a job: enough to find losses, not to give a rate. The jobs are small, three or four messages each, and were
  written by the same session that made the change.
- After reading the rota session's long plan, and before any final was resumed, the room for "what was said just before" was raised from 700 to 2,200 characters.
- "move" with the old note got one "Go on.", so its unmoved customers (3 of its 5) partly count work not yet asked for; touching acme does not.
- The packet lives in the git folder on one machine. A cloud container that is taken away takes it along.
- The note is on in GithubMaster itself since this drill (Max, 2026-12-26: "yes").
- The small layout (packet.handbrief) still gives only the last message.

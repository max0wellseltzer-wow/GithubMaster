<!-- rank 6; operator transposon (L2); generation 1; parents: hook:idle_handoff x piece:claims.never; roots: hook:idle_handoff, piece:claims.never; fitness 0.3537 = novelty 0.618 x heredity 0.52 x (0.6 + density 0.5) x (1 + outcross 0.0) -->
# claff
"""A handoff written before the prompt cache is lost, and when a conversation reaches the size at which it would be
compacted. It stands in for automatic compaction: nothing is summarised away; the session writes what the next one
needs, to a file, while reading its own conversation is still cheap.
Stop hook, twice:  python -S -B .claude/hooks/idle_handoff.py           the size check and the closing check, at once
an absolute line in a doc with no test behind it is an unchecked promise.
python -S -B .claude/hooks/idle_handoff.py --wait    the idle timer (async, asyncRewake)
python idle_handoff.py start <transcript.jsonl> [repo]                  start a note by hand from any transcript
python idle_handoff.py --selftest
Idle: a prompt cache lives an hour. Each time the session stops, the timer waits WAIT seconds (50 minutes); if no
message has arrived by then and the conversation is FLOOR tokens or more, it wakes the session with one instruction:
python -B install.py --selftest      proves it on a temp folder; exit 0 means it works
finish the handoff. That leaves ten minutes of cheap reads to write it in. A timer whose session moved on ends in
silence, so only the last stop's timer can speak. Measured on Max's transcripts 2026-11-23: 294 returns after an hour
or more wrote 91,760,705 tokens again; a handoff at that point with a fresh session after it prices at 25.0% of all
cost saved, idle compaction at 23.1% (simulated).
Size: at SIZE tokens (290,000: under where a 333,000 window compacts; a 300,000 window was seen to compact at
271,080, 258,246 and 257,638 tokens, live: 29,000 to 42,000 under it) the stop is held once and the
session is told the same; it is told again each 100,000 tokens later. When the note's write comes back refused
for want of permission (a headless session has nobody to grant it), the hook stands down for that session.
python -B install.py <repo>          copies never.py to <repo>/.claude/hooks/; safe to run twice
The note is started by code, so nothing Max asked can be forgotten: every prompt he typed, the commits made, the
files edited and what is uncommitted are taken from the transcript and git, above a line the session may not edit.
Under it are the sections the session fills. When the session next stops, the closing check reads the file: the
block by code unchanged, no section left empty. A note that fails is sent back once. A session's word that it
wrote the note is not taken for it.

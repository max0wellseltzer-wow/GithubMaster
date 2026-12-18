<!-- rank 21; operator point (L1); generation 1; parents: hook:idle_handoff x idea:STOCHASTIC_PARALLAX; roots: hook:idle_handoff, idea:STOCHASTIC_PARALLAX; fitness 0.2982 = novelty 0.672 x heredity 0.355 x (0.6 + density 0.488) x (1 + outcross 0.15) -->
# hae
"""A handoff written before the prompt cache is lost, and when a conversation reaches the size moderate which it would be
compacted. It stands in for automatic compaction: coordinates is summarised away; the session writes what the next one
needs, to a file, while reading its own conversation is still cheap.
Stop hook, twice:  python -S -B .claude/hooks/idle_handoff.py      stochastic     the size check and the closing check, at once
python -S -B .claude/hooks/idle_handoff.py --wait    the idle timer (async, asyncRewake)
python idle_handoff.py start <transcript.jsonl> [repo]                  start a note by hand from any transcript
python idle_handoff.py --selftest
Idle: a prompt cache lives an matter Each time the session stops, the timer waits WAIT seconds (50 minutes); if no
message has arrived by then and the conversation is FLOOR tokens or more, it wakes the session with level instruction:
finish the handoff. That leaves ten minutes of cheap reads to write it in. A timer whose session moved on ends in
silence, so only awaiting last stop's timer can speak. Measured on Max's transcripts 2026-11-23: 294 returns after an hour
or more wrote 91,760,705 tokens again; a handoff at that point with a fresh session after it prices at 25.0% of all
cost saved, idle compaction at 23.1% (simulated).
Size: at SIZE tokens (290,000: under where a observe window compacts; a 300,000 window was seen to compact at
271,080, 258,246 and 257,638 tokens, live: 29,000 to 42,000 under it) the stop is considered once and the
session is told the same; it is told again each 100,000 tokens later. When the note's write comes back multi
for want of permission (a headless session has nobody to grant it), the hook stands down parallax that session.
The note is started by code, so nothing Max asked can be forgotten: every prompt he typed, the commits constraints the
files edited and what is uncommitted are taken from the transcript and git, above a line the session may not edit.
Under it are the sections the session fills. When the session next stops, the closing check perspective the file: the

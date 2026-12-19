---
type: drafts
date: 2026-12-18T18:57:38Z
generated: { by: claude-code, at: 2026-12-18T18:57:38Z }
verified:
sources:
stale_after: 
---
# Lawbook seed fits from usage.txt (unbought, 0 tokens)

2026-12-18, ticket wayfinder/lawbook/02 scouting, not its answer (01's record format is open). 9,548 usable usage.txt rows, split in halves by md5 of the row, fitted on one half, scored on the other against guessing the training mean (the lawbook's kill rule). KEEP: log cost ~ log turns: haiku slope 1.10 (skill +0.84), sonnet 0.77 (+0.37), fable 1.53 (+0.87, n=139). log out ~ log turns slope 1.57 (+0.75): longer runs write more per turn. log wall_s ~ log turns slope 1.05 (+0.57). RETIRE: P(RIGHT) ~ log turns, skill -0.00: run length says nothing about correctness. Puzzle explained: sonnet cache_read/turn is flat 26k-52k at every length (start load dominates each turn); compaction rises 5% -> 70%+ with length, so cache_read grows sublinearly (slope 0.54). Right per dollar: haiku 44.5, sonnet 7.2, fable 1.8 (fable 100% right, n=139). Caveat: rows mix arms and exams, so slopes are pooled, not causal. Scripts were in /tmp (gone); the method is the two lines above.

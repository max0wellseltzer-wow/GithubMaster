type: research
status: open
blocked-by: 9

## Question

Which cloud job re-learns the tables, replays them and reports drift, and when does it run?

Answered by a design Max agrees to and one dry run. The cloud layer of the lace is what runs while no session is
open: re-learn the tables from new transcripts, replay them (0 model tokens), prune links that stopped paying, and
write one line of drift for Max. Candidates: a step in the saved workflow `lace-loom` (already has Measure), a
scheduled cloud task, or a SessionEnd hook on the PC. It waits for ticket 09 because a cloud job has nothing to
learn from until the PC's learning can reach it. The `sleep` kit family was agreed for exactly this kind of
offline tidy-up (first-whole-preset ticket 19).
Made 2026-12-04 by makeGHM.py.

type: task
status: closed 2026-12-04
blocked-by: none

## Question

Does the neural-lace survey call armsGHM.py --digest instead of hand-written usage.txt aggregations?

A line in the Survey prompt of `.claude/workflows/neural-lace.js` naming `python -B workshop/bench/armsGHM.py
--digest`; round 1 survey agents ran three hand aggregations of usage.txt (2-2.9 KB each).

## Resolution

Yes, 2026-12-04. The Survey prompt of `.claude/workflows/neural-lace.js` runs `armsGHM.py --digest` and says not to
aggregate usage.txt by hand; Survey and Design also read this map's kept and killed strands. Proof: `flowGHM.py check neural-lace` FLOW OK.

- 2026-12-06: undone on Max's word (ticket 03): the Survey no longer calls `armsGHM.py --digest` (+59% tokens, p 0.006).
  The rule against aggregating usage.txt by hand stays in the Survey prompt.

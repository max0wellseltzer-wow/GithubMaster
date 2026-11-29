---
name: graveyard-evidence-split
description: Separates the six dead rows of GRAVEYARD.md into those with numbers and a receipt and those resting on a memory note alone. Use this whenever a graveyard verdict is cited.
---

# graveyard-evidence-split

1. Read the whole table with `sed -n '1,40p' GRAVEYARD.md`.
2. Find the rows resting on the memory note alone with `grep -n 'memory: autotrade-strategy-state' GRAVEYARD.md`. Every other row of the 6 carries numbers such as counts, a p value or a commit sha.
3. Today two rows (short-horizon prediction, breadth) cite only the memory note.
4. List those two as the verdicts to re-prove. Nothing here is tradable.

Born from: lens-verbalized. Lens: pilot. Parents: dead-lane-check, memory-number-ban.

Status: Method judged by two blind Sonnet judges (useful 3, 3; fascinating 2, 2). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.

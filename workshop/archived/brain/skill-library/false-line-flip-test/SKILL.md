---
name: false-line-flip-test
description: Use this whenever a restart plan needs a labelled what-if run, to flip one absolute line of RESTART v2 into its false opposite and count which other lines lean on it, reporting only.
---

# false-line-flip-test

1. Run `grep -n -i -E "supersede|never|always|must|only" plans/RESTART_2026-10-13_v2.md` to list the absolute claims.
2. Pick one line and write its false opposite labelled PLAY in your reply, never in the file.
3. Count the other lines sharing its key noun with grep -c. Each hit is a line the false claim would move.
4. If step 1 prints nothing or the count is 0, the result is empty. No absolute claim carries weight, so this provocation moves nothing here.

Born from: register. Parents: cold-reader-round, stop-line-contrary-count.

Status: Read and kept by a living Claude (useful 2, fascinating 2): flipping one absolute line and counting what leans on it is a cheap new load test for a plan. Commands checked, status PASS. Not yet shown to help on a real task.

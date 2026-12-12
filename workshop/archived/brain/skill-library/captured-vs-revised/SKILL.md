---
name: captured-vs-revised
description: Score a forward test on the prices it saw live, not the vendor's later revisions. Use on any forward test or paper-trading result.
---

# captured-vs-revised

1. Confirm signals and scoring read the same stored values.
2. Diff captured and revised series; report the share of bars that differ.
3. Rescore on captured prices. If the edge vanishes, it was the revision.

Parents: Trap X10 x tv-forward

Status: Method only: not yet tested on this project.

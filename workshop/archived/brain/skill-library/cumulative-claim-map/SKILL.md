---
name: cumulative-claim-map
description: Keep a cumulative map of claims across sources with changed verdicts marked. Use this whenever the same claim is checked again after new data.
---

# cumulative-claim-map

1. Append each new verdict to a map file with date.
2. Compare with the previous verdict for the same id.
3. Mark changes as CHANGED with old and new bin.
4. Report changed items first, since they show earlier error.

Parents: anniversary-view (same point across earlier rounds) x lane-resurrection (stale verdicts) x TRIAGE

Status: Method only: not yet tested on this project.

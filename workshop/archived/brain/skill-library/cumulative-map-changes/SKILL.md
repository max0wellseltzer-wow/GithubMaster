---
name: cumulative-map-changes
description: Keep a cumulative map of verdicts and mark which ones changed between rounds. Use this whenever a document is triaged a second time.
---

# cumulative-map-changes

1. Load the previous CLAIMS.json and the new one.
2. List claims whose bin or grade differs.
3. For each change write the reason and the evidence file.
4. Report the changes first, then unchanged counts.

Parents: kruskal-count (chains of supersession) x referent-check (verify old identifiers before acting) x TRIAGE cumulative map with changed verdicts

Status: Method only: not yet tested on this project.

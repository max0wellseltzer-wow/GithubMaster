---
name: move-map-dead-destinations
description: Test every destination named in brain/_the-move/move-map.md for existence today. Use this whenever Max wonders whether things that were moved are still where the map says.
---

# move-map-dead-destinations

1. Pull every arrow target or second path column from brain/_the-move/move-map.md.
2. Test each with ls and git ls-files.
3. Print present, missing and untracked counts, and for missing ones run git log --diff-filter=D -1 to find when each left.

Parents: access-check (read-only probe of what is reachable) x fog-of-war (stale versus fresh) x S4 cheap decider first

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 0). Not yet run or tested on this project.

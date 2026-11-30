---
name: sleep-sources-staleness-rate
description: Turns the worry that the sleep pass reads stale or missing inputs into two counted rates by checking each entry in brain/_sleep/sources.txt. Use this whenever sleep pass output feels thin or untrusted.
---

# sleep-sources-staleness-rate

1. Read brain/_sleep/sources.txt, skip lines starting with #, and keep the remaining entries.
2. For each path run Test-Path and read LastWriteTime with Get-Item, treating both sides of the backup line separately.
3. Compute the missing share and the share untouched for 30 days against today.
4. Report both rates with denominators and name the entries causing them.
5. Do not edit the file, even though the brain may.

Born from: register. Lens: Marcus Aurelius, view from above. Parents: plant-the-bug, two-points-law-check.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Not yet run on real work.

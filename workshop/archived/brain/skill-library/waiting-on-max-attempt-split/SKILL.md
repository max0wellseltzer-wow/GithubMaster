---
name: waiting-on-max-attempt-split
description: Use this whenever BUILD_LOG_2026-10-07_opus-2.md ends with items waiting on Max and you need to know which were handed back without trying a still-possible version.
---

# waiting-on-max-attempt-split

1. Run `sed -n '/^## Waiting on Max/,$p' BUILD_LOG_2026-10-07_opus-2.md | grep '^- '` to list the handed-back items (8 today).
2. For each, search the log body above it for an attempt and mark ATTEMPTED or UNATTEMPTED.
3. For each unattempted item, name a version that needs no one, for example saving a first slice of Kraken data now, since the log says only a rolling year of funding history is kept.
4. Report the count of UNATTEMPTED items.

Born from: find-possible-version. Parents: max-inbox, review-items-settled.

Status: Read and kept by a living Claude (useful 2, fascinating 1): splits items handed to Max into attempted and unattempted, and names a version that needs no one; max-inbox only harvests them. Commands checked, status PASS. Not yet shown to help on a real task.

---
name: contracts-optional-no-default
description: Use this whenever CONTRACTS.md is read as complete, to list optional fields with no default and no date, where absence has no recorded meaning.
---

# contracts-optional-no-default

1. Run `awk -F'|' 'NF>5 && $4 ~ /no/ && $5 ~ /^ *$/ {print $2,$3}' CONTRACTS.md` to print optional fields with an empty default column.
2. Run `git log --format=%ad --date=short -3 -- tv-core/tv_core/contracts.py` to get the dates the file never records.
3. For each printed field, draft what a reader should assume when it is absent, with the latest source date, in a separate report. Never edit CONTRACTS.md.

Born from: negative-space. Lens: Parable of the lost sheep (Luke 15). Parents: decision-menu, nightly-absence-and-overlap.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.

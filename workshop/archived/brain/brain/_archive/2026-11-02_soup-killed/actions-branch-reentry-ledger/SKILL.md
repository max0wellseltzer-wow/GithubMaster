---
name: actions-branch-reentry-ledger
description: Use this whenever an analysis of data/stocks/ACTIONS.jsonl excludes a slice, to log the untaken branch with a re-entry command that dormant records could be revived by.
---

# actions-branch-reentry-ledger

1. Stream the file with Select-String, never loading all 416414 lines, and count lines per kind.
2. For each excluded slice, write its predicate, count, first line number, and utc range.
3. Write the exact Select-String command that reproduces the slice.
4. Present the ledger in the reply only.

Born from: operation. Lens: Biomimicry. Parents: guard-log-holes, actions-fetch-age.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Not yet run on real work.

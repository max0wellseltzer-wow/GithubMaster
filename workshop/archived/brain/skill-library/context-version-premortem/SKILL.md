---
name: context-version-premortem
description: Use this whenever CONTEXT.md must be read as already failed, starting from its version-pinned claims that go stale first.
---

# context-version-premortem

1. List version claims with `grep -n -i 'v[0-9]' brain/CONTEXT.md | cut -c1-120`.
2. Assume each has gone stale and write the cause in one line.
3. Mark which claims the last line, the snapshot.ps1 change, already covers.
4. Report the uncovered ones. Edit nothing.

Born from: free-play. Lens: Klein's premortem. Parents: pinned-versions-named-in-tests, db-replication-ledger.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 1). Its commands ran, status PASS. Not yet shown to help on a real task.

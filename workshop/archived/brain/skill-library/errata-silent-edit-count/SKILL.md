---
name: errata-silent-edit-count
description: Counts deleted and duplicated lines in the history of tv-lab/errata.md, which is meant to be append-only, to expose silent edits to entries other sessions rely on. Use this whenever the errata is called frozen.
---

# errata-silent-edit-count

1. Run `git log -p --format= -- tv-lab/errata.md | grep -c '^-[^-]'` to count lines ever removed or rewritten. An append-only file should give 0.
2. Run `sort tv-lab/errata.md | uniq -d | wc -l` to count exact duplicate lines.
3. For any nonzero count, run `git log --format='%h %s' -- tv-lab/errata.md | head -n 10` and name which later entries or plants cite the changed text, since they carry the cost. Report only.

Born from: mechanism. Lens: Ubuntu. Parents: errata-entry-census, shared-ground-errata-census.

Status: Method judged by two blind Sonnet judges (useful 3, 3; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.

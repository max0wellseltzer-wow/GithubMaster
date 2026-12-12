---
name: ledger-health-two-eyes
description: Checks tv-ledger health by setting measured counts beside the savings notes, unmerged. Use this whenever a folder has no mention in the notes.
---

# ledger-health-two-eyes

1. First eye, the notes: run `grep -c 'tv-ledger' brain/savings/savings.md`, which should print 0.
2. Second eye, the folder: run `find tv-ledger -type f | wc -l` and `git log -1 --format=%cs -- tv-ledger`.
3. Write each eye's finding in its own column without merging them.
4. Flag only a mismatch, such as zero mentions but recent commits. Report only.

Born from: empty-job. Lens: Two-Eyed Seeing (Mi'kmaw). Parents: savings-evidence-status, settings-health.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.

---
name: archive-restore-web
description: Wires each record in receipts/2026-10-13_branch_archive.jsonl as branch, tag, verify, delete, restore, and lists links that are broken or idle. Use this whenever a branch is about to be deleted or restored.
---

# archive-restore-web

1. Run python -I to load the 43 lines of receipts/2026-10-13_branch_archive.jsonl and group them by deleted_by and repo.
2. Flag records where branch_deleted is true and tag_verified_live is not true.
3. Flag records whose restore text lacks that record's own tag or head_sha.
4. Sort by checked_utc and list the five oldest. Their restore lines are idle by design, so mark them keep, not clutter.
5. Report only and change no tag or branch.

Born from: register. Lens: Zhuangzi's useless tree. Parents: tag-archive-before-branch-delete, branch-harvester.

Status: Method judged by two blind Sonnet judges (useful 2, 3; fascinating 1, 1). Not yet run on real work.

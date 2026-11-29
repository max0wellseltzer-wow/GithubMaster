---
name: archive-record-redundancy
description: Use this whenever branch archive receipts are trusted for restores. It counts fields derivable from other fields and the check dates, showing what a record never says about branch content.
---

# archive-record-redundancy

1. Run `python -c "import json;r=[json.loads(l) for l in open('receipts/2026-10-13_branch_archive.jsonl')];print(len(r),sum(x['tag']!='archive/'+x['branch'] for x in r),sorted({str(x['checked_utc'])[:10] for x in r}),sum(x['tag_verified_live'] is not True for x in r))"`.
2. Restate a record three ways; if tag follows branch, it adds nothing.
3. Name gaps: no merge status, no commit subject, no re-check after checked_utc.

Born from: negative-space. Lens: Shannon's restatement. Parents: archive-restore-web, branch-harvester.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.

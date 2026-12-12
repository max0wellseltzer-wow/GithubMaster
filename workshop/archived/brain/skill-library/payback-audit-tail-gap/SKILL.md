---
name: payback-audit-tail-gap
description: Use this whenever the payback audit is used to remove a hook or tool; it checks whether the audit records worst cases and catches or only typical cost.
---

# payback-audit-tail-gap

1. Run `grep -niE 'fires|worst|p95|caught|blocked|saved' brain/ideas/2026-11-01_payback-audit.md` from the repo root. It prints every numbered line in the 83-line audit that mentions fires, a worst case or a catch.
2. Read each fire line, such as the ruflo plugin hooks at 740 fires and 2.7-3.7 s, and note whether it gives only a typical delay with no worst-case figure.
3. For each item, list the worst delay and the rare failures it caught that the audit leaves out. Treat the downside of removal as uncapped wherever those are unrecorded.

Born from: negative-space. Lens: Convexity. Parents: audit-claim-recount, payback-claim-ids.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS, after one repair. Not yet shown to help on a real task.

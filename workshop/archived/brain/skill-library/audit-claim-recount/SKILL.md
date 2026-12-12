---
name: audit-claim-recount
description: Reruns the counts behind each fire total in the payback audit and records exit codes, not stderr text. Use this whenever an audit figure will justify removing something.
---

# audit-claim-recount

1. Run `grep -n -o -E '[0-9]+ fires[^,;)]*' brain/ideas/2026-11-01_payback-audit.md` to list every counted claim.
2. For each, rerun the read-only count the audit names and record its exit code, since empty stderr can hide a failed run.
3. Print one line per claim as RECOUNT item, stated, actual, exit, so the next worker can grep the mark. Edit nothing.

Born from: register. Lens: Stigmergy. Parents: payback-claim-ids, payback-rerun-guard.

Status: Method judged by two blind Sonnet judges (useful 3, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.

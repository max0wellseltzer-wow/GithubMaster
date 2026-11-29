---
name: payback-rerun-guard
description: Use this whenever the 2026-11-01 payback audit may be rerun. It lists what the audit already excluded, which items lack a real path, and what a second pass would count twice. The songline idea is only partly useful here.
---

# payback-rerun-guard

1. Run `grep -n -i -E "not counted|removed|fires" brain/ideas/2026-11-01_payback-audit.md | head -20` to list excluded items and fire counts.
2. Treat the songline idea as an analogy. Keep only the useful part, which is one real path per audited item, and list the items that have none.
3. Compare the excluded list with each counted item and name any item a second run would count twice.
4. Report in the reply only. Never edit the audit.

Born from: mechanism. Lens: Idempotence. Parents: blast-radius-mutation, hostile-caller-pass.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.

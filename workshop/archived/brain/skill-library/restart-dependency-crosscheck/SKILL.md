---
name: restart-dependency-crosscheck
description: Use this whenever tv-guard/errata.md and the token-cuts note may both assume how restarts behave, to print where each leans on it.
---

# restart-dependency-crosscheck

1. Print hits with `grep -n -i -E 'restart|crash' brain/ideas/2026-10-29_token-cuts.md tv-guard/errata.md | cut -c1-140`.
2. Mark each hit as ours (a restart we trigger) or not ours (a crash or price we only observe).
3. Quote E5, where decide() crashed, beside the token-cuts line that depends on restarts.
4. Report whether the guard's crash path undermines the saving, with the lines as evidence.

Born from: counterweight. Lens: Stoic dichotomy of control. Parents: token-claim-measured-ratio, quit-test-restatement-count.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 1). Its commands ran, status PASS. Not yet shown to help on a real task.

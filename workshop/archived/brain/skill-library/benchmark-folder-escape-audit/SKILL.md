---
name: benchmark-folder-escape-audit
description: Use this whenever benchmark agents may have started real check_all runs outside their own folders, which G14 in the token cuts note flags but does not prevent.
---

# benchmark-folder-escape-audit

1. Run `grep -n -E 'G14|check_all|flagged' brain/ideas/2026-10-29_token-cuts.md | cut -c1-160` to list where the rule and the incident are written.
2. Write the colliding forces, namely cheap benchmarks against real runs with side effects.
3. Using git log with --name-only since 2026-10-29, list changes outside the benchmark folders that coincide with a benchmark.
4. Report the hits as flagged only. Prevent and edit nothing.

Born from: empty-job. Lens: Alexander's pattern language. Parents: token-cut-receipt-audit, token-cuts-survivors.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.

---
name: ledger-provenance-gap
description: Counts axis-ledger bullets that carry a commit-like id against all bullets, since runs and reruns are not recorded. Use this whenever a ledger verdict needs a run to cite.
---

# ledger-provenance-gap

1. Run `grep -c '^- ' brain/ideas/2026-10-31_axis-ledger.md; grep -c -E '^- .*[0-9a-f]{8}' brain/ideas/2026-10-31_axis-ledger.md`.
2. List invalid runs with `grep -n -i 'invalid' brain/ideas/2026-10-31_axis-ledger.md | cut -c1-140`.
3. Report bullets with no run id and invalid runs with no later rerun line. Do not edit.

Born from: negative-space. Lens: Alexander's fifteen properties. Parents: skip-reason-ledger, promise-ledger.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.

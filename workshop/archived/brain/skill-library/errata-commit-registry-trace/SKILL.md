---
name: errata-commit-registry-trace
description: Use this whenever an errata entry cites a commit, to check whether the registry chain ever recorded that commit and where in the chain it first appears.
---

# errata-commit-registry-trace

1. Run `grep -c 729f6db shared/registry.chain.jsonl; grep -c '^- E' tv-forward/errata.md` to get registry hits and errata entries.
2. If hits are above zero, run `grep -n 729f6db shared/registry.chain.jsonl | cut -d: -f1 | head -1` and compare the line against 3491 to see which half of the chain holds it.
3. Hits of zero are the residual, an errata claim the registry never recorded.
4. Stop after this one count and one halving.

Born from: bounded-fascination. Lens: Curie's residual. Parents: registry-recorded-nothing, chain-fork-guard.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.

---
name: rerun-sum-check
description: Sums the by_class counts in shared/organism.chain.jsonl and prints them twice to show a rerun gives the same answer. Use this whenever ARCHITECTURE.md and the chain need comparing without rewriting either.
---

# rerun-sum-check

1. Banned skill: counting the projects in ARCHITECTURE.md against the chain. The cage is the chain alone, numbers only, no architecture prose.
2. Run `grep -o '"by_class":{[^}]*}' shared/organism.chain.jsonl | grep -o '[0-9]*' | awk '{s+=$1} END {print s, "classified entries"}'`.
3. Run `wc -l shared/organism.chain.jsonl` before and after a second run of step 2. Both outputs must match exactly.
4. If the sum or line count changed between runs, report that the process is not idempotent. Never write to the chain.

Born from: cagewright. Lens: Idempotence. Parents: fugue-verifier, last-green-lookup.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.

---
name: audit-chain-sequence-gap
description: Walks tv-exec's audit chain for missing sequence numbers, broken links, or timestamps that go backward. Use this whenever the chain is cited as evidence.
---

# audit-chain-sequence-gap

1. Run `wc -l tv-exec/data/audit.chain.jsonl && head -n 1 tv-exec/data/audit.chain.jsonl | cut -c 1-200 && tail -n 1 tv-exec/data/audit.chain.jsonl | cut -c 1-200` to print the line count and both ends.
2. Run `grep -n "def " tv-core/tv_core/chain.py` to find the verify function, then call it to check the links.
3. Separately scan timestamps for any decrease.
4. Print the line count, first break and first time reversal.

Parents: toctou-append-audit (races and stale locks on append-only chains) x declared-count (counts must match) x HONESTY-organization-is-not-verification

Status: passed a job gate read by one Sonnet judge (useful 2, fascinating 0). Not yet run or tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.

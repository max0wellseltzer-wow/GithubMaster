---
name: empty-chain-touch-dates
description: Use this whenever agent_actions.chain.jsonl is treated as proof of what agents did, since it has 0 bytes and 0 lines.
---

# empty-chain-touch-dates

1. Run `git log --format=%ad --date=short -- shared/agent_actions.chain.jsonl | sort | uniq -c` to print the days the file was committed.
2. Run `wc -lc shared/*.chain.jsonl` to compare it with the sibling chains.
3. List days with commits elsewhere but no action line, and raise the question of which actions left no record. Report only.

Born from: birth-by-use. Lens: Leonardo's saper vedere. Parents: empty-chain-genesis-anchor, drift-empty-ledger-probe.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.

---
name: empty-chain-vs-absent-chain
description: Use this whenever an empty chain file is read as nothing happened, to compare it with what tv-forward logs expect was recorded.
---

# empty-chain-vs-absent-chain

1. Run `wc -c shared/drift.chain.jsonl` to confirm zero bytes.
2. Run `grep -c -i -E "chain|drift" tv-forward/progress.txt` to count progress lines that expect entries.
3. Imagine removing the file. If the count is above zero while the chain stays empty, report unwired rather than quiet.
4. Quote the first match with `grep -n -i drift tv-forward/progress.txt | head -n 1`. Report only.

Born from: counterweight. Lens: SCAMPER. Parents: chain-query, forward-no-outcome-columns.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.

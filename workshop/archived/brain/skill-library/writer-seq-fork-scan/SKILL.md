---
name: writer-seq-fork-scan
description: Checks writer chain seq numbers for gaps, repeats and two rows sharing one prev hash. Use this whenever branches or sessions both appended to the writer chain.
---

# writer-seq-fork-scan

1. Read seq, hash and prev from shared/writer.chain.jsonl.
2. Report the count of missing seq values, repeated seq values and prev hashes used twice.
3. Run git log --oneline -- shared/writer.chain.jsonl and name any merge touching it.
4. Print the residual counts even when zero.

Born from: round-one. Lens: pilot. Parents: chain-query, toctou-append-audit.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 0, 1). Not yet run on real work.

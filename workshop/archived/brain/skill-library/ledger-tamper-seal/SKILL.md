---
name: ledger-tamper-seal
description: Prove the lineage ledger was only appended to, using git history and a hash of each earlier prefix. Use this whenever the ledger is cited as an unbroken record.
---

# ledger-tamper-seal

1. List commits with git log --format=%h -- skill-library/lineage-ledger/LINEAGE.jsonl.
2. For each consecutive pair, check the older file is a byte prefix of the newer using git show and cmp.
3. Report any pair that fails with sha.
4. A pass shows append only for committed states, not for edits between commits.

Born from: round-one. Lens: pilot. Parents: uncommitted-record-sentinel, record-row-append.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 0, 1). Not yet run on real work.

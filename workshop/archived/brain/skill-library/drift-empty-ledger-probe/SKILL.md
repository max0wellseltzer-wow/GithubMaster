---
name: drift-empty-ledger-probe
description: Treats an empty drift ledger as a finding and decides whether it means no drift or no writer. Use this whenever drift.chain.jsonl shows zero rows.
---

# drift-empty-ledger-probe

1. Run `wc -c shared/drift.chain.jsonl; git log --oneline -- shared/drift.chain.jsonl` to confirm zero bytes and show any history.
2. Run `grep -rl --exclude-dir=.git drift.chain .` to list every file that names the ledger, then mark which ones write to it.
3. State two readings, no drift and never written, and name the decider: a writer shown to run.
4. Do not call it clean until that writer has run.

Born from: round-one. Lens: pilot. Parents: chain-query, db-replication-ledger.

Status: Method judged by two blind Sonnet judges (useful 2, 3; fascinating 2, 2). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.

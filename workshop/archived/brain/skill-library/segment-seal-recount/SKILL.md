---
name: segment-seal-recount
description: Recounts the sealed segment named in the SEGMENT row of tv-forward/data/forward.chain.jsonl and checks its sha256, row count and head hash against the row. Use this whenever you trust the forward chain history that was moved out of the live file.
---

# segment-seal-recount

1. Run `head -1 tv-forward/data/forward.chain.jsonl | grep -oE '"(sha256|head|n|first)":("[0-9a-f]+"|[0-9]+)'`. It prints the SEGMENT row's expected sha256, head, n and first.
2. Run `sha256sum tv-forward/data/forward.chain.jsonl.000038523-000076859.sealed` and compare with body.sha256.
3. Run `wc -l tv-forward/data/forward.chain.jsonl.000038523-000076859.sealed` and compare with the range first to seq 76859. Check the last hash equals the row's prev, which should also be body.head.
4. Run `sed -n 2p tv-forward/data/forward.chain.jsonl | cut -c1-200` to check the live file continues at seq 76860. Report sums and mismatches; mutate nothing.

Born from: mechanism-card. Lens: pilot. Parents: chain-query, backup-witness.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.

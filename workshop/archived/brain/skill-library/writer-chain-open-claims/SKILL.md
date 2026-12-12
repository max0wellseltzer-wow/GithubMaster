---
name: writer-chain-open-claims
description: Use this whenever you need to read what shared/writer.chain.jsonl asks a session to do and when, and what it never records, such as an expiry for a claim.
---

# writer-chain-open-claims

1. Run `grep -o '"kind":"[^"]*"' shared/writer.chain.jsonl | sort | uniq -c | sort -rn`.
2. Treat each kind as an instruction, and note who must act and at which seq.
3. Count claims against entries carrying released_seq. The difference is claims with no recorded end.
4. Report that body holds no deadline field, so nothing says when an unreleased claim lapses.

Born from: negative-space. Lens: Mimamsa. Parents: chain-query, check-under-concurrent-writers.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.

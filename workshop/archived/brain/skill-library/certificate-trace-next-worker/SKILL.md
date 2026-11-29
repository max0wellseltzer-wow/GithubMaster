---
name: certificate-trace-next-worker
description: Use this whenever a worker must choose which entry in shared/certificates.chain.jsonl to reuse, reading each entry as a mark left for the next one.
---

# certificate-trace-next-worker

1. Tabulate marks with `grep -o '"outcome":"[^"]*"\|"check_tier":"[^"]*"\|"seconds":[0-9.]*' shared/certificates.chain.jsonl | sort | uniq -c`.
2. Count kinds with `grep -o '"kind":"[^"]*"' shared/certificates.chain.jsonl | uniq -c`.
3. List the three entries by seq with claim, check_tier and outcome. A REUSED entry with seconds 0.0 means no check ran.
4. Name which entry the next worker should rerun first.

Born from: wish. Lens: Stigmergy. Parents: reading-added-words, chain-fork-guard.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.

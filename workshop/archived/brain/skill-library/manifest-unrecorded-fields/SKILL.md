---
name: manifest-unrecorded-fields
description: Use this whenever a claim leans on data/stocks/MANIFEST.jsonl. It separates what each row shows from what a reader assumes, and lists the fields the rows never record, such as fetch time, a new hash after an append, and a reason.
---

# manifest-unrecorded-fields

1. Count the row kinds with `awk '/"sha256"/{a++} /"update"/{u++} /"why": ""/{w++} END{print a, u, w}' data/stocks/MANIFEST.jsonl`, which prints hash rows, update rows, and updates with an empty why.
2. Treat each row as a bare impression. Hash rows show bars, first and last but no fetch time. Update rows show no new sha256.
3. For one symbol, run `grep '"symbol": "ZYME"' data/stocks/MANIFEST.jsonl | tail -3` and list what the rows imply without showing.
4. Report the missing fields in the reply and leave the file unchanged.

Born from: negative-space. Lens: Stoic assent. Parents: manifest-update-assumption, record-row-append.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.

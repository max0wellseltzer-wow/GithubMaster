---
name: catalog-readback-record
description: Use this whenever the library catalog needs a second memory matrix. It drafts one readback record for brain/library/catalog.jsonl in the writer chain shape, without appending to C:\Autotrade\shared\readbacks.chain.jsonl.
---

# catalog-readback-record

1. Run `wc -lc brain/library/catalog.jsonl` and compare against 81669 lines and 45406884 bytes.
2. Run `head -3000 brain/library/catalog.jsonl | grep -o '"type": "[a-z]*"' | sort | uniq -c` for the type counts in the sample.
3. Draft one candidate body in the reply with path, lines, bytes and type counts. Use the body, kind, prev, seq and time_utc shape, and leave prev and hash to the chain writer.
4. State the conditions. The file must exist with that line count, and the readback becomes unverifiable once the catalog is rewritten. Never append to the chain.

Born from: wish. Lens: Dependent origination. Parents: record-row-append, chain-fork-guard.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.

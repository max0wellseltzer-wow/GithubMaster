---
name: chain-log-scamper-fields
description: Use this whenever tv-guard/data/session.chain.jsonl is judged by its easy allowed events. It applies substitute, combine, reverse and remove to each key.
---

# chain-log-scamper-fields

1. Run `awk '/"exit_code":0/{a++} /"exit_code":2/{b++} END{print a+0" allowed, "b+0" blocked, "NR" lines"}' tv-guard/data/session.chain.jsonl`.
2. For body, hash, kind, prev, seq and time_utc, write what a verifier loses if that key is removed or reversed.
3. Report only, never edit the file.

Born from: wish. Lens: SCAMPER. Parents: errata-promotion-scamper, chain-method-situation-map.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.

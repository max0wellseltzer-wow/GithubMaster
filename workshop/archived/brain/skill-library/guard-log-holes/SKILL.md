---
name: guard-log-holes
description: Lists what tv-guard/data/session.chain.jsonl never records and the share of rows with an empty summary or an unknown version, per day. Use this whenever you quote the guard log as evidence of what happened.
---

# guard-log-holes

1. With python -I list the keys under body in tv-guard/data/session.chain.jsonl. Print which of session id, working folder, model and tool result are absent.
2. Count rows with empty summary (hash e3b0c442, 8477 rows) and with claude_version "unknown" (13,464, last seen 2026-10-30) by day.
3. Count PowerShell rows per day after the tool was switched off on 10-31, and say if any remain.
4. Report the table.

Born from: negative-space. Lens: pilot. Parents: chain-query, chain-fork-guard.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Not yet run on real work.

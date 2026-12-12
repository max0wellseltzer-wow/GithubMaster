---
name: ledger-loss-rehearsal
description: Use this whenever the skill-maestro ledger might be lost or truncated and you need to know which record kinds could not be rebuilt.
---

# ledger-loss-rehearsal

1. Count record kinds with `grep -o '"kind": "[A-Z_]*"' shared/skill-maestro/ledger.jsonl | sort | uniq -c | sort -rn`.
2. Sum the SHEET_COST read fields with `grep -o '"read": [0-9]*' shared/skill-maestro/ledger.jsonl | awk '{s+=$2} END {print s}'`.
3. For each kind, state what would remain and what you would do first. Report only.

Born from: free-play. Lens: Premeditatio malorum. Parents: skill-maestro, findings-loss-rehearsal.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.

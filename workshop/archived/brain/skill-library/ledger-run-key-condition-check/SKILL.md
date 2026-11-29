---
name: ledger-run-key-condition-check
description: Checks whether every row in shared/skill-maestro/ledger.jsonl carries the run key that grouping depends on, and looks in tv-core/errata.md for a record of that. Use this whenever you group ledger rows by run.
---

# ledger-run-key-condition-check

1. Run `grep -v '"run":' shared/skill-maestro/ledger.jsonl | cut -c1-200` to print rows with no run id. The key counts suggest 23 of 24 have one.
2. Run `grep -n -i "ledger\|jsonl" tv-core/errata.md | head` to see whether errata ever records such a gap.
3. List what each row needs to exist: kind, t, run. State what ends if run is missing.
4. Print the evidence. Report only.

Born from: counterweight. Lens: Dependent origination. Parents: skill-maestro, record-row-append.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 0, 1). Its commands ran, status PASS. Not yet shown to help on a real task.

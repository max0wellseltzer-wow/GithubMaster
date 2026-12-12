---
name: ledger-tolerance-audit
description: Use this whenever a tv-ledger command may be accepting more than it should, to list what verify, append, check, report, repair and rule add tolerate and what each tolerance would stop later checks from catching.
---

# ledger-tolerance-audit

1. Read tv-ledger/progress.txt and take the subcommands from the line naming python -m ledger.
2. Read ledger/__main__.py as named there and note extra fields, case, whitespace or missing arguments that are accepted.
3. Run python -m ledger append --help and the same for repair and rule add, and record the stated inputs.
4. Write one line per command with what is tolerated and which check weakens if that becomes habit. Report only.

Born from: free-play. Lens: Postel and his critics. Parents: peer-verify, toctou-append-audit.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Not yet run on real work.

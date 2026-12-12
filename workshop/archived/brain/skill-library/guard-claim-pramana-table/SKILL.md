---
name: guard-claim-pramana-table
description: Compiles every D line of tv-guard/progress.txt into one source table, each tagged perception, inference, comparison or testimony, so other formats derive from it. Use this whenever a guard claim is cited as settled.
---

# guard-claim-pramana-table

1. Run `grep -n '^D[0-9]' tv-guard/progress.txt | cut -c1-110` to list the claims with line numbers.
2. Build one source table with columns line, claim, pramana. Tag perception for a quoted test result, inference for a stated consequence, comparison for a likeness to another part, testimony for Max or a document saying so.
3. Derive any summary or checklist from that table only, never by hand from the file.
4. Report the count per tag. Claims tagged testimony alone need a test before citing.

Born from: register. Lens: Nyaya pramanas. Parents: crucible-note-reads-vs-progress, citogenesis-check.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.

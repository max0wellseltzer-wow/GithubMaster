---
name: errata-entry-census
description: Use this whenever you rely on tv-guard/errata.md, which has only 6 lines in 5013 bytes, so each entry is very long. Counts entries, tags and gaps so no part goes uncounted.
---

# errata-entry-census

1. Surprise: six lines hold 5013 bytes, so entries run near a thousand characters and get skimmed.
2. Run `awk '{print NR, length($0), substr($0,1,60)}' tv-guard/errata.md`.
3. Run `grep -o '\[[A-Z]*\]' tv-guard/errata.md | sort | uniq -c` to count tags such as TRUST.
4. List the E numbers present and any gap. Check dates run oldest to newest, as append-only requires.
5. Report entries, tags and gaps. No edits.

Born from: birth-by-use. Lens: Samkhya. Parents: shared-ground-errata-census, quit-test-restatement-count.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.

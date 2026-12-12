---
name: errata-tier-audit
description: Tests whether MemGPT tiers do real work on tv-guard/errata.md and says so when it is only an analogy. Use this whenever someone proposes tier labels for a short append-only log.
---

# errata-tier-audit

1. Run `awk '{print NR, length($0), substr($0,1,40)}' tv-guard/errata.md` to see six long lines, one per entry.
2. Run `grep -o '\[[A-Z]*\]' tv-guard/errata.md | sort | uniq -c` to count the trust tags.
3. Conclude that the file is one archival store with no queue or eviction, so tiers are mostly an analogy here.
4. The no-rewrite guarantee can only be checked at the endpoint, in git log for this file, not by a tier label.

Born from: mechanism. Lens: End-to-end argument. Parents: own-writes-guard, superposition.

Status: Method judged by two blind Sonnet judges (useful 1, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.

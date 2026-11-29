---
name: errata-receipted-or-dormant
description: Sorts each line of tv-ledger/errata.md into receipted, with a named test or check, or dormant, a rule nothing would catch. Use this whenever errata is reviewed or a new rule is added.
---

# errata-receipted-or-dormant

1. Run `awk 'NF && !/^#/ {if ($0 ~ /test|check|assert|receipt/) r++; else d++} END {print "receipted", r+0, "dormant", d+0}' tv-ledger/errata.md`.
2. List dormant lines with grep -n -v -i -E 'test|check|assert|receipt'.
3. Repeat the count at the start of each working day and note changes.
4. Report only. Never edit the errata.

Born from: register. Lens: Yoga darshana. Parents: crispr-errata-immunity, decorative-check.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.

---
name: errata-owner-lineage-check
description: Tests whether the Bhanaka idea of named owners and two formats does real work on tv-blend/errata.md, by counting classes and owner mentions. Use this whenever a borrowed mechanism needs checking against actual rows.
---

# errata-owner-lineage-check

1. Run `grep -o "^- E[0-9]* \[[A-Za-z_]*\]" tv-blend/errata.md | awk '{print $3}' | sort | uniq -c | sort -rn` to count entries per class.
2. Run `grep -c -i "owner" tv-blend/errata.md`. Zero means no entry names an owner.
3. Exclude what it is not. Classes give candidate areas, and append-only is one format already, with no second format. Report it as analogy unless owners appear.

Born from: mechanism. Lens: Neti neti (Vedanta). Parents: errata-promotion-scamper, fire-idea-rows-and-visible-repairs.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.

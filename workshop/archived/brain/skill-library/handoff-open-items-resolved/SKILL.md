---
name: handoff-open-items-resolved
description: Checks whether asks left open in the db02b806 handoff were ever closed in later handoffs. Use this whenever a handoff ends on pending decisions with no outcome recorded.
---

# handoff-open-items-resolved

1. Read the last line of brain/handoffs/2026-11-01_0256_db02b806.md. It lists open asks but records no outcome, owner or close date.
2. Run `grep -c "Efimov" brain/handoffs/*.md` to see which handoffs mention one open item.
3. Visible is the ask. Hidden is whether it was settled. Label each ask closed, open or unknowable from files.
4. Report only and write nothing into the handoff.

Born from: negative-space. Lens: Zahir and batin. Parents: handoff-open-claims-price, cross-cutting-check.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.

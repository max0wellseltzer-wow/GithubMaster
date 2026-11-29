---
name: errata-endpoint-reread
description: Use this whenever an errata entry claims a fix, to reread it in another field's vocabulary and check whether the guarantee sits where the result is consumed.
---

# errata-endpoint-reread

1. Run Get-Content on tv-desk/errata.md and split the 19 lines into entries by their [class] tag.
2. Restate each fix as an auditor, then as a typesetter would, and note any word whose meaning shifts.
3. Mark where the fix acts, at the consuming end or at a middle step.
4. Report middle-step fixes that nothing at the end rechecks. Do not edit the file.

Born from: outside. Lens: End-to-end argument. Parents: errata-link-pass, exec-certificate-field-audit.

Status: Method judged by two blind Sonnet judges (useful 2, 1; fascinating 2, 2). Not yet run on real work.

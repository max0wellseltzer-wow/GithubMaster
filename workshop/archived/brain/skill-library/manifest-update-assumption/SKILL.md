---
name: manifest-update-assumption
description: Use this whenever a MANIFEST.jsonl sha256 row is read as current, to check what appended update rows and the axis ledger say about that.
---

# manifest-update-assumption

1. Run `awk '/"sha256"/{b++} /"update"/{u++} /"why": ""/{w++} END{print b,u,w,NR}' data/stocks/MANIFEST.jsonl` for base rows, update rows, empty why and total.
2. The silent assumption is that a base row's bars and sha256 still describe the file after APPENDED rows, and that an empty why means nothing happened.
3. Test it against the INVALID helper entry in brain/ideas/2026-10-31_axis-ledger.md, where an environment fault was not a verdict.
4. Print the evidence. Edit nothing.

Born from: counterweight. Lens: Shevirah and tikkun. Parents: ledger-missing-parent-rows, ledger-append-only-proof.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.

---
name: contract-fields-without-reasons
description: Lists optional fields in CONTRACTS.md whose description is a single word, so the author of the generated contract sees what readers cannot. Use this whenever tv-core contracts change or a field's meaning is unclear.
---

# contract-fields-without-reasons

1. Run `awk -F'|' '$4 ~ /no/ {n=split($6,w," "); if (n<2) print NR, $2, $6}' CONTRACTS.md` to print optional rows whose description is under two words. The last row, reason, is one.
2. Run `wc -l CONTRACTS.md` and compare with the 91 lines recorded.
3. Report each hit as a request for whoever edits tv-core/tv_core/contracts.py. CONTRACTS.md is generated, so never edit it here.

Born from: birth-by-use. Lens: Meadows on information flows. Parents: contracts-optional-no-default, meaning-drift.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.

---
name: claim-sample-input-presence
description: Checks whether claim_sample.py's silent assumptions hold, namely that verses.json sits beside it and that its checkable-claim pattern means something on a real spec file. Use this whenever claimcheck/sample.md is cited.
---

# claim-sample-input-presence

1. Run `find plans/what_survives_2026-10-30/receipts/scripts -name verses.json | wc -l`; the script reads that file at line 5 without a guard, so 0 means it cannot run here.
2. Apply the script's number test to the other object with `grep -cE '\b[0-9]{2,}\b' brain/ideas/2026-11-01_protocol-skills/refill/trading.txt` and compare with its 1119 lines.
3. Report the share of lines that would count as checkable, and note the hard-coded "of 222" in line 11 as unverified.

Born from: counterweight. Parents: citogenesis-check, actions-checked-assumption.

Status: Read and kept by a living Claude (useful 2, fascinating 1): checks a script's unguarded input and tests what its checkable-claim pattern means on a real file. Commands checked, status PASS. Not yet shown to help on a real task.

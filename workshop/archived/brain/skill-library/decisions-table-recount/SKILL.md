---
name: decisions-table-recount
description: Use this whenever brain/ideas/2026-11-02_idea-decisions.md is quoted for its decision counts and you need to know the table still adds up to what decide2.py printed.
---

# decisions-table-recount

1. Run `grep -o '| \(CARD\|HOLD\|LATER\|REPORT\|🛑 DROP\)' brain/ideas/2026-11-02_idea-decisions.md | sort | uniq -c` to recount the rows by decision.
2. Compare with the Counts line at line 8 of that file (CARD 11, REPORT 19, HOLD 101, LATER 440, DROP 162, total 733).
3. The script reads merged.json and merged2.json from a Windows scratchpad path, so rerunning it as written finds nothing; the copies sit in the archive data folder next to the script.
4. Report empty, stale or mismatched.

Born from: dormant-store-wake. Parents: decisions-symbiote-pass, idea-content-address.

Status: Read and kept by a living Claude (useful 2, fascinating 1): recounts the 733-idea decision table against its own Counts line, and says why the script cannot be rerun as written. Commands checked, status PASS. Not yet shown to help on a real task.

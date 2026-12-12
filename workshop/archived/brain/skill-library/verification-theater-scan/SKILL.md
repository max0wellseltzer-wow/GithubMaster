---
name: verification-theater-scan
description: Find checks that look rigorous but cannot fail, in a verification script or write-up. Use this whenever a document says verified and shows a script.
---

# verification-theater-scan

1. Open the script and mark each assertion.
2. For each, change the claim slightly and rerun; the check should fail.
3. List assertions that still pass.
4. Report them as theater and the claims depending on them as unverified.

Parents: weak-assert-scan (assertions that cannot fail) x equivalence-probe (does the plant change behaviour at all) x TRIAGE no verification theater

Status: Method only: not yet tested on this project.

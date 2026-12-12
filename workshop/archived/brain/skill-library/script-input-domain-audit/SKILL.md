---
name: script-input-domain-audit
description: Test a script on inputs outside the ones its author used to see where it breaks. Use this whenever a script is reused on a new dataset.
---

# script-input-domain-audit

1. List what the original input looked like, such as row count, columns and date range.
2. Create a second input differing in one respect, such as gaps, duplicates or a unit change.
3. Run and compare the outputs.
4. Name the first input property that changes the result.

Parents: programming-languages-researcher (input types and semantics) x ring-buffer (streaming edge behavior) x REFEREE

Status: Method only: not yet tested on this project.

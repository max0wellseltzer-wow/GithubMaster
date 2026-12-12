---
name: hook-start-conditions
description: Use this whenever a result from b3_flags.py is quoted, to list the exact start conditions and comparison fields it covers. Use this whenever a claim says hooks decide the same everywhere.
---

# hook-start-conditions

1. Run `grep -nE '\-S|\-B|returncode|stdout|stderr|time' brain/library/lean-study/pipeline/b3_flags.py` from the repository root.
2. List each flag and each compared field the output shows, and treat anything not listed as unmeasured.
3. If the output is empty, the file states no start flags or compared fields in those words, so no quoted result can be tied to a condition.

Born from: breed. Parents: hook-cost-ledger, hook-unwire.

Status: Read and kept by a living Claude (useful 2, fascinating 1): lists the flags and compared fields a quoted b3 result rests on; empty has a meaning. Commands checked, status PASS. Not yet shown to help on a real task.

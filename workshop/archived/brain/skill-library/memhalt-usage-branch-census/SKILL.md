---
name: memhalt-usage-branch-census
description: Compares the operations memhalt.ps1 advertises in its header with the branches its code actually has. Use this whenever a script's usage comment lists commands and you need to know which ones the code handles on purpose.
---

# memhalt-usage-branch-census

1. Run `grep -o -E '\.\.\. (resume|state)|memhalt.ps1 halt' tools/memhalt.ps1 | sort -u; grep -c -E '\$op -eq' tools/memhalt.ps1`. It prints three advertised operations and two branches.
2. Name the operation with no branch of its own. In the code, `state` works only by falling through to the final status lines.
3. Read the `halt` line to confirm the timer minutes default to 60.
4. Report whether any unknown word would also fall through and print state.

Born from: autopsy-luck-share. Parents: adversary-eye, scratch-landing-audit.

Status: Read and kept by a living Claude (useful 2, fascinating 1): advertised operations against code branches; finds the one that only works by falling through. Commands checked, status PASS. Not yet shown to help on a real task.

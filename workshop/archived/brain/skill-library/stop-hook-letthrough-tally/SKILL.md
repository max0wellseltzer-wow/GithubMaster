---
name: stop-hook-letthrough-tally
description: Use this whenever a Stop hook that fails open is trusted to catch unfinished asks, to list every exit that lets a turn end and whether any running total of those let-throughs is stored.
---

# stop-hook-letthrough-tally

1. Run `grep -n "return 0\|return 1\|return 2" skill-library/finish-everything/stop_hook_open_asks.py` and label each hit BLOCK (2), ALLOW with a stderr note, or ALLOW silent.
2. Count the ALLOW exits: no open ask, unchanged list after max blocks, no ledger argument, unknown argument.
3. Read decide() for what persists: the state file holds only a hash and a count, and it is unlinked when no ask is open, so no total of let-throughs survives a session.
4. Report the ALLOW count and whether any file records it. Do not edit the hook.

Born from: openendedness-meter. Parents: finish-everything, open-steps-sweep.

Status: Read and kept by a living Claude (useful 2, fascinating 2): lists every exit that lets a turn end in a fail-open Stop hook and shows no running total of let-throughs survives. Commands checked, status PASS. Not yet shown to help on a real task.

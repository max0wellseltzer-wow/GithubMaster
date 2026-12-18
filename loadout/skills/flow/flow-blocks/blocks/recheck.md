---
name: recheck
kind: check
does: Rerun one recorded claim's own command today and mark it HOLDS, BROKE or UNKNOWN.
in: inventory.md, last
out: recheck.md
cost: 2
---
Round {round}. The claim: the one `pick-next` just took ({last}).

Old claims rot: a session trusted one that stopped being true (memory: "judge claims before shipping them").
1. Find the command that showed it (PROOF.md names one per line; a memory fact may hold it in its body).
2. Run it as written, on today's code; on a throwaway copy if it writes.
- **HOLDS**: today's output says what the claim says.
- **BROKE**: it says otherwise. Keep the output; do not fix it in this block (the item goes to the owner or a `fix` run).
- **UNKNOWN**: no command, or it needs money, a model or a machine this session lacks; say which.
Append to {dir}/recheck.md: the claim, file:line, the verdict, the output line that decided it.

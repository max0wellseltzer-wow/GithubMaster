---
name: burst
kind: do
does: Work one block as one helper started clean with only its brief, then keep its hand-back.
in: last
out:
cost: 2
---
Round {round}. Last step: {last}.

1. `python -B {{GHM}}/loadout/kits/guide/flow/flow.split/flow_split.py --brief next`. STUCK or ALL DONE: do nothing here, note it, and move on (more-blocks ends the loop).
2. Give that brief, word for word and nothing else, to ONE Agent call (a general-purpose helper that can edit).
   Its effort is the block's `effort:` line (high or low). Add no summary of this conversation: the clean start
   is the point. The helper must end with HAND-BACK lines; the flow.split hook sends it back once if it does not.
3. Do not judge its work here and do not record it as done: the blind-judge block does both.
The note you pass to `done`: B<n>, the helper's made: and check: lines.

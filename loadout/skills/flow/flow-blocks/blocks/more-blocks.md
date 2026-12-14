---
name: more-blocks
kind: decide
does: Another block to burst (more), every block done (none), or a block failed its judge three times (stuck).
in:
out:
exits: more, none, stuck
cost: 1
---
Round {round}. Last step: {last}.

`python -B {{GHM}}/loadout/kits/guide/flow/flow.split/flow_split.py --status`, then `python -B {{GHM}}/loadout/kits/guide/flow/flow.split/flow_split.py --brief next` (read only its first line).
FLOW BURST -> exit more (the note names the block). ALL DONE -> exit none. STUCK -> exit stuck, and tell the
owner the block and the judge's words now, in one message.

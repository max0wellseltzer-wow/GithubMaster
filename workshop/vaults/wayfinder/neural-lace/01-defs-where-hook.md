type: grilling
status: closed 2026-12-06
blocked-by: none

## Question

May index.defs install a UserPromptSubmit hook (defs-where) on every prompt, where the kit promised no per-session cost?

Max's yes or no. Built and merged in PR #186: `loadout/kits/find/index/index.defs/defs_map.py --where NAME`
answers which live file defines a name; the hook adds that one line when a prompt asks where a name is defined, and
prints nothing otherwise. Rent: one Python start per prompt (not measured); saving ESTIMATE only (recall-exam:
128 where-rows, 125 right with the model, 11.8M cache-read). If no: keep `--where`, drop the hook from install.py.

## Resolution

Yes (Max, 2026-12-06): the defs-where hook stays in index.defs install. Proof: ticket 03 notes, 2026-12-05 A/B on the
recall-exam (haiku, 2 runs a side): 10/10 right both sides, 339k/406k tokens with the hook against 516k/455k without,
`--odds` +31% saving, p 0.029.

type: grilling
status: open
blocked-by: none

## Question

May index.defs install a UserPromptSubmit hook (defs-where) on every prompt, where the kit promised no per-session cost?

Max's yes or no. Built and merged in PR #186: `loadout/kits/find/index/index.defs/defs_map.py --where NAME`
answers which live file defines a name; the hook adds that one line when a prompt asks where a name is defined, and
prints nothing otherwise. Rent: one Python start per prompt (not measured); saving ESTIMATE only (recall-exam:
128 where-rows, 125 right with the model, 11.8M cache-read). If no: keep `--where`, drop the hook from install.py.

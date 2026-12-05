type: grilling
status: closed 2026-12-05
blocked-by: none

## Question

May index.defs install a UserPromptSubmit hook (defs-where) on every prompt, where the kit promised no per-session cost?

Max's yes or no. Built and merged in PR #186: `loadout/kits/find/index/index.defs/defs_map.py --where NAME`
answers which live file defines a name; the hook adds that one line when a prompt asks where a name is defined, and
prints nothing otherwise. Rent: one Python start per prompt (not measured); saving ESTIMATE only (recall-exam:
128 where-rows, 125 right with the model, 11.8M cache-read). If no: keep `--where`, drop the hook from install.py.

## Resolution

Yes, Max 2026-12-05. The hook stays in index.defs/install.py, and this repo's own sessions now run it:
.claude/settings.json UserPromptSubmit calls defs_map.py --hook. Proof, measured here: 44 ms on a prompt that asks
nothing; 1.8 s on "where is the function repo_arg defined?", answering loadout/settings_merge.py.
Faster since: defs_map.indexed(NAME) looks up one name instead of building every name's entry; a hit went from
1,775 ms to 285 ms (2026-12-05), with the same files as guard.index() on 385 names, a check now in the selftest.

# route: subagent hooks

Hooks and tools that shape what a lead sends to helpers and what comes back. Each piece folder has its own docstring and `--selftest`.
`route.reflex`, `route.nerve` and `route.dispatch` (answered by code, not the model) moved to `loadout/kits/reflex/route/`.

## One Task-prompt rewriter per stack

Several pieces answer a Task spawn with `updatedInput` (a rewritten brief): `route.pastecap` (only when `GHM_PASTECAP_EXTRA`
lists `abs`), `route.reader` (the "already read" line), `route.delegid`. Each is handed the original brief and the
host keeps one answer, so two of them on one stack lose one rewrite (the last writer wins; which is last is not set by the stack).
`route.reader`'s selftest shows the two outputs are independent. Pick one rewriter per stack. The pieces that only add context
(`additionalContext`: `route.dupspawn`, `route.pastecap` without `abs`, and the size note) combine freely.

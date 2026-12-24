# route: subagent hooks

Hooks and tools that shape what a lead sends to helpers and what comes back. Each piece folder has its own docstring and `--selftest`.
`route.reflex` (answered by code, not the model) moved to `loadout/kits/reflex/route/`.

A hook that answers a spawn with `updatedInput` rewrites the brief, and the host keeps one answer: at most one such piece
per stack. The pieces left here only add context, so they combine freely.

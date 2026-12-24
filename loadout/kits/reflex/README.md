# loadout/kits/reflex: code answers in place of the model

A reflex is a trigger that code answers, so the model spends no tokens on it: a knee-jerk that never reaches the brain.
Running the code costs CPU; that is fine. Model tokens are what a reflex saves.

## What belongs here (one test)

Does the piece **answer or decide something the model would otherwise spend tokens on**?

| Answer | Kind | Home |
|---|---|---|
| yes: it replaces a model turn or a model decision | reflex | here |
| no, it only wires, copies or runs other pieces (`hookkit.py`, `settings_merge.py`, installers, `hookd`) | glue | where it is shared (`loadout/kits/hookkit.py`, `loadout/`) |
| no, it adds context for the model to read (a card, a map, an index) | map | `kits/find/` |

Glue serves reflexes, but it is not one: put it here and this folder means "everything".

## Pieces

| Piece | What it answers |
|---|---|
| `route/route.reflex` | an exact read-only phrase (`status`, `staged`, `unpushed`, `today`, ...; `shortcuts` lists them) with a command's output; the prompt never reaches the model. Table: `.claude/reflexes.json`. Start a prompt with `claude:` to send it to the model anyway. It also stops a prompt once, with a warning, when the session sat idle over 60 minutes on more than 150,000 tokens: the cache has likely expired, so `/compact` or `/clear` first is cheaper |
| `route/route.dispatch` | which preset a task needs (`lean-long`, `lean-short` or `deep-read`), from a table of rules, and why: no model, no network. Not a hook: run it by hand, `python .claude/hooks/dispatch.py "<task>"` |
| `route/route.nerve` | the same hook behind a native first layer (Rust): about 1 ms to show a prompt is not a reflex, against about 50 ms in Python. Saves milliseconds, not tokens. Needs `rustc` on Linux or macOS; elsewhere its Python line answers the same. Installed INSTEAD of `route.reflex`: each refuses where the other is wired |

Install one: `python loadout/kits/reflex/route/<piece>/install.py <repo>`.

Pieces keep their names (`route.reflex`, `route.dispatch`, `route.nerve`): a piece is found by name alone, so stacks and presets did not change when these moved here from `kits/find/route/`.
The design notes are the neural lace: `workshop/vaults/wayfinder/neural-lace/`.

## Candidates still elsewhere (judged against the test, not moved)

- `kits/find/route/route.dupspawn`: refuses a Task whose brief was already sent this session. A guard that saves a whole helper run; borderline.

To add a reflex: say what model turn it replaces and how often that turn happens, keep it read-only and exact-match,
give it an escape to the model, and prove it fires with a `--selftest`. A copy-paste brief for building more:
`workshop/research/2026-12-19_zero-token-shortcuts-prompt.md`.

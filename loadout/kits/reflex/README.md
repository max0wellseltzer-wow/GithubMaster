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
| `route/route.near` | hears a request for a sleeping tool in words no row foresaw, by a word table kept in the repo; no model. Sure: the tool answers. Likely: the owner alone is told |
| `route/route.hands` | the simple jobs a session does in many turns, each one command done by code: replace, move (with its imports and links), bump, tidy, tables, JSON values, data files, what changed, a commit message. A person types `do: replace old new src` (no model request); a session runs `python .claude/hooks/route_hands.py replace old new src` once; anywhere, `ghm hands ...`. It writes, so it checks first, writes all or nothing, and `undo` takes it back. `do: list` shows every chore. |
| `moments/moments.base` | 46 plain questions with a tool's own output (`which files keep changing?`), and wakes 82 other pieces at their moment; one hook an event, 0 bytes at start. Table: `rows.jsonl` beside it |
| `wound/wound.wake` | nothing, until a session shows a failure one of 15 sleeping pieces stops (`wound_signs.py`); then that piece wakes in that project alone, and a coin says over the next sessions whether it helps. Comes with `moments.base` |
| `borrow/borrow.tools` | nothing by itself: `ghm borrow JOB INPUT` does a job with one of 52 outside tools that can run on this computer, and the next one when it fails |

Install one: `python loadout/kits/reflex/route/<piece>/install.py <repo>`.

Pieces keep their names (`route.reflex`): a piece is found by name alone, so stacks and presets did not change when it moved here from `kits/find/route/`.
The design notes are the neural lace: `workshop/vaults/wayfinder/neural-lace/`.

## Candidates still elsewhere (judged against the test, not moved)

- `kits/find/route/route.dupspawn`: refuses a Task whose brief was already sent this session. A guard that saves a whole helper run; borderline.

To add a reflex: say what model turn it replaces and how often that turn happens, keep it exact-match,
read-only or undoable (a new job that writes is a chore of `route.hands`, whose desk checks, writes whole and undoes),
give it an escape to the model, and prove it fires with a `--selftest`. A copy-paste brief for building more:
`workshop/research/2026-12-19_zero-token-shortcuts-prompt.md`.

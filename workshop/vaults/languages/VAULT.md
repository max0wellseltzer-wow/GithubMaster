# What this vault is for

Max's saving languages, one page each, word for word as his claude.ai account holds them (copied 2026-11-24).
Made on Max's word that day: "I need all my best token saving /skills to be made into awesome, presets, maps,
and stackables/stacks for githubmaster."

Nobody edits a page here by hand: a new version is copied in whole from the account. Nothing here is read at
session start.

## The map: which language for which job

| Page | Use it when | What it does | Its author's own number (not measured here) |
|---|---|---|---|
| `sutra.md` | Claude writes for Claude: notes, memory, status, context | terse English plus named-concept pointers; never on a problem to reason through | about 38% fewer tokens |
| `sutra-glyph.md` | a long document, table or log must be sent into a chat | sends it as a dense image or chart; never for digit-exact reading | a table read at 8.8 times fewer tokens, 25 of 25 facts; its own description says 2.5 to 55 times |
| `longrun.md` | a session or project runs long, or usage limits are near | what to load, in what form, when to start fresh; `focus.py` builds a small context per question | the answer key was in the built context for 33 of 36 questions at about 1,100 tokens; the whole 88,600-token memory scored 33 of 36 |
| `ops-lean.md` | work spans many sessions | sealed handoffs, a handbrief of at most 600 tokens, small startup, memory patches | startup about 3,500 to about 1,500 tokens |
| `indra.md` | something must be remembered across chats | layered memory: one-line core, live decisions with reasons, details on demand | 3,700 text + 9,200 image tokens answered all 42 questions a 42,700-token log answered |
| `indra-corpus.md` | the material is too big for a context | turns a large corpus into a tested indra memory | none given |
| `braid.md` | a claim must show how it is known | proof-marked lines: did, saw, sign, told, recall | saves nothing; it marks proof |
| `receipt-cage.md` | a report must be checkable | every action logged with a receipt number; a script checks each claim | saves nothing; it catches false claims |

The numbers are each page's own, or ticket 08's of `workshop/vaults/wayfinder/first-whole-preset/` ("Max's saving
languages and methods"). None is a bench row of GithubMaster yet: ticket 13 there lists the strategies to
measure; no arm for these skills or for lean-lang has been run. Where Max's account skills are loaded too (a cloud session), a language is listed twice: once from the repo,
once from the account.

## How a repo gets them

| What | Where | Command |
|---|---|---|
| The stackable | `loadout/kits/skills/skills.lang` | `python loadout/kits/skills/skills.lang/install.py <repo> [--skill <name> ...]` |
| The stack (all eight on top of any stack) | `loadout/stacks/languages.txt` | `python loadout/applyGHM.py <repo> languages` |
| The preset (lean-long plus the four that save) | `loadout/presets/lean-lang.json` | `python loadout/presets/presetGHM.py apply lean-lang <repo>` |

After that a session in the repo uses one by typing its name with a slash, for example `/sutra` or `/longrun`.

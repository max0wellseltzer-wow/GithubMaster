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
| The stackable | `loadout/kits/limit/skills/skills.lang` | `python loadout/kits/limit/skills/skills.lang/install.py <repo> [--skill <name> ...]` |
| The stack (all eight on top of any stack) | `loadout/stacks/languages.txt` | `python loadout/applyGHM.py <repo> languages` |
| The preset (lean-long plus the four that save) | `loadout/presets/use/lean-lang.json` | `python loadout/presets/presetGHM.py apply lean-lang <repo>` |

After that a session in the repo uses one by typing its name with a slash, for example `/sutra` or `/longrun`.

## The rest of the cowork work: where it is kept

The language and token-saving work Max did on claude.ai (BRAID, LEX, OPS, the atlases, the research behind them)
is not copied here. It was fetched whole on 2026-11-24 into the repo `max0wellseltzer-wow/brain`, folder
`brain/library/cowork-2026-11-24/` (655 files; its `README.md` says what each artifact is and the numbers it
states). One row an artifact; the folder is its folder there.

| Artifact (the live one) | Folder in the brain repo's compilation |
|---|---|
| [Atlas of the Unnamed](https://claude.ai/artifact/GWXwNcbRpRhRBkbP8cx3qF) | `atlas-unnamed-1/` |
| [Atlas of the Unnamed II](https://claude.ai/artifact/9xW5wJmhNr1epMVdM3wesW) | `atlas-unnamed-2/` |
| [Atlas of the Unnamed III](https://claude.ai/artifact/UFcfU4iDQStfuUTarM9hRu) | `atlas-unnamed-3/` |
| [Atlas of the Unnamed IV](https://claude.ai/artifact/FajzkMXhQtb9FGxVpimZmC) | `atlas-unnamed-4/` |
| [Atlas of the Unnamed V](https://claude.ai/artifact/ExDsCxCc7G1Yq7DwXpA7Dx) | `atlas-unnamed-5/` |
| [BRAID Playground](https://claude.ai/artifact/KNF8Tj9mjYx7EYZ26a5vB3) | `braid-playground/` |
| [BRAID v1: A Crossbred Language](https://claude.ai/artifact/UvwQJa5b4Sp2BzAD1TJ4DZ) | `braid-v1/` |
| [Contraction Framework: Open Gates Research](https://claude.ai/artifact/6krhUtHB3fHxv4fvsZTkF1) | `contraction-framework/` |
| [How do you know? BRAID one-pager](https://claude.ai/artifact/RMWgSN9wvZgwWtTJw7uKnM) | `braid-one-pager/` |
| [Language and the Brain: 10 Articles, 19 Talks](https://claude.ai/artifact/UAxPeMVSMs1vT2VK39C3T3) | `language-and-the-brain/` |
| [LEX + OPS project archive](https://claude.ai/artifact/M9PEtgaNYHtEE8AJf7oEPw) | `lex-ops-project-archive/` |
| [LEX Forge](https://claude.ai/artifact/PNzReRQhGLKzCT6bQFDnDe) | `lex-forge/` |
| [LEX Pocket](https://claude.ai/artifact/W6pAPrPxBhGseZMXCk1sSk) | `lex-pocket/` |
| [LEX v1: Geometric Lexicon](https://claude.ai/artifact/AmAFHPu1tJ1Y14YEvKq4hq) | `lex-v1/` |
| [LEX Workbench](https://claude.ai/artifact/PTEG8DDKvBdPpWDRuRNV62) | `lex-workbench/` |
| [LEX-C v1: Code Lexicon](https://claude.ai/artifact/LMoTLk5XpLJC8DSf1eCpEc) | `lex-c-v1/` |
| [LEX-H v1: Human-LLM Work Lexicon](https://claude.ai/artifact/UgaDhisS9AEPFu4wFgnkNG) | `lex-h-v1/` |
| [Lexpedition](https://claude.ai/artifact/BweG1Jk3h2vbiwLDD29apB) | `lexpedition/` |
| [Literature Map: Contraction Framework Neighbors](https://claude.ai/artifact/C6aQ5W6xq54UoLb7ntCzon) | `literature-map/` |
| [Mote Playground](https://claude.ai/artifact/Krt5sQkW3UsJ1o4AnjhLs3) | `mote-playground/` |
| [New Meaning Discovery Protocol](https://claude.ai/artifact/Kvz5bBUM6aCASGrKbGJtZ5) | `new-meaning-discovery-protocol/` |
| [OPS Token Cost Simulator](https://claude.ai/artifact/EjTbDgefHPp8McEdnT9gn3) | `ops-token-cost-simulator/` |
| [OPS v1: Token-Lean Operating Terms](https://claude.ai/artifact/QaNmE4gaBxZJjGaALzRdYy) | `ops-v1/` |
| [Skill Atlas](https://claude.ai/artifact/B2C2oE3xDL2Km69ZVL5NsK) | `skill-atlas/` |
| [Three Unparaphrasable Languages](https://claude.ai/artifact/RbYmG76xeyUggwU3WyFb4V) | `three-unparaphrasable-languages/` |
| [Token Saving Research Record](https://claude.ai/artifact/1zD3sz46ASEDQH88zDP9tT) | `token-saving-research-record/` |
| [Usage Atlas](https://claude.ai/artifact/Qp5j3H8uCxCSfAqTUNWWyo) | `usage-atlas/` |
| [What Survives](https://claude.ai/artifact/WU4SaEsAk4sbhF9fRaREHn) | `what-survives/` |
| [Working Method: Long Theory Research with AI](https://claude.ai/artifact/G4B22mAFyCY7FKwRumPJxF) | `working-method/` |

Max's ~2,500 custom skills are in the same repo, `skill-library/`; its `librarian` skill finds one by the task's
words (`python <brain>/skill-library/librarian/find.py <words>`), on the PC and in a cloud session.

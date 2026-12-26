# loadout/kits/guide: plain words for the owner, and scaffolds for the session

Each kit is a folder `<kit>/<kit>.<variant>/` with its code and `install.py`. Install one: `python loadout/kits/guide/<kit>/<kit>.<variant>/install.py <repo>`.

| You want | Kit | When it acts |
|---|---|---|
| how-to answers as exact numbered steps | `guide.steps` | on a how-to prompt |
| those steps as PowerShell lines that check their folder | `guide.pc` | run by hand: `python .claude/hooks/guide_pc.py <folder> <step>...` |
| words from the README's `Word`/`Means` tables explained | `guide.terms` | when a prompt uses one |
| a known route handed over for a known kind of task | `guide.brace` | when a prompt matches `.claude/braces/` |
| the owner taught, one hint at a time | `guide.learn` | `/learn` |
| why a file exists, from git history | `guide.why` | run by hand |
| why some lines exist, from git blame | `guide.whyline` | run by hand |
| a yes given without reading kept harmless | `guide.yes` | on a bare yes, a plan or a question |
| Haiku helping by itself: where you left off, the piece for a trouble, a correction kept as a rule, fresh eyes on a stuck command, asks a reply left out | `chorus.five` | at start, on a prompt, when a command fails again, at stop; small calls in the background; `ghm haiku try`, `ghm haiku off` |
| a big ask split into 3-7 blocks, one clean burst each | `flow.split` | on a prompt of 150+ words or a 3+ item list of 40+ words, or one that starts `flow:` |
| a proven workflow offered when the words fit it | `flow.works` | on a prompt, or `works: <words>` |
| guards on duty for one step of a flow, gone when it ends | `flow.guards` | while a run stands on a step with `guards:` |
| other pieces' hooks tuned: when, how much, how hard | `flow.mod` | through each hook it wraps |
| Max's rigor protocols as output styles, required lines checked at Stop | `protocol.style` | on every long reply; `--protocol crucible` (default), `fire` or `keystone` |
| measured lines at every session start | `start.layers` | `atlas`, `ledger`, `proof`; `recap` and `finish` only by `--with` |

The flow protocol starts at `flow/flow.split/flow_split.py`'s docstring. All groups: `../README.md`.

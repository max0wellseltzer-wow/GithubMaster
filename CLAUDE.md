# GithubMaster: start here (short on purpose)

What: pieces (guards, checks, tools) that set up a workspace for Claude sessions, plus a bench that proves they stack.
Big repo (~13k files). Do NOT read it whole. Find, then open.

## Map (top level)
| Folder | Holds |
|---|---|
| `loadout/` | the pieces, by kind: guards, checks, kits, stacks, presets, starts, skills, plugins. Each kind has a README. |
| `workshop/` | serves GithubMaster itself: `bench/` proofs, `build/` make new pieces, `maps/` indexes, `vaults/` notes, `research/`, `lab/` |
| `apps/` | desktop, phone UI, VS Code, plugins |
| `install/` | one-line installers |
| `cloud-environment/` | versioned copies of cloud settings |
| `config/` | Max's lists. Sessions cannot edit `checks.txt`, `twins-allowed.txt` |
| `shared/` | `skill-maestro` (one shared skill) |
| `.claude/` | this repo's own hooks, agents, settings |
| `graphify-out/` | generated code graph. Do not edit. |
| `CONSTITUTION.md` | 18 rules the repo holds true |
| `CONTRACT.md` | the outside of the box: every `ghm` command, what goes in, what comes out |

## Rules
- USING GHM (not changing it)? Read `CONTRACT.md` only (`ghm contract` prints it from any folder), then run `ghm`. Do not open `loadout/` or `workshop/` to use it.
- NEVER search or read `workshop/archived/` (7.8k old files). `.ignore` hides it; open only if Max asks.
- Read order: this file, then `README.md` (front page only), then the README of the folder you work in.
- Deeper topics (doctor, clinic, proof, walls, sessions): `workshop/maps/DEEPER.md`. Every piece list: `workshop/maps/PIECES.md` (generated, not committed: `python -B workshop/bench/benchGHM.py --map` writes it).
- Testing or measuring anything? Read `workshop/bench/PROOF.md` first: what is already proven, what it found, what is open.
- Need a tool? Update the one we have (DEEPER.md "Tools we have"); never remake it (Max, 2026-12-13). New piece: `workshop/build/README.md`. New record: its home in `workshop/maps/HOMES.txt`.
- Before finishing: `python -B workshop/bench/verifyGHM.py` must print `VERIFY OK` (gate, checkup, surface; ~1.5 min).
- Changed what `ghm` prints on purpose? `python -B workshop/bench/surfaceGHM.py update <case>`, and fix `CONTRACT.md`.

## Deck: every session works through it (Max, 2026-12-07)
Start: `deck brief`. Look in one call: `deck x find WORDS`, `deck x outline FILE`, `deck x show FILE NAME` (before grep/ls/cat).
Memory: `deck recall WORDS` before asking Max; `deck note KEY TEXT` for facts later sessions need.
Progress: `deck log TEXT`. Before your last reply: `deck handoff "Done: ... Left: ... Watch: ..."`.
No `deck` command? `python -m deck` from a deck checkout (C:\deck, or ../deck). Neither there: skip this block, do not install.

## Skill library (Max, 2026-12-08)
"skill library" or "/skill library" means `skill-library/` in the brain repo (max0wellseltzer-wow/brain): 4,736 skills, none installed.
Find one: `python3 <brain>/skill-library/librarian/find.py WORDS` (`--name NAME` for an exact name), then read and follow the SKILL.md path it prints. Never read the folder whole.
`<brain>`: cloud `/home/user/brain` (not there: attach the brain repo); PC `C:\brain` (found there 2026-12-08).

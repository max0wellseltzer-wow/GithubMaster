# GithubMaster: start here

Pieces (guards, checks, tools) that set up a workspace for Claude sessions, and a bench that proves they stack.
Big repo: find, then open; never read it whole. Never open `workshop/archived/` unless Max asks.

## USING GHM (not changing it)
Read `CONTRACT.md` only (`ghm contract` prints it anywhere), then run `ghm`. Do not open `loadout/` or `workshop/`.

## Changing GHM
| Folder | Holds |
|---|---|
| `loadout/` | the pieces, by kind (guards, checks, kits, stacks, presets, starts, skills, plugins); each kind has a README |
| `workshop/` | GHM's own tooling: `bench/` proofs, `build/` new pieces, `maps/` indexes, `vaults/` notes, `research/`, `lab/` |
| `apps/` | desktop, phone, VS Code, plugins |
| `install/` | one-line installers |
| `cloud-environment/` | versioned cloud settings |
| `config/` | Max's lists; sessions cannot edit `checks.txt`, `twins-allowed.txt` |
| `memory/`, `handoffs/` | notes sessions leave for later sessions |
| `.claude/` | this repo's hooks, agents, settings |
| `graphify-out/` | generated code graph; do not edit |
| `CONSTITUTION.md` | the rules the repo holds true |

- Then `README.md` (front page only) and the README of the folder you work in.
- Making a tool, testing, or a new kind of record: `workshop/maps/DEEPER.md` first. Every piece: `workshop/maps/PIECES.md`.
- Before a commit: `python -B workshop/bench/benchGHM.py --selftests --changed` (about 20 s, on the gate's hostile machine) runs only the selftests your change reaches; the gate's full pass takes 20+ minutes.
- Done when `python -B workshop/bench/verifyGHM.py` prints `VERIFY OK`.

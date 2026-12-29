# GithubMaster Pocket

Slim copy of GithubMaster. Keeps what a session needs to MAKE and APPLY workflows, presets, stacks and pieces.
Dropped: bench, checkup, this repo's own commit gate, lab, vaults, research, apps, skill eval folders. (The `gate` and old-preset folders under `loadout/` are still pieces/presets you can apply.)
Full version (with bench, checkup, apps, history): `max0wellseltzer-wow/GithubMaster`.

## Use (run from a clone of this repo)
| You want | Run |
|---|---|
| list stacks | `python -B loadout/applyGHM.py` |
| see what a stack installs | `python -B loadout/applyGHM.py <folder> <stack> --plan` |
| install a stack on a folder | `python -B loadout/applyGHM.py <folder> <stack>` |
| what can be made | `python -B workshop/build/makeGHM.py` |
| checklist to make X | `python -B workshop/build/makeGHM.py steps <piece\|stack\|preset\|workflow>` |
| one piece's own test | `python -B <piece folder>/install.py --selftest` (a few pieces take `<repo>` or need another piece first; then it says so) |

Stacks to start with: `lean`, `guarded`, `full`, `max`. Files: `loadout/stacks/*.txt`.

## Make something (3 recipes; run from this repo's root)
**A stack** (a named list of pieces)
1. `python -B workshop/build/makeGHM.py stack mystack "pick it when ..."` makes `loadout/stacks/<name>.txt` (here mystack.txt).
2. Open that file. One piece per line (names: `python -B loadout/applyGHM.py`). Keep the `#` lines.
3. `python -B loadout/applyGHM.py <tmp folder> mystack --plan` lists what it would install.

**A preset** (pieces + limits + steps, one json)
1. `python -B workshop/build/makeGHM.py preset mypreset "for ..."` makes a draft under `loadout/presets/experiments/`.
2. Open the json. Replace every TODO (`workflow`, `leaves_out`, `pieces`, `env`).
3. `python -B workshop/build/makeGHM.py check-preset mypreset` must report no fix left.

**A workflow** (idea to applyable)
1. `python -B workshop/build/makeGHM.py map myflow "<the preset it ends at>"` makes a map under `workshop/vaults/`.
2. `python -B workshop/build/makeGHM.py steps workflow` is the 9-step checklist. Missing parts: `makeGHM.py piece ...`; group them with a stack or preset above.
3. A multi-agent Workflow script instead: `python -B workshop/build/makeGHM.py flow <name> "<what it does>"`.

## Map
| Folder | Holds |
|---|---|
| `loadout/` | pieces by kind: `kits/` `guards/` `checks/` `skills/` `plugins/` `presets/` `stacks/` `starts/`. Each has a README. Root `*GHM.py` = tools |
| `workshop/build/` | the maker: `makeGHM.py`, `templates/`, `recipes/`, workflow scripts |
| `shared/` | `skill-maestro` |

## Known leftovers (harmless)
- `workshop/maps/PIECES.md` is copied from the full repo; it still lists some skills removed here (the ones that ran the bench).
- Steps in `makeGHM.py steps` that name the bench say "skip": there is no bench here.
- `ghm serve` (dashboard) has no UI here: `apps/` is not copied. No `pyproject.toml`/`install/`: run tools with `python -B loadout/...` from a clone.
- Applying a stack writes `config/` and `.claude/` into the TARGET folder; this repo has neither.

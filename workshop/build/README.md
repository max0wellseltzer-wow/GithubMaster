# Build: make new pieces, stacks, presets, maps and whole workflows

Everything for building something NEW for GithubMaster, in one place: the tool that makes the files, the
templates it fills, and the recipes (the ways of working past sessions used to build GithubMaster itself).
Nothing here is read at session start and nothing is wired to a hook. You come here when you go looking.

Every command is run from the GithubMaster folder.

## Start here

| You want to make | Run | Then |
|---|---|---|
| see everything this can make | `python -B workshop/build/makeGHM.py` | |
| a whole new workflow, idea to preset | `python -B workshop/build/makeGHM.py steps workflow` | follow its 9 steps |
| a piece (a guard, check or kit) | `python -B workshop/build/makeGHM.py piece kits/<group>/<thing>/<thing>.<variant> "<what it does>"` | the steps it prints |
| a stack (a list of pieces anyone can add to) | `python -B workshop/build/makeGHM.py stack <name> "<pick it when>"` | the steps it prints |
| a preset (a whole fixed way of working) | `python -B workshop/build/makeGHM.py preset <name> "<for>" [--from <preset>]` | the steps it prints |
| a map (big work as tickets across sessions) | `python -B workshop/build/makeGHM.py map <slug> "<where it ends>"` | the steps it prints |
| a ticket on a map | `python -B workshop/build/makeGHM.py ticket <map> <slug> "<question>" --type <type>` | |
| a brief for another session | `python -B workshop/build/makeGHM.py ticket <map> <slug> "<assignment>" --type brief` | `recipes/brief-another-session.md` |
| to know what to work on next in a map | `python -B workshop/build/makeGHM.py frontier <map>` | |
| to close a ticket | `python -B workshop/build/makeGHM.py close <map> <NN> "<decision>"` | |
| to check a preset before benching it | `python -B workshop/build/makeGHM.py check-preset <preset>` | |
| to move a preset to `use/` | `python -B workshop/build/makeGHM.py steps promote` | |

makeGHM never overwrites a file and refuses a name that is taken. A new piece is made so that it FAILS its own
selftest until every TODO is filled, so the commit gate stops a half-made piece.

## Words (the short version; the full one is README.md, "Words")

| Word | Means | Lives in |
|---|---|---|
| piece (stackable) | one thing added to a workspace: a guard, a check or a tool; anything a stack can name | `loadout/<kind>/.../<thing>.<variant>/install.py` |
| stack | a list of pieces; you may add more on top | `loadout/stacks/<name>.txt` |
| preset | a whole way of working: pieces + limits + steps, measured together; nothing added on top that changes what it fixes | `loadout/presets/use/` (proven) or `experiments/<family>/` (not yet) |
| map | a big question cut into tickets, worked across sessions | `workshop/vaults/wayfinder/<slug>/` |
| bench | the proof: pairs, stacks, and arms measured against bare | `workshop/bench/` |

## Folders here

| Folder / file | Holds |
|---|---|
| `makeGHM.py` | the maker: `piece`, `stack`, `preset`, `map`, `ticket`, `frontier`, `close`, `check-preset`, `steps` |
| `templates/` | what makeGHM fills in (its README lists each) |
| `recipes/` | 12 ways of working, one page each: when, why, steps, a real example (its README is the index) |

## Rules that refuse you if you forget them

- Nothing twice. Search first (`recipes/find-before-build.md`); the dupes guard and the gate refuse copies.
- `config/` is Max's. A session never edits it. A check line is added only by an installer.
- A new kit group or family is Max's decision (eight families are pre-agreed: index, recall, route, budget, lab,
  ledger, sleep, lift). makeGHM refuses a new family unless `--new-family` is given, after his yes.
- Generated pages are never edited by hand: `workshop/maps/PIECES.md`, `workshop/bench/STACKS.md`,
  `usage.txt`, `changes.txt`, `exams.txt`.
- A preset moves to `use/` only with a bench row that shows it pays; then a row in README.md's preset table.
- Hooks are standard-library Python. A program a piece needs is not shipped; it gets a row in `loadout/README.md`.
- Max's rulings on how to work: `loadout/practices/README.md`. Quote them; never reword them.
- Edits go in a worktree, not the main folder (the guard says how when it refuses).

## Check this folder

    python -B workshop/build/makeGHM.py --selftest

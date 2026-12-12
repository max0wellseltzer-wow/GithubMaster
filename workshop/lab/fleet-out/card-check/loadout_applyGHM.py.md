# Card check: `loadout/applyGHM.py`

**No card for this file turned up.** I had no search tool, so I couldn't grep the `.md` and `.json` files. I could only open paths I guessed. Two README lines describe the file, and I compared those with the code instead.

## Where I looked

- **Guessed card or index files that don't exist:** `workshop/maps/CARDS.md`, `workshop/maps/FILES.md`, `workshop/maps/INDEX.md`, `workshop/maps/cards.json`, `CARDS.md`, `loadout/CARDS.md`, `.fractal/index.json`, `.claude/cards.json`, `CLAUDE.md`.
- **The repo's card system isn't in `.md` or `.json` files.** The "fractal cards" are rebuilt from the graph into `graphify-out/fractal-cards.db`, which is never committed (`loadout/kits/find/fractal/fractal.base/install.py:8-9`). A search limited to `.md` and `.json` would not find them.
- **The closest index entry** is the GHM tool table in `README.md:99`: `` `loadout/applyGHM.py` | the way in: run alone it is the guide. Installs a stack in a workspace, or brings one up to date ``.
- **A second one-line entry** is `README.md:132`: `` `applyGHM.py <repo> <stack>` installs one and records it in the workspace ``.
- **NOT CHECKED:** any other `.md` or `.json` file that names `applyGHM.py`, such as `workshop/maps/PIECES.md`, the `mirrorGHM.py catalog` output, or the vault notes.

## The `README.md:99` entry against the code

| Claim | Verdict | Evidence |
|---|---|---|
| "run alone it is the guide" | Correct | `loadout/applyGHM.py:250-253`: with no repo and no `--owner`, it prints `guide()` |
| "Installs a stack in a workspace" | Correct | `loadout/applyGHM.py:288-293`: runs each piece's `install.py` in order, then records it |
| "or brings one up to date" | Correct | `loadout/applyGHM.py:260`: with no stack named, it uses the stacks recorded in `config/stack.txt` (`RECORD`, `:60`) |
| (missing) `--plan` installs nothing | Missing | `loadout/applyGHM.py:243`, `:282-284` |
| (missing) `--with` / `--without`, saved in `config/stack.txt` | Missing | `loadout/applyGHM.py:241-242`, `:256-259`, `:157-168` |
| (missing) `--owner` sets the owner's name for this PC | Missing | `loadout/applyGHM.py:245`, `:247-249` |
| (missing) `--install-tools`, and the readyGHM banner and SessionStart hook | Missing | `loadout/applyGHM.py:244`, `:276-281`, `:285` |
| (missing) asks which stack at a terminal, and refuses when nobody can answer | Missing | `loadout/applyGHM.py:217-233`, `:261-270` |
| (missing) `--selftest` | Missing | `loadout/applyGHM.py:299-365`, `:370`. The module docstring (`:1-38`) doesn't mention it either |

**Nothing in that entry is wrong or stale.** Its only problem is that it leaves things out. It also lists no symbols, so as a "purpose and symbols" card it is incomplete.

`README.md:132` is correct: the stack is recorded by `remember(...)` at `loadout/applyGHM.py:293`.

## Other README lines about the file

- **`README.md:199-203` and `:211-216` (usage):** these match the module docstring (`loadout/applyGHM.py:3-8`, `:16-22`) and the argparse setup (`:238-245`).
  - `README.md:201` says the tool "prints the same plan, then installs it". That holds unless the plan was already shown during the terminal questions (`shown`, `loadout/applyGHM.py:270-273`).
  - `README.md:203` shows `<repo> <stack> --install-tools`. The docstring makes the stack optional: `<repo> [<stack>]` (`loadout/applyGHM.py:7`). This is a small difference, and neither form is wrong.
- **NOT CHECKED:**
  - That a workspace really takes the owner's name on the next apply (`README.md:219-220`). That logic is in `settings_merge`, which I didn't read.
  - "A hook is replaced where it stands, never doubled (`settings_merge.merge`)" (`README.md:223`).

## Proposed card

> **loadout/applyGHM.py**: Applies a stack (`loadout/stacks/<name>.txt`, a list of pieces) to a workspace. It prints a plan, runs each piece's `install.py` in order, and records the stacks plus any `--with`/`--without` choices in the workspace's `config/stack.txt`. Run with only a folder, it updates the workspace using what it recorded. Run with nothing, it prints the guide. At a terminal it asks which stack to use; with nobody there to answer, it refuses. Flags: `--plan`, `--with`, `--without`, `--install-tools` (through readyGHM), `--owner`, `--selftest`. Symbols: `stacks_here`, `how_many`, `read_stack`, `meant_for`, `says`, `needed`, `installable`, `where`, `piece_named`, `chosen`, `remember`, `lineup`, `plan`, `guide`, `choose`, `main`, `selftest`. Constants: `G`, `STACKS`, `RECORD`, `ME`, `NOTED`, `NOTE`, `MAP`.

Every part of this card can be traced in the file: the symbols at `loadout/applyGHM.py:54-64` and `:67-299`, and the flags at `:238-245` and `:370`.

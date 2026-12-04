# Four structures, drafted 2026-12-04 from a read of the repo

PROPOSAL. Max said "draft and then build literally all of that" (2026-12-04), so each is built beside this page.
Each fills a gap the repo itself names. None is wired into a stack, a preset or `config/checks.txt` (only Max edits that).
Each prints, never acts: what cannot be taken back is asked first (article 12).

| # | Gap it fills (where the repo says so) | Structure | Reads |
|---|---|---|---|
| 1 | CONSTITUTION art. 11: "a piece whose measured rent is a cost is not yet taken out by anything" | `workshop/bench/retireGHM.py` | `benchGHM.rent()`, the presets and stacks |
| 2 | art. 8: "a verdict printed in a research page does not yet say which pieces_sha it was about" | `workshop/bench/stampGHM.py` | `benchGHM.pieces_sha()`, `workshop/research/*` |
| 3 | art. 16: "nothing yet checks that a correction Max gave reached the piece it corrects" | `loadout/practices/holders.txt` + `workshop/bench/heardGHM.py` | `practices/README.md`, the holder files |
| 4 | guards run only inside Claude Code; a person, a script or another AI tool gets none of them | `loadout/guards/mainpush/mainpush.githook/`, `loadout/guards/secrets/secrets.githook/` | the guards' own `target()` and `kind()` |

## 1. retireGHM: what costs, and the line that takes it out

Reads the bench's own verdicts (`rent()` says COSTS only when dealing the runs out again would give that gap at most
ODDS_ONE of the time). Does not measure anything itself, so it cannot disagree with the bench (article 10).
For each COSTS piece row it prints: the evidence row (runs, what it costs, right with/without), every preset and
stack that names the piece, and two lines Max may run: the preset edit and the workspace `--without`.
Coverage is always printed (rows read, piece rows, whole-preset rows left out). Whole-preset rows are not pieces:
they are listed apart. A `too few runs` or `no receipt yet` row is never a retirement.
Never edits a preset or stack. Never runs a command. Undo: nothing to undo.

## 2. stampGHM: which version of the pieces a verdict is about

A research page that prints a verdict carries one line, `pieces_sha: <preset> <12 hex>`. `stampGHM.py`:
`stamp <preset>` prints the line to paste; `check` reads every page, compares each stamp with the preset's current
hash and says CURRENT or STALE (the pieces changed since); `check` also lists pages with a verdict table and no stamp.
Unstamped is a count, not a failure: adding a failure for pages written before this would be fixing the number, not
the thing (anti-Goodhart). Never edits a page.

## 3. heardGHM: did Max's correction reach a holder

`practices/README.md` holds Max's words and must not be reworded. A sidecar, `practices/holders.txt`, says for each
row (by date and About) what holds it: a file and a name, or `none`: words only. `heardGHM.py` checks every row has a
line, every named holder is still there and defines its name (reusing checkupGHM's `defines`), and reports rows held
by `none`. The holders are a session's reading, marked UNREAD BY MAX like the dagger rows, until Max says otherwise.

## 4. githook variants: the guards outside Claude Code

The mainpush and secrets guards decide with two small functions (`target`, `kind`). A git hook can ask the same
functions. Built as variants of the two existing guard families (a new family is Max's decision, makeGHM refused it):
`guards/mainpush/mainpush.githook` (`pre-push`: reads the exact remote ref git supplies, refuses main or master) and
`guards/secrets/secrets.githook` (`pre-commit`: staged added lines only; names file and kind, never the secret).
`settings_merge.git_hook` writes the hook into `.git/hooks/` only where none exists and never into a folder in the work
tree (`core.hooksPath=.githooks`): there it says so and leaves it. Nothing is copied but the guard files into `.git/`.
`--no-verify` still skips them, as it skips any git hook; the pieces say so. The size cap of bigwrite is left out on
purpose: a staged binary is normal; the cap is for a model's write. The already existing `ghm-guard` plugin covers
Claude Code users and is not repeated.

## Order of work and the check on each

1, 2, 3, 4, each with a `--selftest` that fails on a planted fault, each registered where nextGHM is (README row,
`benchGHM --selftests` or the kind's own glob), then `workshop/bench/checkupGHM.py` and the repo's gate run once.

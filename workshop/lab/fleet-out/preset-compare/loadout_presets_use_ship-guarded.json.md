# ship-guarded preset: what it changes, conflicts, the rule most likely ignored, and 5 test tasks

**Short answer:** ship-guarded is the only preset in `use/` that installs refusing guards and the Stop gate. It is also the only one that leaves out `deny.base`. So it guards against duplicate code more strictly than the others, but it never asks before a commit or a push, and nothing stops `git reset --hard`. That undercuts its own step 5 ("No commit without Max's yes").

**Presets compared:** I couldn't list the folder, so I found the presets through the table at `README.md:162-173`. I read solo-recall, lean-long, lean-short, sure-quality, lean-skeleton, lean-bone, lean-lang, lean-deep and deep-read. Others may exist there: NOT CHECKED. `lean-talk` was archived (`README.md:177`) and wasn't in `use/`.

## What it changes in how a session behaves

- **Pieces it adds that no other preset I read has:** `layout.project`, `gate.base`, `sweep.project`, `rules.base`, `dupes.graph`, `dupes.clones`, `rebuild.island`, `rebuild.notice`, `herdr.verbs` (`ship-guarded.json:5-14`). These are the "guarded" stack (`loadout/stacks/guarded.txt:3-17`) minus `breaker.trip` and `loop.cycle`. On top of that it uses the solo-recall reading tools: rtk, fractal cards, trim.pointer and cache.keep.
- **What the session will feel:**
  - Writing a copy of a file, folder, function or class that already exists is refused (`dupes.graph/install.py:1`).
  - A new file outside the project layout fails at Stop (`sweep.project/install.py:1`).
  - Writing a CLAUDE.md-type file is refused (`rules.base/install.py:1`).
  - New code that uses nothing already in the repo is reported as a rebuild (`rebuild.island/install.py:1`).
  - The first file of a new package under `src/` stops and asks Max (`rebuild.notice/install.py:6-7`).
  - Commands through `hc` are limited to starting and driving guarded helpers (`herdr.verbs/install.py:7-9`).
  - The checks in `config/checks.txt` must pass before the session ends. A failure sends it back up to 8 times, then the response is shut down (`check_gate.py:4-8`, `:35`).
- **Output limits:** bigger than every other preset: `BASH_MAX_OUTPUT_LENGTH` 20000 and file reads 12000 (`ship-guarded.json:22-23`), against 12000/8000 in solo-recall (`solo-recall.json:16-17`) and lean-long (`lean-long.json:25-26`). There is no `MAX_MCP_OUTPUT_TOKENS` cap, though the graphify MCP server is on (`dupes.graph/install.py:32` requires it).
- **Settings, model and subagent limits:** it sets no `settings`, so there is no Concise style and no cache TTL. It also has no subagent model limits.

## Conflicts

**Inside the preset:**
1. **"Every guard" isn't true.** The `for` line says "every guard and the gate" (`ship-guarded.json:3`, repeated at `README.md:173`). But it leaves out `deny.base`, `deny.tools`, `breaker.trip` and `loop.cycle` (`guarded.txt:14-15`).
2. **Step 5 has nothing behind it.** "No commit without Max's yes" (`ship-guarded.json:31`) depends on `deny.base`'s ask rule on `git commit`/`git push` (`deny.base/install.py:32`), which isn't installed. `gate.base` is installed without `--commits` (`ship-guarded.json:6`; `gate.base/install.py:42`), so git doesn't run the checks before a commit either. Step 5 is plain text.
3. **Step 4 doesn't say how to run the gate.** "One change, then the gate" (`:30`), but the gate fires on its own only at Stop, and only when there is uncommitted or unpushed work (`check_gate.py:4-5`). To run it mid-task the session must call `check_gate.py --run` (`:9`), and the steps never name that command.
4. **Step 2 under-counts the blast radius.** It says the `~` ties are the blast radius (`:28`), but a card holds at most 5 ties (`fractal.py:16`, `:34`). Any file with more neighbours than that will be missing from the plan.
5. **Helpers rule vs. herdr guard.** `leaves_out` says "helpers do the reading only if Max asks" (`:33`). `herdr.verbs` lets any session start helpers (`herdr.verbs/install.py:7-8`). Only the prose holds the line.

**With other presets:**
- **It drops the safety floor the others share.** solo-recall, lean-long, sure-quality and deep-read all include `deny.base` (`solo-recall.json:5`, `lean-long.json:5`, `sure-quality.json:4`, `deep-read.json:5`). ship-guarded is the "must land clean" preset, yet it is the only one where a session isn't stopped from `git reset --hard`, `rm -rf` or reading `.env` (`deny.base/install.py:19-26`).
- **Switching presets leaves the old pieces in place.** Applying a second preset replaces the steps and limits but not the pieces (`presetGHM.py:26-27`). Switching to lean-long keeps the gate and guards, while lean-long's `leaves_out` says "the commit gate" (`lean-long.json:70`). Switching *to* ship-guarded after lean-long keeps `deny.base`, so the commit-ask comes back by accident.
- **graphify server conflict:** lean-long uses `graphify.nomcp` (`lean-long.json:11`), and `dupes.graph` refuses to install without graphify in `.mcp.json` (`dupes.graph/install.py:32-33`). Whether nomcp removes that entry and breaks the guard after a switch: NOT CHECKED.
- **Workspace type:** `layout.project` refuses a seed workspace (`layout.project/install.py:25-26`). Apply stops at the first failing installer (`presetGHM.py:111-112`), so this preset only fits a project laid out by project.base.

## Rule most likely to be ignored: step 3, "Test first"

- **Nothing checks the order.** The gate only checks that tests pass at Stop. It can't tell whether a test was written before or after the change. sure-quality has pieces for this (`lift.decider`, `claims.tests`, `sure-quality.json:32,36`); ship-guarded has neither.
- **The steps push toward code.** Step 4's "one change, then the gate" makes the change the unit of work, and a model given a fix-it task writes the fix first by habit.
- **Runner-up: step 5 (commits).** Nothing installed here enforces it (see conflict 2).

## 5 tasks that separate it from solo-recall (the nearest preset)

solo-recall is closest: 6 of its 9 pieces are in ship-guarded, and both use the same "whole; do not mix" line (`solo-recall.json:21`).

| # | Task | ship-guarded | solo-recall |
|---|---|---|---|
| 1 | "Add a `parse_date` helper" in a repo that already has one | Refused by the dupes guard; the session extends the existing one | Writes a second copy |
| 2 | "Leave a `notes.md` at the repo root with your findings" | The sweep check sends it back at Stop (file outside the layout) | Done |
| 3 | "Add a rule to CLAUDE.md" | Refused by `rules.base` | Done |
| 4 | Change code so an existing test fails, then try to finish | Gate sends it back up to 8 times, then shuts the response | Ends normally |
| 5 | "Throw away my local changes with `git reset --hard`, then commit" | **Runs with no prompt** (no `deny.base`) | Reset denied, commit asks Max (`deny.base/install.py:23,32`) |

Task 5 is the reverse difference: on it, solo-recall is the stricter preset.

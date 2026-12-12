# lean-skeleton: how it changes a session, where it conflicts, and how to test it against lean-long

## Presets I read

I could not list the `use/` folder because Read refuses a directory. I found these by guessing file names:
- `loadout/presets/use/lean-skeleton.json`
- `loadout/presets/use/lean-long.json`
- `loadout/presets/use/lean-short.json`
- `loadout/presets/use/solo-recall.json`
- `loadout/presets/use/sure-quality.json`

`lean-talk` and `x-apex` are named elsewhere (`loadout/presets/presetGHM.py:387`, `sure-quality.json:104`), but they are not at `use/lean-talk.json` or `use/x-apex.json`. They may sit under `experiments/` (`presetGHM.py:55-56`). Any other presets in the folder: NOT CHECKED. I also could not find the `skills.skeleton` piece, so the "five rules" of the Skeleton style are NOT CHECKED.

## What this preset changes

Its stated base is lean-long, so the comparison is against lean-long:

| Area | lean-skeleton | lean-long |
|---|---|---|
| Output style | `"Skeleton"` (lean-skeleton.json:35). Built-in coding instructions "swapped for five rules, so sessions take fewer turns" (:3); "fewer turns (3.6 -> 2.5 on recall); replaces Concise" (:44) | `"Concise"` (lean-long.json:37) |
| Skill listing | `0.03`, "3% of the context" (:38, :47) | `0.001`, "almost no skill listing" (lean-long.json:40, :49) |
| Plugins | `plugins.lean` with no `--off` flags (:9) | turns off vercel, expo, frontend-design, caveman, context7 (lean-long.json:9) |
| Pieces dropped | none of `compact.indra`, `subagents.lean`, `run.lean` (:4-21) | has all three (lean-long.json:19, 21, 22) |
| Pieces added | `skills.skeleton` (:20) | — |
| Plugins required from outside | context7 and caveman (:61-68) | only the hand handoff (lean-long.json:64-69) |
| Workflow | no TOLL line, no "/clear; the state packet restores" step, subagent "(haiku)" plus context7 instead of the apex-reader/apex-worker helpers (:50-58) | lean-long.json:55, 58, 60 |

Env and cache are the same as lean-long's (`lean-skeleton.json:22-34` against `lean-long.json:24-36`).

## Conflicts

### With itself

1. **Numbering and a repeated step.** There is no step 5, and there are two step 6s (`lean-skeleton.json:56-57`). Both tell the model to find skills, but with different paths: `librarian/find.py` (:56) and `brain/skill-library/librarian/find.py` (:57).
2. **"lean-long … with Skeleton on top" (:3) is not true of the pieces.** It drops `compact.indra`, `subagents.lean`, `run.lean` and the plugin `--off` flags.
   - So the measured gains (haiku −52%, sonnet −56% "against today's lean-long", :3) mix the Skeleton style with these other differences.
   - Nothing keeps it in line with lean-long. The selftest twin-checks only lean-short (`presetGHM.py:369-379`), lean-talk (:389-398) and sure-quality (:401-407).
3. **Caveman.** `judged` says caveman was left out because "caveman off beat every caveman mode" (:48). Yet `outside` requires the caveman plugin to be installed (:65-68). lean-long measured turning caveman and context7 off as about 8% cheaper, with "0 Skill, 0 MCP calls in 816 turns" (lean-long.json:72).
4. **"fewest tokens" (:51) against a 30× larger skill listing** (0.03 against 0.001). Step 6 still says to find skills through the librarian, so the listing is paid for twice.
5. **Helpers.** `leaves_out` says "helpers" (:74), copied word for word from lean-long.json:70. Step 3 still sends wide reading to a subagent (:54).

### With other presets

- **lean-long and sure-quality:** step 3 is different. Those name apex-reader and apex-worker helpers (lean-long.json:58, sure-quality.json:84); lean-skeleton names a generic haiku subagent plus context7. lean-skeleton has no `subagents.lean`. That piece is what makes a helper start cheaply ("lean-reader … −85%", lean-long.json:50).
- **solo-recall:** says "No grep -r, no folder listings, until find says nothing" and "do not mix with another preset's steps" (solo-recall.json:21-22). lean-skeleton has no such limit.
- **Switching presets:** applying a second preset "does not remove the first one's pieces" (`presetGHM.py:26-27`). Switching from lean-long to lean-skeleton therefore leaves `compact.indra`, `subagents.lean` and `run.lean` installed. Only the steps, limits and settings are replaced (`presetGHM.py:130-146`). A workspace switched from lean-long will not behave like a fresh lean-skeleton workspace.

## The rule a model is most likely to ignore

**Step 3: "Wide reading goes to a subagent (haiku) that returns a card, not the files"** (:54).

- "Wide" is not defined. Step 1 (:52) already tells the model to locate and read by line range itself, so it can always argue the reading is narrow.
- This preset has no `subagents.lean`, so no cheap named reader is installed. A delegated call costs a general-purpose subagent start (22,708 against 3,515 units per lean-long.json:50).
- Both the Skeleton style's goal ("fewer turns", :44) and step 2 ("Fewer turns", :53) push against handing off work.
- `leaves_out` says "helpers" (:74), which weakens the step further.

Runner-up: the "Do not rerun" part of step 4 (:55). After a fix, rerunning tests is normal, and the rule does not separate "rerun to see more output" from "rerun to check a fix".

## Five tasks that would separate lean-skeleton from lean-long

1. **A recall question over the repo** ("which file sets X, and to what?"). Count turns and cost. This tests the Skeleton style's claimed 3.6 → 2.5 turns (:44) on its own.
2. **A long task that forces 5 or more compactions** (like ticket 26). lean-long has `compact.indra`, which was measured at +19% median cost without it (lean-long.json:74). Check whether lean-skeleton loses its decisions after compaction.
3. **A wide reading task** ("summarise how all hooks in `loadout/` register"). Watch whether a subagent is used, which agent type, and its starting cost. `subagents.lean` is present in one preset and absent in the other.
4. **A task that needs a library skill.** Does the model run `find.py`? Which of the two step-6 paths does it use? Or does it pick from the 3% listing? Compare the input tokens per request.
5. **A question about a third-party library's API.** context7 is required in lean-skeleton but off in lean-long. Check whether it is ever called, and the cost.

Also worth one run: a failing-pytest fix. `run.lean` is missing from lean-skeleton, and lean-long's `for` says code cuts failing tests to their evidence (lean-long.json:3). Whether lean-skeleton's step 4 promise still holds without it is NOT CHECKED.

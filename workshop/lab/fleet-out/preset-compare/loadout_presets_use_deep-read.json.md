# deep-read: what it changes, where it conflicts, and how to test it

I read every preset that the README places in `use/` (README.md:162-173), plus `sure-quality`. I could not list the folder, so it may hold presets I did not read. I found no `x-apex.json` or `lean-talk.json` there; README.md:177 says lean-talk was archived.

## What deep-read changes in a session

**What it is for.** It answers a question about a large set of notes without editing them. The approach is to scan the top-level cards first, then send helpers deeper (`loadout/presets/use/deep-read.json:3`).

**Output limits are lower than in any other preset.**
- File reads and MCP output are capped at 6000 tokens; shell output at 8000 (`deep-read.json:17-19`).
- lean-long, solo-recall and the others use 8000 and 12000 (`lean-long.json:25-27`, `solo-recall.json:16-18`).

**Subagents must use haiku.** It sets `CLAUDE_CODE_SUBAGENT_MODEL=haiku` and `..._FORCE=1` (`deep-read.json:20-21`). Its `leaves_out` says "whatever its own file says" (`:31`). Whether Claude Code reads `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` at all is NOT CHECKED.

**The steps follow a fixed order: scan, send helpers, fold, then read yourself only where needed.**
- Open the root card and its children, and write yes/no/maybe for each (`:25`).
- Send one helper for each yes or maybe, using `fractal_helper.py brief`, then `hc wait`, then `fold` (`:26`).
- `brief` writes a task file and prints a line that starts a `claude --model haiku` helper, through `hc` or through `claude -p` (`loadout/kits/find/fractal/fractal.herdr/fractal_helper.py:46-52`).
- `fold` gives the lead only the helper's RESULT/FILES/OPEN lines, about 300 tokens per helper (`fractal_helper.py:11-12, 56-68`).
- The lead reads a `path:line` itself only where two folds disagree (`deep-read.json:27`).
- `graphify query` always takes `--budget 800` (`:27`). That flag and `hc wait --children all` are NOT CHECKED.

**It answers with `NOT FOUND`** for anything no fold supports (`:28`). sure-quality, the default preset (`sure-quality.json:3`), says `NOT IN CONTEXT` instead (`sure-quality.json:88`).

**It adds notes and the vault, which the lean presets leave out** (`lean-long.json:70`):
- `memory.base` adds a SessionStart print and a guard on Edit/Write (`loadout/kits/remember/memory/memory.base/install.py:42-45`).
- `obsidian.base` adds a VAULT.md that is shown at start (`obsidian.base/install.py:58-72`).
- `fractal.obsidian` adds the `fractal-vault/` export (`fractal.obsidian/install.py:5-7`).

**It drops several pieces:**
- `rtk` (`:31`).
- `fractal.rules`, which solo-recall, lean-long and ship-guarded all have (`solo-recall.json:11`).
- `deny.tools` (`solo-recall.json:7`).
- `plugins.lean`'s `--off` switches (compare `deep-read.json:6` with `lean-long.json:9`).

**It has no `settings` block.** Applying a preset removes the previous preset's settings (`presetGHM.py:134-138`). So switching from lean-long or sure-quality to deep-read removes the Concise output style, the 1h cache and the skill-listing limit (`lean-long.json:35-41`), even though `cache.keep` stays in the list.

## Conflicts

**With itself:**
1. **"Nothing is edited"** (`:24`) is not true of its own steps:
   - `brief` writes `scratch/briefs/NAME.md` and creates `scratch/reports` (`fractal_helper.py:46-49`).
   - Helpers write their reports there (`fractal_helper.py:10`).
   - Step 5 may save a note and run an export that rewrites `fractal-vault/` (`deep-read.json:29`, `fractal.obsidian/install.py:7-8`).
2. **"Every write guard beyond deny.base" is left out (`:31`), but the list still installs `memory.base`, which adds an Edit/Write guard** (`memory.base/install.py:44`). Meanwhile the helper started without `hc` gets `--allowedTools ... Write Edit` (`fractal_helper.py:52`). deny.base only blocks secrets, destructive git and `rm -rf`, and asks before commit or push (`deny.base/install.py:18-32`). It does not stop a helper from editing the notes. "No edits" is a request, not something the setup enforces.
3. **Step 3 and step 4 pull against each other.** Step 3 says to read files yourself only where folds disagree. Step 4 wants `file:line` for every claim (`:27-28`). Most claims would then cite lines that only a haiku helper saw.
4. **The helper starter assumes a guard this preset does not install.** It expects `herdr.verbs` to be the guard that allows the `hc` line (`fractal_helper.py:9`, `fractal.herdr/install.py:6-7`). deep-read does not list `herdr.verbs`; ship-guarded does (`ship-guarded.json:14`).

**With other presets:**
- **"Do not mix with another preset's steps"** (`:24`) cannot be fully kept. A second apply does not remove the first preset's pieces (`presetGHM.py:26-27`). After lean-long or sure-quality, their hooks stay, for example `rtk.base`, `packet.state`, `run.lean`, `subagents.lean`, and sure-quality's Stop checks `claims.files` and `review.diff` (`sure-quality.json:22-44`). Those hooks keep running under deep-read's steps, including the rtk that deep-read says it leaves out.
- **Helpers:** lean-long, lean-short and sure-quality send work to `apex-reader`/`apex-worker` (`lean-long.json:58`, `sure-quality.json:84`). deep-read uses herdr helpers. lean-bone forbids subagents (`lean-bone.json:49`).
- **Which preset to pick:** lean-skeleton and lean-lang send wide reading to a subagent that returns a card (`lean-skeleton.json:53`, `lean-lang.json:53`). That overlaps with deep-read's purpose, but they edit.

## The rule a model is most likely to ignore

**Step 3: "only where two folds disagree or an OPEN line matters, read the named path:line yourself"** (`deep-read.json:27`).

1. **Step 4 pushes against it.** Step 4 asks for `file:line` on every claim (`:28`). A careful model will open the cited lines to check them rather than repeat a haiku report.
2. **The fold is easy to doubt.** It may come back `UNSHAPED`, as the helper's last six lines (`fractal_helper.py:59-61`). Then nothing tells the model whether two folds disagree, and it will read the files itself.
3. **The habits of the default preset point the other way.** sure-quality's rule 7 is "claim only what a line you read … shows" (`sure-quality.json:88`). Its leftover `claims.files` hook can also send the session back.

The runner-up is step 2's full helper launch. When there are only one or two "maybe" children, the model will usually read them directly instead of running brief, wait and fold.

## 5 tasks that separate deep-read from its nearest preset, solo-recall

solo-recall is the nearest preset by pieces. They share 6 pieces: deny.base, plugins.lean, graphify.base, fractal.base, trim.pointer and cache.keep. solo-recall has the same "whole; do not mix" wording and no settings (`solo-recall.json:4-21`). It has no helpers, memory or vault (`:28`), and it locates with cards one level at a time and no `grep -r` (`:22`).

1. **A question whose answer is spread over 4 or more top-level areas of a notes corpus** (for example, "where did we decide X, and what later notes contradict it?"). deep-read should run several haiku helpers at once and fold their reports. solo-recall goes down one card at a time itself. Compare lead tokens and total cost.
2. **A question whose answer is not in the corpus.** deep-read should say `NOT FOUND` after its yes/no/maybe scan. Watch whether solo-recall reports a missing answer as clearly, or makes one up.
3. **A corpus where two notes contradict each other, planted in different subtrees.** This is the only case where step 3 lets deep-read read the lines itself. It shows whether the disagreement gets noticed when only folds are seen.
4. **A question, then "save that as a note".** deep-read must ask Max, write through memory.base into `docs/70-research/ideas`, and re-export `fractal-vault/` (`deep-read.json:9,29`). solo-recall has no memory or vault rules.
5. **A command whose output is very long, such as one that prints a 20 KB log.** deep-read cuts shell output at 8000 with no rtk. solo-recall uses rtk and cuts at 12000, then greps the saved file (`solo-recall.json:25`). Compare how much reaches the context and whether the answer survives the cut.

A sixth check is worth adding: after the session, compare `git status`. Helpers that edited files would show deep-read's "nothing is edited" is not enforced.

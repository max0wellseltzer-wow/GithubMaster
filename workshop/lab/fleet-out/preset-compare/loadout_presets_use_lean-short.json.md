The preset file never lists its own folder's contents, and I couldn't list the directory. I read `lean-short.json`, `lean-long.json`, `solo-recall.json` and `sure-quality.json` in `loadout/presets/use/`. `bare.json`, `race-short.json`, `lean-talk.json`, `x-apex.json` and `README.md` are not in that folder. Any other presets there are NOT CHECKED. `presetGHM.py` also finds presets under `experiments/` (loadout/presets/presetGHM.py:55-57), which I did not open.

## What lean-short changes

It is lean-long with one difference: the prompt cache lasts 5 minutes instead of 1 hour.
- **The setting:** `"promptCacheTtl": "5m"` (loadout/presets/use/lean-short.json:40) against `"1h"` (loadout/presets/use/lean-long.json:36).
- **Everything else is the same:** the pieces (lean-short.json:4-23 = lean-long.json:4-23), env (24-34 in both), and workflow steps 1-7 (lean-short.json:56-62 = lean-long.json:56-62).
- **A test enforces this.** The selftest fails unless the two files are equal once name, `for`, `leaves_out`, the cache setting, its `judged` note and the first workflow line are removed. It also requires `5m` (presetGHM.py:368-379).

So a session behaves the same: same tools, hooks, caps (shell output 12000, reads 8000 tokens), haiku helpers at medium effort, Concise replies, and the 3-line end. What differs is what you pay:
- **Cache write cost:** a 5-minute write costs 1.25x input and a 1-hour write 2x (lean-short.json:51).
- **Pauses:** any gap over five minutes rebuilds the whole cache (lean-short.json:3).
- **Intended use:** unattended work ("the bench, scheduled tasks, a long job left to run", lean-short.json:3). It is not for "a cloud session with a person or long waits in it", where 5m cost 17% more (lean-short.json:3).

Next to the others:
- **sure-quality** is the default since 2026-11-29 (sure-quality.json:3). It is lean-long plus 9 memory pieces, 13 check pieces and workflow rules 7-9 (sure-quality.json:23-44, 88-90; presetGHM.py:46-52, 401-407). Its cache is also 1h (sure-quality.json:58).
- **solo-recall** is much thinner: 9 pieces, 3 env limits, no settings block (solo-recall.json:4-19).

## Conflicts

**Within lean-short itself**
1. **Helpers are left out, yet a step uses them.** `leaves_out` says "helpers" (lean-short.json:70). Step 3 tells the session to use helpers ("apex-reader (read), apex-worker (edit)", lean-short.json:58). The pieces include `subagents.base` and `subagents.lean`, and the haiku helper env is set (lean-short.json:20-21, 28-29). One possible reading: "helpers" in `leaves_out` means something else, such as helper sessions (herdr's `hc`, loadout/README.md:25). The file doesn't say.
2. **The helper names don't match.** `judged` justifies `subagents.lean` with "lean-reader" (lean-short.json:49), but step 3 names "apex-reader"/"apex-worker". Which agents `subagents.lean` actually installs is NOT CHECKED.
3. **Steps that need a person, in a preset for when nobody is there.**
   - Step 5 says "New task: /clear" (lean-short.json:60). /clear is a slash command; whether a model can trigger it itself is NOT CHECKED. solo-recall's own step 3 has the session "ask Max to /clear" (solo-recall.json:24).
   - The `outside` entry needs a person to type `/mattpocock-skills:handoff` (lean-short.json:65-68).
   - Both contradict the stated use, "work nobody pauses" (lean-short.json:3). And if someone does step in, the pause itself rebuilds the cache.
4. **Its evidence is partly borrowed.** The first figure is for "race-short, these pieces with this cache" (lean-short.json:3), a different arm. Only the later re-measures (2026-11-28, ticket 25) are of lean-short itself.

**With other presets**
- **lean-long and sure-quality:** they disagree only on the cache, and each says where it applies (lean-long.json:47; sure-quality.json:69). The real risk is drift, and the selftest checks for it.
- **Switching from sure-quality to lean-short doesn't uninstall anything.** Applying a new preset replaces steps and limits but "does not remove the first one's pieces" (presetGHM.py:26-27). The memory and check hooks would keep running under lean-short's name.
- **A cache setting you set yourself wins.** If you set `promptCacheTtl` by hand, `limits()` keeps your value over the preset's (presetGHM.py:137-138). The session would then run lean-short's steps without its 5m cache, and the only sign is a "kept yours" line (presetGHM.py:149).
- **solo-recall** wants no mixing ("do not mix with another preset's steps", solo-recall.json:21) and tells the session not to grep until `find` comes up empty (solo-recall.json:22). lean-short's step 4 says "grep the file" (lean-short.json:59), but that means grepping a cut-down test log, so it is a mild tension rather than a clash.

## The rule a model is most likely to ignore

**Step 1: "Read line ranges, never a whole big file"** (lean-short.json:56).
- "Big" is never defined, so there is no clear point where the rule applies.
- Reading the whole file is the model's habit and what the Read tool does when given no offset.
- `CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS=8000` (lean-short.json:26) caps the read quietly. The model never sees a failure that would push it to use ranges.
- It also needs a detour first (`fractal.py find`, then `open`) before the model can read the file it already thinks it wants.

Runner-up: **step 5 (/clear)**. This one is more likely unfollowable than ignored in unattended runs (see conflict 3).

## 5 tasks that separate lean-short from lean-long

Since the rules are the same, answers should be equally correct; the difference shows in cost (cache writes and rebuilds).

1. **An unattended multi-file edit with no gap over 5 minutes** (the ticket 17/25 bench task). Expect lean-short to be cheaper. The file reports -16% on the wide task and -27% on the long task (lean-short.json:3).
2. **The same task, but each test run takes about 7 minutes** (for example `pytest` with a slow fixture). In lean-short each wait outlasts the cache and every turn after it rebuilds the prefix. lean-long should win.
3. **An interactive session where a person answers a question after 10-20 minutes.** This is the case where lean-short's 5m is said to cost more: +17% on a cloud session with a person (lean-short.json:3; lean-long.json:47).
4. **A short task (3-5 turns, under 5 minutes total).** Only the write price differs (1.25x vs 2x, lean-short.json:51), which isolates the cheaper write.
5. **A task with many compactions** (ticket 26's REPAY task: 5-9 compactions, lean-short.json:74). Each compaction rebuilds the cache under both presets, so the gap should shrink. This tests whether the 5m advantage holds when rebuilds are forced anyway.

Whether `promptCacheTtl` also applies to the haiku helpers' own calls is NOT CHECKED. That would affect task 2 if the main session waits on a helper for over 5 minutes.

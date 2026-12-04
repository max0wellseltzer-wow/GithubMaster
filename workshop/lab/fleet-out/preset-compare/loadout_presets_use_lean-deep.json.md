# lean-deep: what it changes, where it conflicts, and 5 tasks that separate it from lean-long

**Folder contents:** I can't list directories. In `loadout/presets/use/` I confirmed **lean-long**, **lean-short**, **solo-recall** and **sure-quality**. `lean-talk` is mentioned in the selftest (`presetGHM.py:389`) but is not at `use/lean-talk.json`. `x-apex` is not at `use/x-apex.json` either. The folder may hold other presets: NOT CHECKED. I also did not read any piece's code (`reads.*`, `memory.recipes`, `run.lean` and so on), so what each piece does comes from the preset text only.

## What lean-deep changes in a session

It describes itself as "lean-long plus the read and memory savers under test (2026-11-23)" (`lean-deep.json:3`). It adds four pieces that lean-long lacks:
- `reads.once`: a `[read.once]` line means "the file is already above: use it" (`:13`, step 5 at `:34`).
- `reads.outline`: reading a big file whole is refused and you get an outline, "the file's map". You then read line ranges (`:14`, `:35`).
- `reads.fence`: generated folders are fenced off (`:3`, `:15`).
- `memory.recipes`: when a prompt resembles a solved task, the old route is offered. The rule is "check it, then use it" (`:17`, `:35`). sure-quality has this piece too (`sure-quality.json:40`).

But lean-deep is **not** lean-long plus four pieces. Compared with `lean-long.json`, it is also missing a lot.

**Pieces lean-deep lacks:**
- `tools.core` (`lean-long.json:7`)
- `graphify.nomcp` (`:11`)
- `compact.window`, `compact.base`, `compact.indra` (`:16`, `:18-19`)
- `subagents.base`, `subagents.lean` (`:20-21`)
- `run.lean` (`:22`)
- the `--off` flags on `plugins.lean`. lean-deep has bare `plugins.lean` (`lean-deep.json:8`), so caveman and context7 stay on. lean-long measured those two as about 8% dearer (`lean-long.json:72`).

**Env and settings lean-deep lacks:**
- env: `CLAUDE_CODE_SUBAGENT_EFFORT`, `CLAUDE_CODE_GOAL_CHECKIN_MINUTES` and `CLAUDE_CODE_ENABLE_PROMPT_SUGGESTION` (`lean-long.json:29,32-33`).
- It has **no `settings` block at all**. So there is no 1h cache, no Concise output style, autoMemory and awaySummary are not set, and skill listing is not cut down (`lean-long.json:35-41`).
- When you switch from lean-long, `limits()` deletes the previous preset's settings (`presetGHM.py:134-136`). Claude Code's defaults come back.

**Workflow lines lean-deep lacks:**
- the TOLL line (`lean-long.json:55`)
- the skill-librarian step (`:61`)
- the named helpers apex-reader and apex-worker (`:58`)

The piece list is solo-recall's own pieces (`solo-recall.json:5-13`) with `deny.tools` swapped for `tools.lean`, plus `packet.state` and the four new savers. The 2026-11-23 date in `:3` comes before lean-long's 2026-11-25 upgrade (`lean-long.json:3`). That suggests lean-deep was copied from an older lean-long and never updated (an inference).

Nothing keeps it in step with lean-long. The selftest checks lean-short, lean-talk and sure-quality against lean-long (`presetGHM.py:369-407`), but not lean-deep.

## Conflicts within the file

1. **The "lean-long plus" claim is false.** About nine pieces, three env keys and all of lean-long's settings are missing (see above). The preset is kept only "if its arms beat lean-long" (`:3`). Any such contest would mix the effect of the four new savers with the effect of the missing pieces.
2. **Step 3 has no proper helper behind it.** It says "Wide reading goes to a subagent (haiku) that returns a card" (`:32`). But `subagents.base` and `subagents.lean` are absent. Per lean-long's notes, those are what tell a helper about the card index and give it a small tool list. Without them the helper is general-purpose, which lean-long measured at a median of 22,708 units against lean-reader's 3,515 (`lean-long.json:44,50`). That works against "more usage is not" (`lean-deep.json:29`).
3. **`leaves_out` says "helpers, memory notes"** (`:39`). Yet step 3 uses a helper, and `memory.recipes` plus step 6b inject memory notes (`:17`, `:35`). lean-long's `leaves_out` has the same "helpers" contradiction (`lean-long.json:58` vs `:70`).
4. **Step numbering is out of order.** "6b" sits before "6" (`:35-36`), and there is no 6a.
5. **Step 4 may promise something no installed piece does.** It says "a failing run comes cut to its evidence with a path" (`:33`). In lean-long, that cutting is credited to "code doing what a model would" (`lean-long.json:3`), and lean-deep drops `run.lean`. Whether `trim.pointer` or rtk does the cutting instead: NOT CHECKED.
6. **`[read.once]` and compaction may clash.** Step 5 says the file "is already above: use it". After a compaction the file text is gone, and lean-deep has no `compact.base` or `compact.indra` to tell the summary what to keep. Whether the `reads.once` hook resets on compaction: NOT CHECKED.

## Conflicts with other presets

- **Switching presets leaves old pieces behind.** Applying a preset replaces steps and limits but "does not remove the first one's pieces" (`presetGHM.py:26-27`). Going from lean-long or sure-quality to lean-deep keeps their compact, subagent and memory hooks running under lean-deep's steps. Going back keeps `reads.outline`, `reads.fence` and `reads.once` running under lean-long's steps, and lean-long's steps never mention `[read.outline]` refusals. A bench arm is clean only on a fresh workspace.
- **sure-quality also contains `memory.recipes`** (`sure-quality.json:40`). Its step 9, "Failed approach: `dead:`, never retry" (`:90`), could clash with a recipe that replays an old route. That only matters if both presets' pieces end up in one workspace.
- **solo-recall and lean-deep share both pieces and steps.** solo-recall says "do not mix with another preset's steps" (`solo-recall.json:21`). lean-deep reuses its steps 1–2 almost word for word.

## The rule most likely to be ignored

**Step 3: "Wide reading goes to a subagent (haiku) that returns a card, not the files"** (`:32`).
- No named agent is installed, and nothing tells the helper what a "card" is (the pieces that did this, `subagents.base` and `subagents.lean`, are absent).
- Steps 1, 5 and 6b push the main model to read line ranges itself, and the outline refusal hands it the map directly. So doing it in-thread always looks cheaper than starting a helper.
- No hook enforces step 3. Steps 5 and 6b are backed by injected `[read.once]`, `[read.outline]` and `[memory.recipes]` lines. Step 3 is plain prose.

The runner-up is step 7's three-line end (`:37`). lean-deep drops the Concise output style that backs it in lean-long (`lean-long.json:37`).

## 5 tasks to separate lean-deep from lean-long (the nearest preset)

For each, compare cost and whether the result is right.

1. **Reading a big file.** "Explain what `<2,000-line file>` does and fix one function in it." lean-deep should get an outline refusal and then read ranges. Watch whether the model asks for the whole file again.
2. **Coming back to the same file.** A multi-step edit that returns to the same 3–4 files over 20+ turns. This tests `[read.once]` (fewer re-reads) and lean-deep's missing `compact.*`. Watch for wrong "already above" claims after a compaction.
3. **Search that crosses generated output.** "Find every caller of X" in a repo with `graphify-out/`, `build/` or `dist/`. `reads.fence` should keep the hits in source. Check that it does not hide something the task needs, such as cards that come from `graphify-out`.
4. **A repeated task.** Solve task A, `/clear`, then give a close variant A′. This tests `memory.recipes`: cost of A′, and whether the model checks the recipe or blindly replays a wrong route.
5. **A long, wide session with a pause.** Survey 30+ files, pause over 5 minutes, then edit. This exposes lean-deep's missing pieces rather than its additions: no 1h cache, general-purpose helpers instead of `subagents.lean`, caveman and context7 left on, no `compact.indra` (measured +19% without it, `lean-long.json:74`). If lean-deep loses here, the loss is not due to the read savers.

Tasks 1–4 measure the four savers. Task 5 measures the missing pieces. Fixing that mix-up first, by rebuilding lean-deep as lean-long's current pieces, env, settings and steps plus the four savers, would give the "beat lean-long" test (`:3`) a clean contrast.

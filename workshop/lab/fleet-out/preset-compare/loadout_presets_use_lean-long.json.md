Note: I couldn't list the folder. I read `lean-long.json`, `lean-short.json` and `solo-recall.json`. The guessed names `bare.json`, `race-short.json` and the two `README.md` files do not exist. Any other preset in `use/` is **NOT CHECKED**. I also did not read the piece definitions (`subagents.lean`, `packet.state`, `compact.indra`, and the rest), so what each piece actually injects is **NOT CHECKED**.

## What lean-long changes in a session

Compared with `solo-recall`, which it calls its base ("solo-recall plus…", lean-long.json:3):

- **More pieces.** It swaps `deny.tools` for `tools.lean` + `tools.core` and adds `graphify.nomcp`, `packet.state`, `compact.window`, `compact.base`, `compact.indra`, `subagents.base`, `subagents.lean` and `run.lean` (lean-long.json:5-22 vs solo-recall.json:4-14). It also switches off 5 plugins, including caveman and context7 (lean-long.json:9).
- **Subagents.** They run on haiku at medium effort (lean-long.json:28-29). The stated reason is that they do reading, not judgment (lean-long.json:45).
- **Settings.**
  - 1-hour prompt cache (lean-long.json:36).
  - Concise output style (lean-long.json:37).
  - No auto-memory and no away summary (lean-long.json:38-39).
  - Skill listing almost off at 0.001 (lean-long.json:40). Skills are found through the librarian instead (lean-long.json:61).
  - Tool search on, git instructions off, goal check-ins and prompt suggestions off (lean-long.json:30-33).
- **Workflow rules.**
  - Cost is framed as TOLL + REPAY, where REPAY is what a session pays again after it forgets (lean-long.json:55).
  - Batch independent calls into one message (lean-long.json:57).
  - Send reading and editing to apex-reader / apex-worker (lean-long.json:58).
  - Failing tests arrive cut down to the evidence plus a path: "Don't rerun: grep the file" (lean-long.json:59).
  - On a new task, /clear and let the state packet restore the work (lean-long.json:62).
  - End with three lines: RESULT / FILES / OPEN (lean-long.json:63).
- **Deliberately left out.** No earlier autocompact, because every compaction rebuilds the cache (lean-long.json:48). No caveman mode (lean-long.json:51).

**The nearest preset is `lean-short`.** Its pieces and env match lean-long line for line (lean-short.json:4-34 vs lean-long.json:4-34). Its workflow differs only in the name line (lean-short.json:54). The one setting that differs is the cache: `promptCacheTtl` is `"5m"` (lean-short.json:40) against `"1h"` (lean-long.json:36). lean-short says a selftest keeps the two equal apart from the cache (lean-short.json:3); I did not run that selftest. **So the model gets the same instructions in both, and the only difference is the bill when there are idle gaps.**

## Conflicts

**Inside lean-long itself:**
1. **Helpers are both left out and required.** `leaves_out` lists "helpers" (lean-long.json:70). But step 3 tells the model to use apex-reader / apex-worker (lean-long.json:58), and `subagents.base` / `subagents.lean` are loaded (lean-long.json:20-21).
2. **Helper names don't match.** The `judged` note measures "lean-reader" (lean-long.json:50), while the workflow names "apex-reader" (lean-long.json:58). Which agent actually exists is **NOT CHECKED**.
3. **Two answers on what survives a /clear.** Step 5 says the state packet restores the work (lean-long.json:62). `outside` says that a conversation that must carry over needs the user to type the handoff skill before /clear (lean-long.json:66-67). The model also can't run /clear itself. solo-recall states this honestly: "ask Max to /clear" (solo-recall.json:24).
4. **compact.indra is filed as two things.** The `for` text calls it "(judged)" (lean-long.json:3). It is not in `judged` (lean-long.json:42-52) but does appear in `measured` (lean-long.json:74).
5. **The measurements may predate the settings.** Line 49 says that before 2026-11-29 the settings file was rejected, so "Concise, the 1h cache and the rest never applied". The ticket 20 measurement used for `measured` was applied 2026-11-25 (lean-long.json:72). So at least some of the numbers may have been taken without these settings live. The date of ticket 26 is **NOT CHECKED**.
6. **Its own note argues against it.** The `promptCacheTtl` note admits lean-short is 27% cheaper on the long task (lean-long.json:47). That leaves "longer and cheaper" (lean-long.json:3) depending only on a person pausing between turns.
7. **Minor.** Step 3 calls `python` and step 6 calls `python3` (lean-long.json:58, 61).

**With solo-recall:**
- solo-recall says "do not mix with another preset's steps" (solo-recall.json:21), yet lean-long describes itself as solo-recall plus more (lean-long.json:3).
- The rules differ in detail:
  - solo-recall forbids `grep -r` and folder listings until `find` comes up empty (solo-recall.json:22). lean-long drops that rule.
  - solo-recall allows reading a whole file when you will edit most of it (solo-recall.json:23). lean-long says "never a whole big file" (lean-long.json:56).

## The rule a model is most likely to ignore

**Step 4: "Don't rerun: grep the file"** (lean-long.json:59).
- It works against a strong habit: after an edit, models rerun the tests to confirm the fix.
- The rule is ambiguous. It plainly means "don't rerun just to see the output again", but it reads like "never rerun", so the model may decide it doesn't apply after a change.
- Every rerun costs a full turn, and each turn re-reads the prefix (lean-long.json:57).

Runner-up: **step 3, delegating to helpers.** Line 70 says helpers are left out, and line 44 says every subagent costs up to 4,000 bytes. With "more usage is not [allowed]" (lean-long.json:54), a model has a defensible reason to skip delegation.

## 5 tasks to separate lean-long from lean-short

Because the instructions are identical, the tool calls in both transcripts should match. Compare cache-creation tokens and dollar cost, not behaviour.

1. **Supervised refactor with 10–40 minute pauses between turns.** Every gap falls between 5 and 60 minutes. lean-long should be cheaper, because lean-short rebuilds the cache after every pause (the logic at lean-long.json:47).
2. **The same refactor run unattended, with no gaps.** lean-short should win by about 27%, as in ticket 25 (lean-short.json:3). This also tests whether that claim reproduces.
3. **Pauses only under 3 minutes (rapid back-and-forth).** Neither cache expires, so the difference is purely the cache write price: 2x input for 1h vs 1.25x for 5m (lean-short.json:51).
4. **A session with a single gap over 60 minutes.** Both presets rebuild the cache, so lean-long paid the higher write price for nothing. This shows where 1h stops being worth it.
5. **A long-compaction (REPAY-style) task, like ticket 26, with a 10–20 minute wait inside it.** An example is a slow test suite or a person approving a /clear and packet resume. With 5–9 compactions a run (lean-long.json:74), cache rebuilds already dominate the cost (lean-long.json:48). This checks whether the TTL matters on top of that, and whether a long tool wait counts as an idle gap.

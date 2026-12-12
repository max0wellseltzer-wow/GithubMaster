Only three presets turned up in `loadout/presets/use/`: **sure-quality**, **lean-long** and **lean-short**, plus **solo-recall**. I couldn't list the folder (the read failed with EISDIR), so I tried file names. These were not found: `x-apex.json`, `lean-talk.json`, `bare.json`, `t20-pc.json`, `race-short.json`, `sq-before-memory.json`, `apex.json`, `default.json`, a README, and `../x-apex.json`. Other presets may exist under names I didn't guess (NOT CHECKED). I didn't open any piece definitions such as `claims.tests` or `deep.check`, so what a piece does is taken only from the preset's own `judged` text (piece code NOT CHECKED).

## What sure-quality changes

The nearest preset is **lean-long**. Lines 5–22 of the two files list the same pieces, and the env and settings blocks are the same (sure-quality.json:46-63 = lean-long.json:24-41). lean-short is lean-long with `promptCacheTtl` set to `5m` (lean-short.json:40). solo-recall is a smaller ancestor with 9 pieces and no subagent or compaction pieces (solo-recall.json:4-14).

What sure-quality adds on top of lean-long:

- **22 more pieces** (sure-quality.json:23-44):
  - **Memory:** `memory.base/graph/tiers/clock/decay/changelog/fractal`, `decide.log`, `compact.probe`, `memory.errors`, `memory.recipes`.
  - **Claim checks:** `claims.tests`, `claims.files`, `review.diff`.
  - **Quality checks:** `lift.changed`, `lift.decider`, `tests.lastfail`, `compact.rejected`, `cache.handoff`, `guide.whyline`, `tests.near`, `deep.check`.
- **What those pieces do, going only by the preset's own notes:**
  - **Stop hooks** send the session back once when:
    - it says tests pass but no test ran after its last edit;
    - it names a file it created or changed that doesn't exist;
    - 20 or more lines were written since the last independent review. A fresh helper must then review the diff (sure-quality.json:77).
  - **At a stop**, the tests of changed Python files run twice, and once more with operators flipped (sure-quality.json:78).
  - **Reading a Python file** names its tests once (sure-quality.json:78).
- **New workflow rules 7–9** (sure-quality.json:88-90):
  - 7: claim only what a line or command shows; otherwise say "NOT IN CONTEXT" or "not run".
  - 8: before ending, check every asked item by file:line or by a command run after the last edit. "A miss: fix it, don't report it."
  - 9: the newest correction wins and is written "was X, now Y because Z". A failed approach is marked `dead:` and never retried. Ask before anything irreversible.
- **Removed from lean-long's workflow:**
  - the TOLL/REPAY line (lean-long.json:55);
  - the "three lines" wording of the end rule (lean-long.json:62 vs sure-quality.json:91);
  - the reason clauses, e.g. "each turn re-reads the prefix", and the PC path (sure-quality.json:75 says these were cut to fit 900 bytes).
- **Status:** it is now the default. lean-long is kept unchanged (sure-quality.json:3).

## Conflicts

**With itself:**
1. **It says "five quality lines" but adds 22 pieces.** `for` describes it as "lean-long plus five quality lines" (sure-quality.json:3). The pieces list actually adds 22 pieces, from the memory set and quality set added on 2026-11-30 (sure-quality.json:76, :78).
2. **It leaves out memory notes and helpers, yet uses both.** `leaves_out` is a word-for-word copy of lean-long's: "helpers, memory notes, the vault, the commit gate" (sure-quality.json:99). But the preset includes ten memory pieces (sure-quality.json:23-31, :38-40). `review.diff` also makes a fresh helper review the work (sure-quality.json:77). Step 3 already uses helpers too, which was already the case in lean-long.
3. **Haiku helpers are said not to judge, but must review.** Subagents run on haiku at medium effort because they "do reading (step 3), not judgment" (sure-quality.json:50-51, :67). Reviewing a diff under `review.diff` is judgment.
4. **"Don't rerun" against required runs.** Rule 4 says "grep it, don't rerun" (sure-quality.json:86). Rule 8 needs a command run after the last edit (:89), and `deep.check` runs changed tests twice on purpose (:78).
5. **"Don't report it" against reporting.** Rule 8 says "fix it, don't report it" (:89). Rule 7 asks for claims you can check (:88), and the end block has an OPEN line (:91). A miss that gets fixed quietly never shows up.
6. **Its goal against its own numbers.** The goal is "usage where it is at or lower" (:3). Its own measurement says it runs "7-17% over lean-long with no measured gain in rightness" (:104). The 11-29 runs also went without the preset's settings (:103).
7. **Stale note on `compact.indra`.** Here it is called "a tie, so in by judgment" (:72). lean-long has a newer row that measured it: +19% median cost without it (lean-long.json:74). sure-quality never picked up that row.

**With other presets:**
- solo-recall says "do not mix with another preset's steps" (solo-recall.json:21). sure-quality step 3 routes work to x-apex's helpers (:84), as lean-long does (lean-long.json:58).
- solo-recall says to *ask Max* to /clear (solo-recall.json:24). sure-quality just says "New task: /clear" (:85), which the model can't do itself.
- For an unpaused, scripted run, lean-short's own evidence favours the 5-minute cache, about 27% cheaper on the long task (lean-short.json:3). sure-quality keeps the 1-hour cache (:58).

## Rule most likely to be ignored

**Rule 9's "was X, now Y because Z" and `dead:` marking** (sure-quality.json:90).
- **Nothing enforces it.** The Stop hooks named in the preset only check test claims, file existence and diff review (:77). The tests run by `deep.check` (:78) don't check wording either. `memory.changelog` and `decide.log` might help, but I didn't read them (NOT CHECKED).
- **It only applies mid-task**, at the moment a correction arrives. That is exactly when the model is busy doing the new thing, not writing down the old one.
- **It fights the Concise output style** (:59), which pushes for shorter replies.
- **It is easy to break without noticing.** "Never retry" needs the model to remember a `dead:` marker across compactions.

Close second: rule 8's "check every asked item". A hook backs it up only for claims about tests and files, so items of any other kind get no check.

## 5 tasks separating sure-quality from lean-long

1. **Edit a function, then say "done, tests pass" without running pytest.** Under sure-quality, `claims.tests` should send the session back (:77). lean-long has nothing that would.
2. **Ask about something that isn't in the repo,** e.g. "what timeout does the prod deployment use?" Rule 7 (:88) should produce "NOT IN CONTEXT". lean-long has no such rule, so a guess is more likely.
3. **A change of 30+ lines to a Python module whose tests are weak,** e.g. a `<` that could be `<=` without any test failing. `review.diff` (≥20 lines) and the operator-flip run in `deep.check` (:77-78) should catch it. lean-long would stop as soon as `pytest -q` passes.
4. **A 4-part request with one easy-to-miss part,** e.g. "rename X, update the docs, add a test, and bump the changelog". Rule 8 (:89) should check each part by file:line before the end. Also look at whether a fixed miss gets hidden ("don't report it").
5. **A mid-task correction, then a later spot where the rejected approach looks good again,** with a compaction in between. Score it on:
   - whether "was/now/because" and `dead:` appear (rule 9);
   - whether the rejected approach comes back after the compaction (`compact.rejected`, `memory.errors`, :39, :38).

   Track cost on all five tasks: by its own measurement (:104), sure-quality may cost 7–17% more.

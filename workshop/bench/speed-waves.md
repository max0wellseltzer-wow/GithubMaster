# Speed waves: 40+ ideas to cut usage, one at a time

Hand-written tracker (not generated, unlike LIVE.md and STACKS.md here). Started 2026-11-30 at Max's request.
Goal: lower usage (tokens, cost) without losing quality. Speed is not a goal: Max, 2026-11-30, "slow is fine, we
are going for savings". Ideas are worked one per turn or so, for quality. Each row says what was checked or
measured, so a closed idea is never redone.

Status words: DONE (changed and checked), ALREADY (was in place, checked), SKIPPED (checked, not worth it, reason
given), MAX'S CALL (needs Max's choice), NOT STARTED.

Key finding (idea 13): text that rides in every request is read from the prompt cache and is cheap. Real savings
are in big tool outputs, things loaded that are not needed, extra turns and helpers, and the model choice.

## Wave 1: how a session works (no file changes)

| # | Idea | Status | Checked / measured, why |
|---|---|---|---|
| 1 | Low effort on simple questions | ALREADY | habit, no file |
| 2 | Independent tool calls in parallel | ALREADY | preset step 2 |
| 3 | Read line ranges only | ALREADY | preset step 1 |
| 4 | `fractal.py find` before grep | ALREADY | SessionStart hook says so |
| 5 | No helpers for small lookups | ALREADY | habit, no file |
| 6 | Short replies | ALREADY | caveman plugin |
| 7 | No re-read after an edit | ALREADY | habit, no file |
| 8 | Failures only in test output | ALREADY | preset step 4 (`pytest -q`) |
| 9 | No extra checking loops | ALREADY | habit, no file |
| 10 | `/clear` between tasks | ALREADY | preset step 5 |

## Wave 2: startup hooks

| # | Idea | Status | Checked / measured, why |
|---|---|---|---|
| 11 | Time each SessionStart hook | DONE | 2026-11-30: doctorGHM `--start` 6.5-8.0 s, 0 bytes; graph_map 0.26 s, 15,879 bytes; fractal hook 0.07 s, 2,213 bytes; the other 4 at most 0.12 s, 83 bytes |
| 12 | Graph rebuild on demand only | SKIPPED | saves time, not tokens (graph_fresh 0.10 s at start); speed is not the goal |
| 13 | Shrink the graph map | SKIPPED | The map refills to its CAP (16,000 B), so trimming saves 0; only a lower CAP saves, and that loses files listed. Max set 16k on 2026-11-19. Measured 2026-11-18: the map was about 0.23% of cost. Bytes: names 11,079, purposes 2,721, repeated folder lines 356 |
| 14 | Remove overlapping rules (caveman, Concise, preset) | SKIPPED | small, cached text; each layer is a choice Max made; the caveman skill states who wins when they pull apart |
| 15 | One script for all hooks | SKIPPED | saves time, not tokens: all but the doctor are under 0.3 s |
| 16 | Cache the doctor's result per commit | SKIPPED | saves time (about 7 s a start), not tokens: the doctor adds 0 bytes when healthy |
| 17 | Fix preset mismatch | DONE | 2026-11-30: setup had run on commit 1f641222 (preset.txt `lean-talk`), then the session moved to f97bc045 (`sure-quality`). Re-ran `loadout/cloudGHM.py`: all steps ok, receipt `sure-quality`, doctor `ALIVE: 0 faults` |
| 18 | RTK only on big outputs | SKIPPED (keep rtk) | contest: rtk alone cost more (`race-rtk` +21% to +71% against bare, deleted by rule 6), but inside lean-long it pays: `lean-long` $0.299 a run (5 runs) against `heir-long-dry`, lean-long without rtk, $0.329 (3 runs). This session: rtk saved 1.8K tokens, 33.4%, over 45 commands |
| 19 | Shorter per-prompt reminder | SKIPPED | Max, 2026-11-30: the caveman reminder does real work; it stays |
| 20 | Lazy card index | SKIPPED | the contest bench shows `fractal.rules` saves (-$0.044 a run); the hook is 2,213 B |

## Wave 3: tools and context

| # | Idea | Status | Checked / measured, why |
|---|---|---|---|
| 21 | Turn off unused MCP servers | ALREADY | 2026-11-30: `.mcp.json` is empty; the repo adds only graphify (connected). `ENABLE_TOOL_SEARCH=true`, so MCP tools load only by name until used. The other servers (github, Claude_Docs, claude-code-remote) come from claude.ai, not the repo; Claude_Docs' instructions (about 1.3 KB) ride in every request. Max found no off switch for it in claude.ai connector settings (2026-11-30); it may be a built-in feature, not a connector he added (not checked) |
| 22 | One index tool (fractal or graphify) | ALREADY, BENCH INCONCLUSIVE | `sure-quality` (the default) already leaves out graphify's map at start ("cards do it") and graphify's MCP server. Contest leads: `fractal.rules` -$0.044 a run; `race-map` among the two dearest runs ($0.744). Bench 2026-11-30 (wide-exam, sonnet), stopped at its 2 h limit in round 2: 8 rows. race-map RIGHT, RIGHT, WRONG ($0.451, $0.321, $0.492); race-cards RIGHT, RIGHT, WRONG ($0.479, $0.567, $0.490); sure-quality RIGHT, WRONG ($0.328, $0.477). Under 5 runs an arm: no verdict (rule 2). These rows predate the bench fix below, so pieces that read the transcript were off in them **Rerun ready (2026-12-03):** five fresh runs an arm, counted from 2026-12-03 so the rows from before the bench fix are left out: `python -B workshop/bench/seriesGHM.py --sheet workshop/vaults/wayfinder/first-whole-preset/read-task/wide-exam.toml --arm race-map --arm race-cards --arm sure-quality --runs 5 --since 2026-12-03`. Not run yet: held until the plan window resets |
| 23 | Trim CLAUDE.md files and skill list | ALREADY | 2026-11-30: no CLAUDE.md loads (only copies in workshop/archived/, now on branch `archive/workshop-archived`); skill listing capped at `skillListingBudgetFraction: 0.001` |
| 24 | Shorter skill descriptions | ALREADY | 20 skills, 7,357 B of descriptions, under the 0.1% listing cap |
| 25 | Remove unused agent types | SKIPPED | the 4 repo agents are installed by `sure-quality` and named by other presets; about 100 B each in context; the 6 built-in types cannot be removed by a repo |
| 26 | Helpers on a cheap model | ALREADY | 2026-11-30: readers haiku, workers sonnet (`.claude/agents/*.md`); `CLAUDE_CODE_SUBAGENT_MODEL=haiku`, effort medium |
| 27 | Stable text first, for the prompt cache | ALREADY | `promptCacheTtl: 1h` (the contest: 1 h for a person in the session, 5 min only for unattended work, preset `lean-short`); `cache_keep.py` runs at a model switch |
| 28 | Rarely used docs out of auto-loaded paths | ALREADY | nothing auto-loads: no live CLAUDE.md, `autoMemoryEnabled: false` |
| 29 | Fewer auto-loaded plugins | ALREADY | only `caveman@githubmaster` is on in `settings.local.json`; `tokeneconomizer` and `token-optimizer` are set on in `settings.json` but not installed in this container, so they load nothing |
| 30 | One output style | ALREADY | `outputStyle: Concise` only |

## Wave 4: environment and cloud

| # | Idea | Status | Checked / measured, why |
|---|---|---|---|
| 31 | Setup script installs dependencies | ALREADY | the environment runs `loadout/cloudGHM.py` |
| 32 | Pre-build the graph in CI | SKIPPED | saves time, not tokens; CI runners do not start at all now (red on master too, 2026-11-30) |
| 33 | Shallower clone | SKIPPED | saves time and disk, not tokens |
| 34 | Large files out of the clone | SKIPPED | saves time and disk, not tokens |
| 35 | Fractal index built in CI | SKIPPED | as 32 |
| 36 | `/fast` when speed matters | SKIPPED | costs more; savings are the goal |
| 37 | Cheaper main model | CLOSED | Max, 2026-11-30: not to be raised again |
| 38 | Bench: time and tokens per session | ALREADY | `workshop/bench/benchGHM.py --exam` writes `usage.txt` rows (billed cost, tokens of each kind, turns) |
| 39 | Undo a wave that hurts quality | ALREADY | contest rule 6: an entry that does not beat `bare` in two rounds is deleted; a wrong answer loses whatever it cost |
| 40 | Monthly check for unused pieces | ALREADY | `doctorGHM.py` runs at every session start; `checkupGHM.py` on demand |

## Found on the way

| # | Idea | Status | Checked / measured, why |
|---|---|---|---|
| 41 | Lower `autoCompactWindow` (now 333000: Max, 2026-11-30, "it was supposed to be 333,000"; compact.window and cache.handoff's hold at 290,000 follow it; this repo's own `.claude/settings.json` waits on Max) | NO | Max, 2026-11-30: "compaction is not worth the quality trade off"; maximum quality first. Reopen only if idea 42 shows a compaction that keeps quality. Contest lead for the record: `race-early` (70%) $0.270 against `lean-long` $0.299, on a two-minute task |
| 42 | A real test of compaction quality on long sessions | DONE: no loss found (5 runs an arm) | `workshop/vaults/wayfinder/first-whole-preset/long-task/compact-exam.toml`: five rulings and a correction said only in chat, big reads to fill the context, then late questions graded by code. Run 09:38 void (no `build = true`). Run 10:10 stopped (the copy kept its remote; repairs). **Round 1** ... (whole text below the table) |
| 43 | Fractal memory protocol, and every memory piece in the default | BUILT, TESTS QUEUED | Max, 2026-11-30: "give claude a functional geometric-harmonic-fractal-interdimensional memory protocol" and "MAKE SURE ALL 10 are ... hooked up to the default preset". New piece `memory.fractal` (`loadout/kits/remember/memory/memory.fractal/`): the owner's rulings at three sizes, 80/320/1,280 B (fractal, geometric x4); said again at turns t+1, t+2, t+4, t+8 (harmonic); filed by turn, time, commit, file and kind, found by any (interdimensional); given back whole after a compaction; a correction retires what it replaces. Selftests pass. `sure-quality` now holds lean-long's pieces plus `memory.base, memory.graph, memory.tiers (with memory.indra), memory.clock, memory.decay, memory.changelog, decide.log, compact.probe, memory.fractal` (`MEMORY_SET` in `presetGHM.py`; packet.state was already in). Applied to a scratch repo: exit 0, start text 1,454 B against 1,140 B before. Old default kept as arm `sq-before-memory`; new arm `cx-memory` for compact-exam |

**42 A real test of compaction quality on long sessions, whole text:** `workshop/vaults/wayfinder/first-whole-preset/long-task/compact-exam.toml`: five rulings and a correction said only in chat, big reads to fill the context, then late questions graded by code. Run 09:38 void (no `build = true`). Run 10:10 stopped (the copy kept its remote; repairs). **Round 1** (10:55, sheet 6145adc2e65d): every arm 7/7 late questions RIGHT, but 0 compactions in every arm, so it says nothing about compaction: the cx arms' window 80,000 is under Claude Code's minimum of 100,000 and was ignored (sessions peaked at 176,414 tokens); read-maestro was NO KEY. Fixed: benchGHM's preflight now refuses a window under 100,000 (selftest proven to fail without it). **Round 2** (12:19, Max: "use 300,000 on the test"): arms `cx-ceiling` (sure-quality, automatic compaction off), `cx-memory` (today's sure-quality, 300,000), `cx-keep` and `cx-plain` (300,000, with and without the compact hooks); four more reads (about
150,000 tokens) so every arm passes where 300,000 compacts. A row with 0 compactions in a compacting arm is void. Rule 2: five runs an arm before a verdict **Round 2 result** (sheet before fill): void again, 0 compactions in every arm. The three 300,000 arms peaked at 190,000 to 251,000 tokens: on some files they counted lines with a shell command instead of reading. cx-ceiling peaked at 480,000 and missed 4 turns, all from cache.handoff: past 290,000 it held each stop for a note the headless session had no permission to write, and the session answered about the note. Fixed for round 3: the hook stands down for a session whose note write is refused for permission (selftest fails without it), and the sheet's reading turns became `fill` turns that paste 955,626 bytes (about 400,000 tokens) into the questions themselves (benchGHM `exam_fill`, at most 120,000 bytes a question, checked before any session). **Rounds 3 to 7** (sheet 6ce4f28a5b85, 2026-12-02, 20 graded turns a run, 7 of them
late questions after the fill): `cx-memory`, `cx-keep` and `cx-plain` each ran 5 times, each run compacted exactly once (at fill-6, peak 298,000 to 308,000 tokens), and every run got 7/7 late questions RIGHT and 20/20 checks: 35/35 late answers per arm after compaction. The ceiling (no compaction, peak about 441,000 tokens) got 5/7 in round 3, both misses on turns the cache.handoff hold took over, not lost memory; rounds 4 to 7 ran it without cache.handoff (`cx-ceiling~cache.handoff`) and got 7/7 and 20/20 in all 4 runs. Verdict: on this exam, one compaction at 300,000 lost nothing measurable, with or without the compact hooks. Limit: every arm scored at the top, so the exam cannot rank the arms; a harder sheet (more rulings, several compactions a run, rulings that conflict across the fill) is the next step before claiming compaction is free in real sessions. Worker restarts killed the runner several times; each lost run wrote no rows and was rerun whole. **Next (2026-12-03):**
`long-task/compact-exam-hard.toml` (8 rulings, 18 fills of 1,544,143 bytes so a 300,000 window should compact twice, two budget corrections, a lifted ruling replaced by its opposite, a reviewer split by kind of change, 13 late questions). Every fill and key checked without a session. Run with `seriesGHM.py` (its header has the command); not run yet: held until the plan window resets **Hard exam result (2026-12-04, `compact-exam-hard.toml`, 5 runs an arm, graded by `seriesGHM.py --grade`):** every compacting run compacted 3 times. `cx-ceiling~cache.handoff` (no compaction) 65/65 and `cx-plain` (Claude Code's own summary) 65/65; `cx-memory` (sure-quality) 60/65 and `cx-keep` (compact.base + compact.indra) 60/65, each missing `late-budget-first` x2, `late-budget-middle` x2 and `late-own-answer` x1: a value corrected twice lost its older values in 2 runs of 5. Verdict: the compact hooks cost quality here; plain compaction did not. Cause found: compact.indra's form kept `value; was OLD`,
one older value; fixed to keep every earlier value (commit `compact.indra: keep every earlier value`). NOT YET PROVEN: the rerun of cx-keep and cx-memory with the fix (`seriesGHM.py ... --arm cx-keep --arm cx-memory --since 2026-12-05T07:16`) was refused by --plan-stop at 97% of the 7-day plan; run it after the reset. If the fix does not reach 65/65, the next candidate is leaving compact.base and compact.indra out of sure-quality.

# Part 2: quality waves, the opposite of the 40 (spend usage to buy quality)

Max, 2026-11-30: "build the opposite of the 40 ... Do this literally and do this in 4 different ways 4 different
times from 2 different views". Read as: 40 ways to spend usage to buy quality; 4 kinds (checking, context,
thinking, memory); built in 4 rounds; each idea seen from 2 views, Max's (what he gets) and the session's (what it
does). Accepted by Max ("well done, proceed").

Mapped 2026-11-30 by a read-only helper against `sure-quality`'s pieces (deny.base, tools.lean, tools.core,
rtk.base, plugins.lean, graphify.base, graphify.nomcp, fractal.base, fractal.rules, trim.pointer, packet.state,
compact.window, cache.keep, compact.base, compact.indra, subagents.base, subagents.lean, run.lean, plus MEMORY_SET).
Finding: most ideas already exist as a piece somewhere in `loadout/kits` or `loadout/checks`, but almost none are
in the default. "Text" means the preset's workflow lines say it; text alone is not enforced.

Status words as in Part 1, plus IN DEFAULT (the piece is in `sure-quality`), EXISTS (a piece exists, not in the
default), NONE (nothing exists yet).

## Kind A: checking (round 1)

| # | Idea | Max gets | Session does | Exists | Status |
|---|---|---|---|---|---|
| Q1 | Tests after every edit | fewer broken changes | runs the tests of what changed | `test/lift/lift.changed`; `checks/gate/gate.base` (at end) | IN DEFAULT (2026-11-30: lift.changed) |
| Q2 | Independent review of each diff | a second pair of eyes | a fresh helper reads only the diff | NONE | BUILT, IN DEFAULT (2026-11-30: new `checks/review/review.diff`, Stop hook, 20+ lines unreviewed: sent back once to have a fresh helper review the diff; selftest REVIEW.DIFF OK) |
| Q3 | Re-read the edited region | edits that match intent | reads back the lines it changed | NONE | SKIPPED: the Edit tool already refuses a wrong match, and review.diff reads the change back |
| Q4 | Run tests twice | flaky results caught | runs N times, compares | `test/twice/twice.diff` | IN DEFAULT via deep.check (2026-11-30, Max: "build something that run those tools") |
| Q5 | Adversarial tests | edge cases covered | writes tests meant to break the change | NONE | PARTLY BY deep.check (mutate.flip finds logic no test checks) |
| Q6 | Claim checker at reply end | no false "tests pass" | Stop hook sends back an unproven claim | `checks/claims/claims.tests`, `claims.files` | IN DEFAULT (2026-11-30: claims.tests, claims.files) |
| Q7 | Two models agree | fewer one-model blind spots | a second model answers the same check | NONE | PARTLY BY review.diff (the review helper, apex-reader, runs on haiku: a second model) |
| Q8 | Property-based tests | whole input ranges checked | generated inputs | NONE | NOT STARTED |
| Q9 | Mutation tests | tests that really catch bugs | flips operators, reports misses | `test/mutate/mutate.flip` | IN DEFAULT via deep.check: new `kits/test/deep/deep.check`, Stop hook: tests of changed .py files run twice (twice.diff) and against up to 20 flipped operators (mutate.flip); findings send the session back once. Selftest DEEP.CHECK OK; live run in a scratch repo named an untested `>` and restored the file |
| Q10 | Failing test before the fix | proof the fix fixes | names and runs the falsifying test first | `test/lift/lift.decider` | IN DEFAULT (2026-11-30: lift.decider) |

## Kind B: context (round 2)

| # | Idea | Max gets | Session does | Exists | Status |
|---|---|---|---|---|---|
| Q11 | Whole file before editing | no edits blind to the rest | reads the file in full | NONE (opposite: `reads.outline`) | SKIPPED: whole reads of big files crowd the context; tests.near and the cards give the neighbourhood |
| Q12 | No compaction | nothing forgotten mid-task | window 300,000 | `compact.window` | IN DEFAULT (idea 41) |
| Q13 | Map at start | knows what exists | graphify map in start text | `graphify.base+map` | EXISTS (left out on purpose, idea 22 bench) |
| Q14 | Callers before an edit | no broken callers | reads who imports the file | `fractal.base` ties (partial); `gravity.fanin` | IN DEFAULT (partial) |
| Q15 | 1 h prompt cache | context kept between pauses | `promptCacheTtl: 1h` | `cache.keep` | IN DEFAULT |
| Q16 | Blame of the changed lines | knows why lines are there | commit that last wrote each line | `guide/guide.whyline`, `guide.why` | IN DEFAULT (2026-11-30: guide.whyline, on demand) |
| Q17 | Past decisions per file | old rulings respected | notes tied to the file shown on touch | `memory.graph` (partial) | IN DEFAULT (partial, via MEMORY_SET) |
| Q18 | Error atlas | a fixed error stays fixed | known fix shown with the error | `memory/memory.errors` | IN DEFAULT (2026-11-30: memory.errors) |
| Q19 | A file's tests shown with it | edits keep tests in mind | names the tests of a file read | NONE | BUILT, IN DEFAULT (2026-11-30: new `kits/test/tests/tests.near`, PostToolUse on Read; selftest TESTS.NEAR OK) |
| Q20 | Research helper before a plan | plans built on facts | a reader maps the ground first | NONE | NOT STARTED |

## Kind C: thinking (round 3)

| # | Idea | Max gets | Session does | Exists | Status |
|---|---|---|---|---|---|
| Q21 | Higher effort | deeper answers | effort setting up | settings | NOT STARTED (check what the default sets) |
| Q22 | Plan before multi-file work | fewer half-done changes | writes a plan first | NONE | NOT STARTED |
| Q23 | Acceptance criteria first | "done" means done | states the check before coding | `test/lift/lift.decider` | IN DEFAULT (as Q10) |
| Q24 | Compare 2-3 approaches | the better way picked | weighs options before choosing | NONE | NOT STARTED |
| Q25 | Pre-mortem | risks seen early | asks "how would this fail?" | NONE | NOT STARTED |
| Q26 | Explain before commit | commits that match the work | states what and why before commit | NONE | NOT STARTED |
| Q27 | Bounded clarifying questions | right task done | asks only real choices | text (Max's rule) | ALREADY (habit) |
| Q28 | Rejected-ideas log | dead ends not retried | `dead:` lines kept | `compact/compact.rejected`; preset text line 9 | IN DEFAULT (2026-11-30: compact.rejected) |
| Q29 | Checklist before ending | nothing asked is missed | checks each asked item | preset text line 8 | TEXT ONLY |
| Q30 | Final reply vs every asked item | complete answers | matches reply to the ask | preset text line 8 | TEXT ONLY |

## Kind D: memory (round 4)

| # | Idea | Max gets | Session does | Exists | Status |
|---|---|---|---|---|---|
| Q31 | Handoff at session end | next session starts informed | writes a handoff before cache loss | `cache/cache.handoff`, `shutdown/shutdown.stub` | IN DEFAULT (2026-11-30: cache.handoff) |
| Q32 | State packet | resumes from facts, not a summary | packet by code at start | `packet.state` | IN DEFAULT |
| Q33 | Rulings to long-term notes | rulings outlive the session | promotes rulings to notes | `memory.base` (partial) | IN DEFAULT (partial) |
| Q34 | Recipes | solved tasks reused | recipe left per solved task | `memory/memory.recipes`, `recipe/recipe.bash` | IN DEFAULT (2026-11-30: memory.recipes) |
| Q35 | Error atlas (as Q18) | | | `memory.errors` | see Q18 |
| Q36 | Spaced repetition of rulings | rulings stay in view | repeats at gaps 1, 2, 4, 8 | `memory.fractal` | IN DEFAULT (idea 43) |
| Q37 | Earlier rulings at start | no re-asking | last decisions shown at start | `decide.log`, `memory.tiers` | IN DEFAULT (via MEMORY_SET) |
| Q38 | Tracker per project | nothing redone | one tracker file per effort | this file | ALREADY (Max: mandatory) |
| Q39 | Flaky-test history | known flakes named | keeps failures across runs | `tests/tests.lastfail` (last run only) | IN DEFAULT, partial (2026-11-30: tests.lastfail; deep.check names unsteady tests) |
| Q40 | Scheduled bench of the default | regressions caught | runs the bench on a schedule | `benchGHM.py` (not scheduled) | NONE |

Built 2026-11-30 (Max: "build the list that is worth building"; "build something that run those tools"). In
`sure-quality` now, after MEMORY_SET: CHECK_SET in `presetGHM.py` = claims.tests, claims.files, review.diff,
lift.changed, lift.decider, tests.lastfail, memory.errors, compact.rejected, memory.recipes, cache.handoff,
guide.whyline, tests.near, deep.check. Applied to a scratch repo: exit 0, doctor `ALIVE: 0 faults`, Stop hooks 10.
Still open: Q8 (property tests need a library the repo does not carry), Q20-Q26 (ways of thinking; text, not
pieces), Q21 (effort), Q29-Q30 (preset text line 8), Q40 (a scheduled bench: a recurring paid run on Max's account).

## Found while building: the harness, as it really is (2026-11-30)

Measured with `workshop/bench/trialGHM.py --probe` (a logging hook on every event, two real sessions) and
`--trial` (a real build session on the default):

1. With `--no-session-persistence`, hooks are handed a `transcript_path` where no file exists. Every bench run made
   that way had the 24 pieces that read the transcript silently off. Fixed: `benchGHM.forget_session` (runs are
   persisted while they run, the file deleted after); new rows carry `hooks_see_transcript`.
2. Even in a persisted session, the transcript file does not exist yet at SessionStart or at the first prompt; it
   appears once the first tool runs. A hook at those two moments must not count on it.
3. Sessions write code with the shell (`cat >> file <<EOF`), not only with Edit/Write: both live runs did. Every hook
   that counted edits by tool name missed them. Fixed: `hookkit.writes()` (the layout guard's parser, cut down),
   used by claims.tests, review.diff, packet.state, cache.handoff, memory.recipes, lift.decider.
4. A session's new test file is not committed when its Stop hooks run. tests.near read tracked files only, so
   deep.check called tested logic untested and the session copied its tests into an old file to satisfy it.
   Fixed: untracked, not-ignored test files count.
5. A selftest whose sandbox commit is dated "now" can collide with its own fixture: watch.rhythm failed on Monday
   at 09:02 UTC. A refused commit then broke a chained job (merge, push, compaction test), which ran on anyway.
   Fixed the test; chained jobs now stop at the first failure.
6. An exam copy made from the main checkout kept the real repo's remote and upstream, so the bench's own commits
   ("the copy", "the preset") read as 2 unpushed commits, and gate.base ran its whole list (every selftest, about
   2 minutes) at every stop of every session in every arm that holds it. A passing gate says nothing to the session,
   so most rows only carry the extra wall time; a failing one sends the session to fix it. Every exam row made from
   the main checkout before this fix includes those gate runs in its seconds. Fixed: the copy's remotes are removed
   (`remotes_selftest`, which fails on the old code).
7. That gate failed in the copy, and only there: the exam hides folders, which moved index.defs' ranking (`kit()`
   overtook `merge()` in `settings_merge.py`), and its selftest asked for `merge` alone. The compaction exam's first
   turn ("reply: ready") became 9 minutes of repairs. Fixed the selftest (the pair, not one name), and the bench now
   runs each arm's gate once on a throwaway copy before any session (`preflight`, exit 2 and no session when it
   fails; `--no-preflight` skips it).
8. A stopped bench left its `claude` session running in the throwaway copy (24 minutes, commit gate and all, ppid 1).
   Fixed: every `claude` the bench starts gets the kernel's parent-death signal (`CHILD`; `child_selftest` checks it
   both ways: dies with it, outlives it without).
9. Archived `brain/atlas/build.py` looked for its helper library only at `C:\Autotrade\skill-library`, so its test
   failed everywhere else, and lift.changed ran it for any session touching nearby files. Fixed: the archived copy
   beside it when that folder is not there.

## Protocol: proving a piece works (from this session's work)

A piece is proven, not assumed, in this order. Each step has caught something the step before it passed.

1. **Selftest**: `python <piece script> --selftest` prints `<NAME> OK`. Cases include the edge a reviewer would try.
2. **Scratch apply**: apply the preset that holds it to a throwaway repo (`presetGHM.py apply <preset> <dir>`);
   exit 0 and `doctorGHM.py <dir>` says `ALIVE: 0 faults` (caught: tools installed that nothing runs).
3. **Live trial**: `python workshop/bench/trialGHM.py --trial <preset>`: one real session; read which hooks spoke,
   whether files were written with the shell, whether the tests pass after (caught: shell writes unseen; new test
   files unseen).
4. **Probe** when a hook depends on what Claude Code hands it: `trialGHM.py --probe` (caught: no transcript file
   without persistence, and none at SessionStart).
5. **Exam preflight** before a paid exam: the bench runs the arm's commit gate on a copy made as the exam makes it
   (caught: a check that failed only in the exam's copy; a copy whose remote made every stop run the gate).
6. **Independent review** of the diff by a fresh read-only helper, given the code and the ask, not my conclusions
   (caught: unbounded run time, a hang, a file that could be left modified, regex misses).
7. **Gate**: the commit gate's checks (no duplicate bodies, no island code, every selftest) before it lands.

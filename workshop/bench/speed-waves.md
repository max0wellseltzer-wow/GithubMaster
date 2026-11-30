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
| 22 | One index tool (fractal or graphify) | ALREADY | `sure-quality` (the default) already leaves out graphify's map at start ("cards do it") and graphify's MCP server. Contest leads: `fractal.rules` -$0.044 a run; `race-map` among the two dearest runs ($0.744). Bench 2026-11-30 (race-map, race-cards, sure-quality on wide-exam, 3 runs each): result pending |
| 23 | Trim CLAUDE.md files and skill list | ALREADY | 2026-11-30: no CLAUDE.md loads (only copies in `workshop/archived/`); skill listing capped at `skillListingBudgetFraction: 0.001` |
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
| 41 | Lower `autoCompactWindow` (now 300000) | NO | Max, 2026-11-30: "compaction is not worth the quality trade off"; maximum quality first. Reopen only if idea 42 shows a compaction that keeps quality. Contest lead for the record: `race-early` (70%) $0.270 against `lean-long` $0.299, on a two-minute task |
| 42 | A real test of compaction quality on long sessions | BUILT, NOT RUN | `workshop/vaults/wayfinder/first-whole-preset/long-task/compact-exam.toml`: five rulings and a correction said only in chat, big reads to fill the context, then late questions graded by code. Arms `sure-quality` (window 300,000: the ceiling), `cx-keep` and `cx-plain` (window 80,000, with and without the compact hooks; `loadout/presets/experiments/cx/`). All 14 keys run (2026-11-30). Found and fixed before any run: an answer written `7,610` graded WRONG (the grader takes the first digits), so the questions ask for digits with no commas. Paid runs wait for Max's OK |
| 43 | Fractal memory protocol, and every memory piece in the default | BUILT, TESTS QUEUED | Max, 2026-11-30: "give claude a functional geometric-harmonic-fractal-interdimensional memory protocol" and "MAKE SURE ALL 10 are ... hooked up to the default preset". New piece `memory.fractal` (`loadout/kits/remember/memory/memory.fractal/`): the owner's rulings at three sizes, 80/320/1,280 B (fractal, geometric x4); said again at turns t+1, t+2, t+4, t+8 (harmonic); filed by turn, time, commit, file and kind, found by any (interdimensional); given back whole after a compaction; a correction retires what it replaces. Selftests pass. `sure-quality` now holds lean-long's pieces plus `memory.base, memory.graph, memory.tiers (with memory.indra), memory.clock, memory.decay, memory.changelog, decide.log, compact.probe, memory.fractal` (`MEMORY_SET` in `presetGHM.py`; packet.state was already in). Applied to a scratch repo: exit 0, start text 1,454 B against 1,140 B before. Old default kept as arm `sq-before-memory`; new arm `cx-memory` for compact-exam |

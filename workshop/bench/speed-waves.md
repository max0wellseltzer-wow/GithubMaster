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
| 12 | Graph rebuild on demand only | NOT STARTED | graph_fresh took 0.10 s here |
| 13 | Shrink the graph map | SKIPPED | The map refills to its CAP (16,000 B), so trimming saves 0; only a lower CAP saves, and that loses files listed. Max set 16k on 2026-11-19. Measured 2026-11-18: the map was about 0.23% of cost. Bytes: names 11,079, purposes 2,721, repeated folder lines 356 |
| 14 | Remove overlapping rules (caveman, Concise, preset) | NOT STARTED | |
| 15 | One script for all hooks | NOT STARTED | low value: all but the doctor are under 0.3 s |
| 16 | Cache the doctor's result per commit | NOT STARTED | low priority: saves time, not tokens |
| 17 | Fix preset mismatch | DONE | 2026-11-30: setup had run on commit 1f641222 (preset.txt `lean-talk`), then the session moved to f97bc045 (`sure-quality`). Re-ran `loadout/cloudGHM.py`: all steps ok, receipt `sure-quality`, doctor `ALIVE: 0 faults` |
| 18 | RTK only on big outputs | NOT STARTED | lead (same contest note): `race-rtk` was the dearest single run ($0.764); its range was not separated from zero |
| 19 | Shorter per-prompt reminder | NOT STARTED | |
| 20 | Lazy card index | NOT STARTED | fractal hook is 2,213 B |

## Wave 3: tools and context

| # | Idea | Status | Checked / measured, why |
|---|---|---|---|
| 21 | Turn off unused MCP servers | ALREADY | 2026-11-30: `.mcp.json` is empty; the repo adds only graphify (connected). `ENABLE_TOOL_SEARCH=true`, so MCP tools load only by name until used. The other servers (github, Claude_Docs, claude-code-remote) come from claude.ai, not the repo; Claude_Docs' instructions (about 1.3 KB) ride in every request. Max found no off switch for it in claude.ai connector settings (2026-11-30); it may be a built-in feature, not a connector he added (not checked) |
| 22 | One index tool (fractal or graphify) | MAX'S CALL | 2026-11-30, from `workshop/vaults/wayfinder/first-whole-preset/17-the-contest.md` (82 bench runs, a two-minute task): `fractal.rules` saves (-$0.044 a run, 90% range -0.067 to -0.004); `race-map` (graphify map at start) was one of the two dearest single runs ($0.744). Lead only: not measured on long work or on quality. Dropping the map would undo Max's 16k choice, so nothing changed |
| 23 | Trim CLAUDE.md files and skill list | NOT STARTED | |
| 24 | Shorter skill descriptions | NOT STARTED | |
| 25 | Remove unused agent types | NOT STARTED | |
| 26 | Helpers on a cheap model | ALREADY | 2026-11-30: readers haiku, workers sonnet (`.claude/agents/*.md`); `CLAUDE_CODE_SUBAGENT_MODEL=haiku`, effort medium |
| 27 | Stable text first, for the prompt cache | NOT STARTED | |
| 28 | Rarely used docs out of auto-loaded paths | NOT STARTED | |
| 29 | Fewer auto-loaded plugins | NOT STARTED | on: tokeneconomizer, token-optimizer |
| 30 | One output style | NOT STARTED | |

## Wave 4: environment and cloud

| # | Idea | Status | Checked / measured, why |
|---|---|---|---|
| 31 | Setup script installs dependencies | ALREADY | the environment runs `loadout/cloudGHM.py` |
| 32 | Pre-build the graph in CI | NOT STARTED | |
| 33 | Shallower clone | NOT STARTED | |
| 34 | Large files out of the clone | NOT STARTED | |
| 35 | Fractal index built in CI | NOT STARTED | |
| 36 | `/fast` when speed matters | SKIPPED | costs more; savings are the goal |
| 37 | Cheaper main model | MAX'S CALL | the main session runs Opus. Pick: Sonnet for routine work, Opus for hard work; choose at session start (preset step 5: no switch mid-task) |
| 38 | Bench: time and tokens per session | NOT STARTED | |
| 39 | Undo a wave that hurts quality | NOT STARTED | applies to every change |
| 40 | Monthly check for unused pieces | NOT STARTED | |

## Found on the way

| # | Idea | Status | Checked / measured, why |
|---|---|---|---|
| 41 | Lower `autoCompactWindow` (now 300000) | NOT STARTED | each request rereads the context up to this size; lower saves, but sessions forget more |

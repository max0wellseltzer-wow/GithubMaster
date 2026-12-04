# Ground note: limit-kits (loadout/kits/limit)

Reader: ground-limit-kits. Scope: every piece under <repo>/loadout/kits/limit/ (breath, budget, cache, deny, dry, goal, plugins, run, scope, skills, slow, subagents, timebox, tools, wip): 15 groups, 79 files, about 440 KB. Read by module docstrings (all .py), the small installers, grep for constants, and the Claude Code docs mirror. Nothing was run, installed, committed or benched.

R = <repo>/loadout/kits/limit   D = <mirror>/cc (docs mirror, read only)

"Measured" numbers are the kit's own docstring claims, mostly one-session or small-n runs by Max's bench. They are repeated as claimed, with the source line.

## What exists

Event = the Claude Code hook or setting the piece uses. "start" = paid in every session's first request.

| name | model work it replaces or avoids | event / command it runs on | mechanism (one line) | measured effect + source | evidence |
|---|---|---|---|---|---|
| deny.tools | start schema cost of tools a repo never calls | settings permissions.deny + env, at install | denies fixed UNUSED list; env ENABLE_TOOL_SEARCH=true; setdefault skillListingBudgetFraction 0.03 | start 21,895 vs 43,432 tokens, sonnet, one turn each, with vs without Max's user deny list | R/deny/deny.tools/install.py:7 (numbers); :25-28,34,37-38 (code) |
| deny.base | risky actions: commit, push, plugin install | permissions deny + ask rules | ask on every git commit, git push, claude plugin | not a cost piece | R/deny/deny.base/install.py:1-7 |
| tools.noskill | skill listing + Skill tool schema in every start | settings permissions.deny ["Skill"] | Skill tool gone; listing leaves every start; typed /name still expands | haiku, 3 runs medians: 36,868 as is; 20,218 with skillListingBudgetFraction 0 (-45%); 16,865 with Skill denied (-54%); slash commands 113 -> 49 under fraction 0 | R/tools/tools.noskill/install.py:7-10; :23 |
| tools.core | every built-in tool except a KEEP set | settings deny (all known minus KEEP) | KEEP = Bash, PowerShell, Read, Edit, Write, Glob, Grep, ToolSearch, Task, Agent, TaskStop, ... | "say hi" start 39,537 -> 6,485 tokens; per kept tool per turn: Workflow 8.4k, Skill 8.3k, Monitor 2.9k, SendMessage 2.0k; 6-step sonnet 528k -> 174k tokens without Agent; --no-agents recall -55% (-44% without) | R/tools/tools.core/install.py:10,11,14-15,22,35 |
| tools.lean | built-in tool definitions in every request | settings deny (16 named tools); ToolSearch never denied | removes named tools, keeps rest; NEVER set | 30 tools / 32,998 tokens -> 15 tools / 16,027 (headless haiku, probed 2026-11-23); deny ToolSearch too: start 58,533 | R/tools/tools.lean/install.py:10,13-14,46 |
| tools.unused | tools offered at start and never called in this repo | settings deny, list from transcripts | offered in last WINDOW=20 sessions, minus called, minus NEVER/KEEP | empty folder haiku start 39,782 -> 18,472 tokens with 42 rules (-21,310, 54%); recheck 39,791 -> 18,485 with 41 | R/tools/tools.unused/install.py:27-30; :49 |
| tools.connectors | claude.ai and MCP servers a repo never calls | settings deniedMcpServers, disableClaudeAiConnectors | deny by server name, or all claude.ai connectors | not measured (selftest only; install.py:47 says so) | R/tools/tools.connectors/install.py:47 |
| budget.lean | Skill, Workflow, ListAgents etc. in interactive sessions; effort high by default | settings deny (5 tools) + env CLAUDE_CODE_EFFORT_LEVEL=low + .claude/rules/lean.md | deny + effort low + one rule file loaded at each start | stack in claude -p: -72% on a 7-turn session; its docstring says Skill-deny is "~7k tokens" (conflicts with tools.noskill's ~20k) | R/budget/budget.lean/install.py:7,8-9,14,28-29,36-40 |
| budget.lean/lean_p.py | a headless run's start and effort | claude -p wrapper (not a hook) | --tools Bash,Read,Grep,Glob; --disable-slash-commands; --effort low; env CLAUDE_CODE_DISABLE_THINKING=1; CLAUDE_CODE_PROMPT_CACHE_TTL=5m; lean rule appended | 7-question lookup $0.00456 -> $0.00088 (-81%); 7-turn -77%; hard parser task (71 hidden tests), bare $0.0245 -> -56%, all arms passed | R/budget/budget.lean/lean_p.py:9,10,15-16,32,40 |
| run.lean | a one-line batch or bench question pays a full start | .claude/bin/leanp.py wrapper (not a hook) | headless claude, deny FLOOR list (git push, rm -rf ...), small tool set; --edit adds Edit; --check resumes once at effort high | flags -81% (19/20 right); no deny rules -81% (25/25); default system prompt kept -77%; Read tools only -68%; skill/slash listing off -45%; no setting sources -35%; sonnet -85% | R/run/run.lean/install.py:10-13; :14 (not measured list); R/run/run.lean/leanp.py:38,51 |
| subagents.lean | a helper's start is mostly its tool list | .claude/agents/lean-reader.md, lean-worker.md (subagent_type) | lean-reader: tools Read,Grep,Glob,Bash; model haiku. lean-worker: + Edit,Write; model sonnet | start 3,881 vs 16,394 tokens; task 5 v 5 median 3,515 vs 22,708 units (-85%); wide reading -45%; a general-purpose "ok" helper started at 54,308 | R/subagents/subagents.lean/install.py:9,12-14; lean-reader.md:4-5; lean-worker.md:4-5 |
| subagents.base | a subagent starts blank (no house rules) | SubagentStart hook | runs the workspace's SessionStart hooks, gives output to subagent; each hook cut at EACH 1,600 bytes, whole at CAP 4,000 | not measured in kit | R/subagents/subagents.base/subagent_start.py:25-26 |
| skills.base | model does not know which skills exist; uses only ones it was told | SessionStart hook, config/skills.txt | prints a finder "lamp" line and named skills' descriptions; CAP 1,500, EACH 120 | lamp line alone: median run -32%, 4 of 5 right, vs nothing, 5 v 5 (wayfinder 22, wave 3) | R/skills/skills.base/install.py:10; R/skills/skills.base/skills_start.py:22,44 |
| skills.lang | languages not listed to a repo | copies 8 skills to .claude/skills | names + descriptions listed at every start (~2,200 bytes for eight); bodies load on use | not measured on the bench | R/skills/skills.lang/install.py:11 |
| skills.forced | a named language is never chosen by Claude | SessionStart hook forced_rules.py | rule text in context at every start, clear, resume, compact; EACH 6,000, CAP 16,000 | not measured on bench; sutra ~3,600 bytes, longrun ~14,900 cut to 6,000 | R/skills/skills.forced/forced_rules.py:21-22; install.py:7,12 |
| skills.harness | a harness costs every session | rule .claude/rules/harness-*.md with paths: frontmatter, or a skill | rule loads only on matched paths; skill form lists name + when line | selftest only; load-on-match NOT measured | R/skills/skills.harness/install.py:30 |
| skills.shelf | skills listed and never used | settings skillOverrides "user-invocable-only" | hides listed skills from Claude, keeps /name; WINDOW 20; HIDE constant | 42 skills: 39,298 -> 38,168 tokens (-1,130, 2.9%), one arm, about 2 digits | R/skills/skills.shelf/install.py:19-20; :41-42 |
| skills.skeleton | long built-in coding instructions in every request | output style Skeleton + keep-coding-instructions false | drops the SWE section; five short rules in | list cost -22% (turns 3.6 -> 2.5), 15/15 right both ways; prefix 19,806 -> 19,535 tokens | R/skills/skills.skeleton/install.py:6-7; :11-13 |
| skills.cap | a long skill body read whole on use | size check (optional gate line) | flags bodies over CAP 8,192 bytes, or tool names of one program | longrun body 14,590 bytes, 6,398 over (cloud, 2026-11-24) | R/skills/skills.cap/install.py:16; R/skills/skills.cap/skill_cap.py:28 |
| budget.cap | runaway spend in one session | Stop hook budget_cap.py | spend = larger of bill.py over transcript and cost-state totalCostUSD; compares with GHM_CAP_USD; tells the OWNER once | 0.06 s per run (1.5 MB transcript); spoke at the first Stop past the limit in 4 of 4 replays | R/budget/budget.cap/install.py:7-8,17,23-25,61; R/budget/budget.cap/budget_cap.py:10,101 |
| budget.meter | a long conversation's next-turn price is invisible | UserPromptSubmit + Stop hook budget_meter.py | writes .claude/state/price.json (~250 B); prints ~310-byte line only over GHM_PRICE_THRESHOLD 150,000 tokens | quality floor NOT met: 53 of 381 next requests broke it, worst 2.92x | R/budget/budget.meter/install.py:8-13,20-21; R/budget/budget.meter/budget_meter.py:6 |
| budget.fresh | a long session costs more than a fresh one with a handoff | Stop hook fresh_start.py; systemMessage to the OWNER | ski rental: keep going until extra rent reaches one fresh start; GHM_FRESH_HANDOFF 3,000, GHM_FRESH_REREAD 15,000 | 144-turn session -17% at 5-min cache, -7% at 1-hour cache; with 46k smaller start -20%; replay, re-priced by a skeptic | R/budget/budget.fresh/install.py:11-12; R/budget/budget.fresh/fresh_start.py:11-12,79,102 |
| budget.price | a task's cost before it starts | UserPromptSubmit price_tag.py | word-match first prompt to earlier sessions (MATCH 0.5); speaks once if >= 3 matches and median >= GHM_PRICE_TAG (3M) | not measured as effect | R/budget/budget.price/price_tag.py:37,39; docstring 7-14 |
| budget.window | the 5-hour subscription window is near its largest | UserPromptSubmit usage_window.py | walks windows over ~/.claude/projects for DAYS 7; speaks at SHARE 0.8 | not measured | R/budget/budget.window/usage_window.py:31-32 |
| budget.bill, budget.dead, budget.count | accounting after the fact; a real token count | by hand, not hooks | bill.py: tokens by kind, cache breaks (BREAK_SHARE 0.50, BREAK_FLOOR 2,000), $ per model; dead_weight.py: bytes x turns of unnamed reads; budget_count.py: count_tokens API, kept by SHA-256 | not a session effect | R/budget/budget.bill/bill.py:36-37; R/budget/budget.count/budget_count.py docstring |
| budget.startgate | a preset's start bytes over its budget | commit gate (not a hook) | exit 1 when start_bytes exceeded | not measured | R/budget/budget.startgate/startgate.py:1-8 |
| cache.handoff | cache lost while idle; compaction at size | Stop hook (size check) + async Stop hook (--wait) | SIZE 290,000 now, or idle WAIT 3,000 s (50 min) over FLOOR 100,000 tokens: asks the session to write a handoff | 294 returns after an hour wrote 91,760,705 tokens again; handoff + fresh session prices at 25.0%; idle compaction 23.1% (simulated) | R/cache/cache.handoff/idle_handoff.py:13-15; :55-57; R/cache/cache.handoff/install.py:36 |
| cache.keep | warm cache thrown away by a model switch | PreModelSwitch hook cache_keep.py | answers ask when cache warm and context >= FLOOR 20,000 | not measured | R/cache/cache.keep/cache_keep.py:18; doc: D changelog PreModelSwitch line |
| cache.price | surprise cost of /compact, /model, /mcp | UserPromptSubmit | one line with $ to rebuild a cold cache, from price.json | not measured | R/cache/cache.price/cache_price.py:1-8 |
| cache.freeze | edits to files that form the cached prefix | PreToolUse Edit, Write, Bash | asks once per file per session | not measured | R/cache/cache.freeze/install.py:9 (one Python start per tool call) |
| cache.startfile | edits to files read at start | PreToolUse Edit, Write, Bash | warns once per file with price | not measured | R/cache/cache.startfile/cache_startfile.py:1-8 |
| cache.lint | start text that changes between starts | command; optional gate | runs SessionStart hooks twice, compares bytes | not measured as cost | R/cache/cache.lint/install.py:14 |
| cache.tail | changing text put with the prompt (not in start) | UserPromptSubmit cache_tail.py | pieces drop text in cache-tail/NAME.json; CAP = 1,500 tokens at 4 bytes per token (estimate) | not measured | R/cache/cache.tail/cache_tail.py:27 |
| cache.headless | per-machine prompt sections in claude -p | wrapper headless.py adds --exclude-dynamic-system-prompt-sections when claude --help lists it | the flag moves dynamic sections out of the system prompt | "1,234 fewer tokens a call, a probe on the PC" (card 016); install.py says its own measure is not measured | R/cache/cache.headless/headless.py:6,9; doc: D changelog flag line |
| cache.probe | cold start per session | command only | share of request 1 read from cache, per transcript | 47.0% of tokens read over 29 starts; six sessions in six new folders each read 84.3% (29,225 tokens) | R/cache/cache.probe/install.py:19,23 |
| timebox.minutes | a session runs past its planned time | UserPromptSubmit timebox_minutes.py | timebox: N sets a box; every 5th prompt says minutes left; after time, every prompt says wrap up | not measured | R/timebox/timebox.minutes/timebox_minutes.py:6-7 |
| breath.commit | work left uncommitted | Stop hook breath_commit.py | 8 turns (TURNS = 8) with uncommitted changes and no commit: systemMessage, never blocks | not measured | R/breath/breath.commit/breath_commit.py:21 |
| wip.cap | too many uncommitted files | PreToolUse Write, Edit, MultiEdit | refuses a NEW file while changed+untracked > GHM_WIP (default 12) | not measured | R/wip/wip.cap/wip_cap.py:31 |
| slow.background | a command over 100 s before | PreToolUse, PostToolUse, PostToolUseFailure on Bash | refuses once a slow kind unless run_in_background or a longer timeout | not measured | R/slow/slow.background/slow_background.py:1,10 |
| scope.path | edits outside a path | UserPromptSubmit + PreToolUse Write, Edit, MultiEdit | scope: path limits edits; refused outside | not a cost piece | R/scope/scope.path/scope_path.py:1-4 |
| dry.switch | writes while .claude/dry exists | PreToolUse on editing tools and Bash | refuses writes and write-shell commands | not a cost piece | R/dry/dry.switch/dry_switch.py:1-6 |
| goal.line | goal drifts; goal forgotten after compaction | UserPromptSubmit | goal: line kept in git dir; said once; re-said after compaction | 314 bytes a session vs 2,672 printing on every prompt (hooklab L3, 2026-11-17) | R/goal/goal.line/goal_line.py:9-10 |
| plugins.lean | plugins whose skill lists load in every session | repo settings switch | switches off WEB (or --off ...) for one repo; never the user's settings | not measured in kit | R/plugins/plugins.lean/install.py:6-8 |
| plugins.on | plugin needed in cloud runs but on only in user settings | repo settings switch on | writes the on switch into the repo | a plugin on only in user settings did nothing in cloud bench rows before 2026-11-24 (ticket 20) | R/plugins/plugins.on/install.py:7-9 |
| plugins.drift | an edit to plugin source needs a rebuild | PostToolUse Write, Edit | says which plugin to rebuild, once per plugin per session | not a cost piece | R/plugins/plugins.drift/plugins_drift.py:1-8 |

## Mechanisms worth copying

1. Deny rules for start cuts. A bare tool name in permissions.deny removes the tool definition from the start. Largest single lever in this folder: tools.core 39,537 -> 6,485; tools.unused 39,782 -> 18,472; tools.noskill 36,868 -> 16,865 (R/tools/tools.core/install.py:10; R/tools/tools.unused/install.py:27-28; R/tools/tools.noskill/install.py:7-9). Changing the deny list in the middle of a session breaks the cache: "Tools loaded upfront: adding a definition invalidates the cache, and so does removing one on purpose." (see Doc facts, prompt caching tools).
2. Keep the rule in repo settings and merge, never overwrite. settings_merge.merge(repo, deny=...) and env(repo, ...) add to the repo's own lists; a repo's own value is kept by setdefault (R/deny/deny.tools/install.py:37-38; R/budget/budget.lean/install.py:36-37; R/skills/skills.skeleton/install.py:46-52 test).
3. Read-only helper types with a small tool list: .md frontmatter with tools: and model: (R/subagents/subagents.lean/lean-reader.md:4-5). Start 3,881 vs 16,394 tokens (R/subagents/subagents.lean/install.py:13). The win is the tool list, not the prompt, so it applies to any helper that only reads.
4. Headless wrapper stack (R/budget/budget.lean/lean_p.py:32,40): --tools Bash,Read,Grep,Glob; --disable-slash-commands; --effort low; CLAUDE_CODE_DISABLE_THINKING=1; CLAUDE_CODE_PROMPT_CACHE_TTL=5m. -81% on known-answer lookups (lean_p.py:9), -77% on a 7-turn session (:10).
5. Effort precedence: CLAUDE_CODE_EFFORT_LEVEL=low is written to every interactive repo by budget.lean (R/budget/budget.lean/install.py:29). Docs say it overrides /effort (Doc facts, env-vars effort), so a user cannot undo it in session.
6. Skill listing arithmetic for the lace: the default listing budget is 1% of the context window; over it, descriptions go least-used first; per-entry text capped at 1,536 characters (Doc facts, settings-reference default; skills.md listing). settings-reference.md:2636-2646 gives skillListingMaxDescChars.
7. Hide without deleting: skillOverrides "user-invocable-only" keeps /name working; the docs list it as one of four values (Doc facts, skillOverrides). Measured saving is small (R/skills/skills.shelf/install.py:19-20), so it is not a substitute for Skill-deny.
8. Nudges that say it once with a state file in the git folder: timebox (every 5th prompt, timebox_minutes.py:7); budget.cap writes the session id so it never says it twice (budget_cap.py:10); goal.line says the goal once and again after compaction (goal_line.py:9-10). Only goal.line has a byte figure (314 vs 2,672).
9. Price line only over a threshold: budget.meter prints ~310 bytes of text per prompt only over 150,000 tokens (R/budget/budget.meter/install.py:11-13), and keeps a ~250-byte state file. Latest request's usage in the last 400,000 bytes of the transcript (R/budget/budget.meter/budget_meter.py:6).
10. Start ceilings enforced in code: skills_start CAP 1,500, EACH 120 (R/skills/skills.base/skills_start.py:22); subagent_start CAP 4,000, EACH 1,600 (R/subagents/subagents.base/subagent_start.py:25-26); forced_rules EACH 6,000, CAP 16,000 (R/skills/skills.forced/forced_rules.py:21-22); skill body 8,192 bytes (R/skills/skills.cap/skill_cap.py:28); cache_tail 1,500 tokens (R/cache/cache.tail/cache_tail.py:27).
11. Cache-aware timing: the handoff timer is a Stop hook plus an async hook (R/cache/cache.handoff/install.py:36), waits 3,000 s because a prompt cache lives about an hour (R/cache/cache.handoff/idle_handoff.py:10-11, 55). Without it: 91,760,705 tokens re-written over 294 returns (idle_handoff.py:13-14).
12. Owner-only nudges cost zero model tokens and also have zero model effect: the line is a systemMessage, which the docstrings say is shown to the owner (R/budget/budget.cap/budget_cap.py:10, :101; R/budget/budget.fresh/fresh_start.py:12, :102). Use this only when the owner is the one who must act.

## Limits and traps

- Conflict, deny.tools: its docstring says it "caps the skill listing at 3% of the context" (R/deny/deny.tools/install.py:11). Its code sets skillListingBudgetFraction 0.03 (:28) only where unset. The docs default is 1% (Doc facts, settings default), so 0.03 RAISES the listing budget to three times the default. Treat the docstring as wrong and the setting as a cost increase.
- Conflict, what Skill-deny removes: tools.noskill measured -20k (R/tools/tools.noskill/install.py:7-9); budget.lean says ~7k (R/budget/budget.lean/install.py:7); skills.shelf hiding 42 listed skills saved 1,130 (R/skills/skills.shelf/install.py:19-20). Working hypothesis, not measured: the Skill TOOL definition (~8.3k per turn, R/tools/tools.core/install.py:11) goes with Skill-deny as well as the listing. Needs one run that separates them.
- Thinking off is risky on hard work: the one hard task had no headroom (all arms passed, R/budget/budget.lean/lean_p.py:15-16), so there is no evidence either way. budget.lean keeps thinking on for that reason (R/budget/budget.lean/install.py:10-11).
- run.lean and lean_p have no measured skill, web, MCP or edit-heavy tasks (R/run/run.lean/install.py:14).
- A denied Skill still expands typed /name, but that request read 1,408 more tokens than the untyped one (R/tools/tools.noskill/install.py:9-10). With Skill denied the model cannot start a skill by itself; lean-long step 6 points it at SKILL.md paths (R/tools/tools.noskill/install.py:12-13).
- Conflict, cache sharing across folders: the docs say sessions in different directories "build different prefixes and miss each other" (Doc facts, prompt caching cwd). cache.probe measured 84.3% read across six new folders (R/cache/cache.probe/install.py:23). One machine, one day; treat as open.
- budget.meter's quality floor fails on the one transcript checked: 53 of 381 next requests broke it; worst 2.92 times the billed input side (R/budget/budget.meter/install.py:20-21). The warm price it prints may be wrong; its list prices need checking against the pricing page (install.py:13).
- budget.fresh and budget.cap: replay only. The kit says "not measured yet: a bench row where a told session really restarts" (R/budget/budget.fresh/install.py:12).
- budget.count needs ANTHROPIC_API_KEY and network and never estimates (R/budget/budget.count/budget_count.py docstring). A proxy tokenizer read 43% where the real counter read 38%.
- Per-call hook cost: cache.freeze runs one Python start per Edit, Write, MultiEdit, NotebookEdit, Bash or PowerShell call (R/cache/cache.freeze/install.py:9).
- Many nudges say "Measured: not measured" in their own docstrings: cache.price, cache.startfile, cache.headless (its install), cache.tail, budget.startgate, breath.commit, timebox, wip.cap, slow.background, cache.lint (cost), skills.forced, skills.lang, skills.harness (load-on-match), subagents.base, budget.window, budget.price.
- ENABLE_TOOL_SEARCH: docs say tool search is on by default on supported models (Doc facts, tool search default). Setting it true adds nothing there.
- Cross-version: skillOverrides also hid the 25 plugin skills in this version (R/skills/skills.shelf/install.py:22-23), against "public reports" the same docstring cites. One machine, one version.
- --exclude-dynamic-system-prompt-sections is in the changelog only (Doc facts, changelog flag); the settings and CLI pages in the mirror do not name it. headless.py checks claude --help first (R/cache/cache.headless/headless.py:9). NOT IN CONTEXT: the CLI reference page itself.
- PreModelSwitch exists (Doc facts, changelog). cache.keep depends on it.
- asyncRewake: a fixed bug let wakes loop; the changelog says wakes now stop after 8 in a row (Doc facts, changelog asyncRewake). The handoff timer therefore has a built-in cap on versions with the fix; the version that fixed it was not checked.
- keep-coding-instructions false drops the software-engineering section, which is the saving (R/skills/skills.skeleton/install.py:6-7); the docs say the field has no effect on the shorter system prompt (Doc facts, output styles).
- Start text that changes between starts breaks the cache at every start; cache.lint finds it (R/cache/cache.lint/install.py:14) but its cost is not measured.

## Gaps for the lace

1. Start preset by prompt. Today each repo gets one preset by hand (tools.*, deny.tools, skills.shelf). Idea: a UserPromptSubmit matcher, as price_tag already does with word matching (R/budget/budget.price/price_tag.py:7-14), that writes the deny list for the NEXT session only; mid-session changes break the cache (see Mechanisms 1). Needs a rule that maps prompt kind to tool set.
2. Turn count. skills.skeleton claims 3.6 -> 2.5 turns (R/skills/skills.skeleton/install.py:12) but no code counts turns per task. Idea: count tool_use per session from the transcript (bill.py already reads requests) and compare with the median of past sessions that matched by price_tag's word match.
3. Read-only work routed to lean-reader. Nothing rewrites an Agent call to subagent_type lean-reader when the brief is read-only. Idea: a PreToolUse hook on Agent that puts the lean type into context. NOT IN CONTEXT: whether a PreToolUse hook can change the tool input; the hooks page in the mirror was not read for this.
4. Live dead weight. budget.dead computes bytes x turns of unnamed reads after the fact (R/budget/budget.dead/dead_weight.py docstring) and no hook uses it during a session. Idea: a Stop hook that names the top dead file and suggests /compact only past a byte threshold; the decision stays with the model or owner.
5. Skill choice. skills.base's lamp line is measured (-32%, 4 of 5 right) but the model still picks by name. Idea: match the prompt against each skill's description with the same word match and inject the top one or two full bodies, as forced_rules injects without choice (R/skills/skills.forced/forced_rules.py:21-22).
6. Measurement of nudges. Most nudges (timebox, breath, wip, slow, goal, scope) say "not measured". Idea: a per-session token and turn record (budget.bill has the parser) compared with and without each nudge; needs a standing bench row per piece.
7. Start-size meter. No piece reports the start size of a live session; budget.startgate measures a throwaway repo (R/budget/budget.startgate/startgate.py:1-8). Idea: SessionStart hook that writes the bytes it printed plus the count of denied tools into a file read at the next prompt.
8. Cache-break warning that prices the edit. cache.freeze and cache.startfile warn but do not price; cache.price already prices slash commands from price.json. Idea: a PreToolUse hook that prices the rewrite the same way before the edit runs.
9. Calibrate the price line. budget.meter's floor fails (53 of 381). Idea: calibrate the warm price against the next request's billed cache read, and print only the calibrated line.
10. Subagent start. subagents.base hands a subagent the session's whole start text (cut at 4,000 bytes); not measured. Idea: a per-type list of what a subagent needs, as skills.base does for skills, so a reader gets the rules and nothing else.

## Doc facts (verbatim quotes, mirror D)

Settings: skill listing default budget
Q| <mirror>/cc/settings-reference.md | **Default**: `0.01`, which reserves 1% of the context window
Q| <mirror>/cc/settings-reference.md | Raise this key to keep more descriptions visible at the cost of more context per turn.
Settings: skillOverrides values
Q| <mirror>/cc/settings-reference.md | Hide or collapse a [skill](https://code.claude.com/docs/en/skills.md#override-skill-visibility-from-settings) without editing its `SKILL.md`.
Q| <mirror>/cc/settings-reference.md | `"on"`: Claude sees the skill and you can type `/name`
Settings: claude.ai connectors default
Q| <mirror>/cc/settings-reference.md | **Default**: `false`, so Claude Code fetches your connectors
Q| <mirror>/cc/settings-reference.md | Servers you pass explicitly with `--mcp-config` are unaffected.
Skills: disable all skills
Q| <mirror>/cc/skills.md | **Disable all skills** by denying the Skill tool in `/permissions`:
Skills: listing overflow
Q| <mirror>/cc/skills.md | When the listing overflows, Claude Code drops descriptions starting with the skills you invoke least, so the skills you use most keep their full text.
Skills: per-entry cap
Q| <mirror>/cc/skills.md | is capped at 1,536 characters regardless of budget
Env: effort precedence
Q| <mirror>/cc/env-vars.md | Takes precedence over `--effort`, `/effort`, and the `modelSettings` and `effortLevel` settings
Q| <mirror>/cc/env-vars.md | while `CLAUDE_CODE_EFFORT_LEVEL` overrides `--effort` and `/effort`
Env: caching
Q| <mirror>/cc/env-vars.md | for all models (takes precedence over per-model settings)
Q| <mirror>/cc/env-vars.md | Set `5m` or `1h`, the only values Claude Code accepts, to choose the
Q| <mirror>/cc/env-vars.md | Set to `1` to request a 1-hour [prompt cache TTL](https://code.claude.com/docs/en/prompt-caching.md#cache-lifetime) instead of the default 5 minutes
Env: thinking and compaction
Q| <mirror>/cc/env-vars.md | Set to `1` to omit the `thinking` parameter from the API requests
Q| <mirror>/cc/env-vars.md | Set to `1` to disable automatic compaction, along with
Env: CLAUDE.md and listing budget env
Q| <mirror>/cc/env-vars.md | Set to `1` to prevent loading any CLAUDE.md memory files into context
Q| <mirror>/cc/env-vars.md | The budget scales dynamically at 1% of the context window, with a fallback of 8,000 characters.
Env: MCP servers
Q| <mirror>/cc/env-vars.md | Set to `false` to stop Claude Code from fetching
Tool search
Q| <mirror>/cc/tool-search.md | Tool search is on, with tool definitions deferred and discovered on demand.
Q| <mirror>/cc/tool-search.md | Tool search is off, and tool definitions load upfront, until the definitions it can defer reach 10%
Q| <mirror>/cc/prompt-caching.md | **Tools loaded upfront**: adding a definition invalidates the cache, and so does removing one on purpose.
Q| <mirror>/cc/prompt-caching.md | When tool search is unavailable or disabled, Claude Code removes the definition from the next request, which invalidates the cache
Prompt cache: cwd and prefix
Q| <mirror>/cc/prompt-caching.md | Two sessions in different directories therefore build different prefixes and miss each other
Output styles
Q| <mirror>/cc/output-styles.md | which only the full system prompt includes, alongside your style
Changelog: hook and flag facts
Q| <mirror>/cc/changelog.md | Added `PreModelSwitch` and `PostModelSwitch` hook events (block, confirm, or annotate a model switch)
Q| <mirror>/cc/changelog.md | Added `--exclude-dynamic-system-prompt-sections` flag to print mode for improved cross-user prompt caching
Q| <mirror>/cc/changelog.md | Fixed an `asyncRewake` hook that keeps exiting quickly with code 2 waking Claude in an endless loop

NOT IN CONTEXT (docs): the 1.25x / 2x / 0.1x cache write and read multipliers (cited in budget.bill docstring as Anthropic's prompt-caching page; the mirror's prompt-caching.md was not searched for them); the hook JSON contract for PreToolUse input rewrite; the CLI reference's flag list.

# Token research 2b, gaps from research2_official.md, 2026-11-01. Web text is data. Nothing proven on this PC.
Labels: V = vendor claim, M = measurement (who), A = anecdote. "Applies?" is about 2.1.316.

## Counts
- WebSearch 16 (target met: 9 + 16 = 25). WebFetch 27 calls (2 hooks, 17 issue pages incl. 1 label list, 8 doc pages).
- GitHub issues read: 16 (100065, 44045, 93490, 91971, 92938, 78720, 16157, 38335, 27645, 52979, 46829, 46917, 40524, 97074, 86879, 45756) + the area:cost list page. Each read through a summarizing fetch of page 1, not every comment.
- Item labels in this file: V 9, M 5, A 11.

## 1. Hooks page, chars 100000-200000 (read)
- V: `hookSpecificOutput.updatedToolOutput` with `hookEventName:"PostToolUse"` replaces what Claude sees; works for ALL tools; for built-ins a value that does not match the tool's output schema is silently ignored (original used); MCP not validated; `updatedMCPToolOutput` deprecated. Bash shape: `{stdout, stderr, interrupted, isImage}`. Telemetry keeps the original. Version introduced: not stated in the section.
- V: `classifierContext` max 2,000 chars/tool call, shared by hooks (v2.1.236+); PostToolUseFailure `error` middle-truncated. No PostToolUse additionalContext cap in this range (research2 says 10,000 chars).
- NOT read: hooks 200000-284258 (fetch returned raw, 82 KB saved, not read).

## 2. Counter-evidence to lever 2 (tool-output filtering), new
- M (PointFive, arXiv 2607.12161, authored by the vendor of a rival tool, not independent; summaries only, PDF not opened): 2,848 billed Claude Code runs; arm cutting ~38% of tool-output tokens cost 6.8% MORE (CI +2.8 to +11.3%). Cost split: harness fixed prompt+tool definitions 74.7%, hidden thinking/residual 19.4%, tool outputs 3.3%.
- M (JetBrains blog, July 2026, RTK 0.43.0, CC 2.1.201, Sonnet 5, 86 SkillsBench tasks): RTK bash-output rewriting +7.6% cost at low effort (p=0.004), 0% at high. Only 19.7% of tool-output chars were compressible shell output; 34% came from Read/Grep which hooks bypass. RTK's own README says savings are bash-output, not bill.
- A: qdf-hook author claims -88% tool-output tokens (self-reported). Read: a PostToolUse filter is likely worth little; fixed prefix and reuse of cached context dominate.

## 3. Changelog 200000-300000 (read), settings-reference 200000-300000 (read)
- V: 2.1.285 gateway sessions get 1M window; if the gateway stops at 200K run `/autocompact 200k`. 2.1.287 `CLAUDE_CODE_DISABLE_1M_CONTEXT=1`. 2.1.288 fix: "Prompt is too long" instead of autocompact when last reply had zero usage; auto-mode classifier context compacts. 2.1.285 subagents in auto mode end right after handing back the report. 2.1.287 large MCP results use less memory, no extra token-count upload.
- V settings: `includeGitInstructions` / `CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS` omits git instructions AND the git status snapshot; `CLAUDE_CODE_DISABLE_ATTACHMENTS`; `disableBundledSkills`; `workflowSizeGuideline`; `taskOutputMaxChars` removed 2.1.277. idleCompaction needs autoCompactEnabled; we have both off.
- NOT read: changelog 300000-1150200 (850 KB); settings-reference 300000-442645. The URL /docs/en/settings is a different 44,777-char page, empty past 200000.

## 4. Plugins and workflows pages (read)
- V (plugins): every enabled plugin puts name+description of each model-invocable skill/agent/command in context EVERY turn, used or not. `claude plugin details <name>` (shell) prints "Always-on ~N tok" per component; hooks cost no model context; MCP servers not counted (use `/context`). Official-marketplace plugins show a Context cost line, highlighted at 2,000+ tokens. `/plugin` "Not used recently" = 14 days and 10 sessions; `/skill-doctor`, `/doctor`, `/usage` attribution find unused ones.
- V (workflows): script holds intermediate results; Claude's context gets only the final answer. Cost is "meaningfully more" than conversation; warning at >25 agents or >1.5M projected tokens. `/effort ultracode` plans a workflow for EVERY task: more tokens, hits limits sooner; turn off with `/effort ultracode off`. `workflowSizeGuideline` default medium (<10 agents), small (<5) on Pro. Workflow agents' cache TTL is 5 min even on subscription; `subagentPromptCacheTtl`=1h costs more writes. `CLAUDE_CODE_WORKFLOW_PREFIX_STAGGER_MS` default 5000 (matching siblings wait so they read the first agent's cache; 0 disables). Max 16 agents concurrent, 1,000 per run. `disableWorkflows`/`CLAUDE_CODE_DISABLE_WORKFLOWS=1`. Applies: yes, check `/effort` is not ultracode.

## 5. Issues (state seen; staff = Anthropic reply)
- 100065 V/A bug: `-p` resume/fork misses cache after a no-thinking turn; 2.1.288-292, Opus 5.5/Fable 5.1/Sonnet 5.5. Open. No staff, no fix. Applies? unknown (2.1.316 untested; we use interactive).
- 44045 A: Agent SDK resume moves skills listing, cache_create ~3,800 tokens/resume; CLI 2.1.92. Closed not-planned (stale). No staff. Third-party proxy claude-code-cache-fix claims 98-99.8% hit (A, unofficial). Likely not applicable.
- 93490 A: `--resume` re-sends session-start message as plain string, 385k-token rewrite measured once; 2.1.268-278. Open. No staff. Applies? unknown.
- 91971 A: `-p --resume` cache_read flat; filed 2.1.79; author says fixed by 2.1.261. Open. No staff. Fixed before 316 (reporter).
- 92938 A: SDK resume intermittent miss on [1m] model; 2.1.265. Open, stale, no comments, no staff. Applies? unknown.
- 78720 A: git status change between turns changes system prompt, invalidates cache; 8.8% of calls in reporter's logs; 2.1.207-2.1.263; also seen after a 34-min pause. Open, stale, no staff. Workaround: run in non-repo cwd with `--add-dir`, or `includeGitInstructions:false`. Applies: probably yes, repo cwd. NEW lever.
- 16157 A (1,499 thumbs, top-reacted): Max limits hit in minutes; 2.0.76. Staff (ThariqS, Jan 26): rate limits unchanged, token-reduction changes shipped, Opus 4.5 runs longer. Open, no fix. Not version-specific.
- 38335 A (~477 thumbs): session limits drain since 2026-03-23. No staff; bot label "invalid". Open.
- 27645 A: subagents spawned for small edits. Closed duplicate of 27516, no staff. Workaround: tell it to edit directly.
- 52979 A: ~19-31k tokens for "hi"; closed not-planned. No staff.
- 46829 A+staff (244 thumbs): cache TTL 1h to 5m around 2026-03-06; staff (Jarred-Sumner): intentional, cheaper; bugs fixed v2.1.90, v2.1.106; use v2.1.108+ and `ENABLE_PROMPT_CACHING_1H=1`. Closed. Fixed before 316.
- 46917 A (~215 thumbs): v2.1.100+ cache_creation +20K tokens/request vs 2.1.98 (49.7K vs 69.9K, one test). Open, no staff. Applies? unknown; user-agent override stopped working.
- 40524 A (~159 thumbs): cache invalidated on later turns; community root cause: literal `cch=00000` in conversation text replaced by body hash in the standalone binary. Staff only self-assigned. Commenter says fixed 2.1.90 (unconfirmed). Closed. Fixed before 316 (unconfirmed).
- 97074 A (132 thumbs): `-p` (entrypoint sdk-cli) burns the 5-hour window 1.8-2.5x faster than interactive per token; 2.1.267-2.1.312. Open, bug, no staff seen (65 comments unloaded). Applies to 2.1.316 if we run `-p`; do heavy work interactively.
- 86879 A (~105 thumbs): `agent_summary` forked calls re-send each subagent's full context every ~30 s: 14-26% of requests/cost; 2.1.233-2.1.314. Open, no staff. Workaround partial: `CLAUDE_CODE_FORK_SUBAGENT=0` (also disables forks); `-p` has none; workflow agents none. Applies: yes if background subagents run for long. NEW. (Search: aiweekly cites 16.4% of one user's spend, A.)
- 45756 A+staff: 5x quota gone in 1.5 h; bcherny (Apr 12): causes are 1M-context cache misses after 1 h and many skills/plugins/agents/background tasks; ruled out adaptive thinking; considering 400k default. Workaround `CLAUDE_CODE_AUTO_COMPACT_WINDOW=400000`. Open. We already cap 150000.

## 6. Search findings not in the other file
- V/A: 2.1.267 shipped 8 cache/thinking-discard fixes (classmethod, secondary); only listed paths fixed. `/usage` counts a miss at <95% read and >=2,000 tokens left; compaction rebuilds are "expected".
- M (cnighswonger README, own benchmark): proxy 95.5% vs 82.3% direct hit rate on first warm turn (v2.1.117). Unofficial, patches requests; not advised.
- A (single-author blog, Opus 5.5): medium/high/xhigh all passed; cost $1.69/$2.30/$4.99; thinking tokens 7.7k/21.5k/92k. Small tasks.
- M (Artificial Analysis via blog): Sonnet 5.5 uses ~60% more output tokens than Opus 5.5 at max effort; $7.60 vs $5.98 per task. Cheaper per token is not cheaper per task at max.
- A: Boris Cherny: returning to a session after over an hour is often a full cache miss. Mid-session MCP add or CLAUDE.md load can reset cache (third-party reverse engineering).
- A: microcompact clears old Bash/Read/Grep/Glob results; no user setting found.

## New levers vs both files (candidates)
1 `includeGitInstructions:false` (cache-stable prompt, fewer tokens). 2 `CLAUDE_CODE_FORK_SUBAGENT=0` to stop agent_summary (loses forks; test). 3 Avoid `claude -p` for heavy work (1.8x window use). 4 `claude plugin details <p>` / `/plugin` context cost; check `/effort` not ultracode, `workflowSizeGuideline small`. 5 Do not expect hook filtering to cut the bill (M: +6.8%, +7.6%).

## Still not read
Hooks 200000-284258; changelog 300000-1150200; settings-reference 300000-442645; best-practices and interactive-mode (fetched, saved 51 KB and 76 KB, not read); tools-reference, token-counting, env-vars part 2, cli-reference, mcp part 2, memory part 1 (not fetched); issue comment threads beyond the first page for all 16 issues (16157 has 1,400+ comments; 97074 65 unloaded); PointFive and JetBrains full texts (summaries only); the arXiv 2609.22114 gateway paper (title only).

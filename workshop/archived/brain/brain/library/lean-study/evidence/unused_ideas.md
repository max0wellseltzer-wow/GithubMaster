# Written-down token and load ideas not yet done (read 2026-10-31)
Sources are under C:\Autotrade\brain\ (ideas\, savings\, library\lean-study\digests\) and skill-library\. "lean-protocol" = ideas\2026-10-31_lean-protocol.md, "cuts" = ideas\2026-10-29_token-cuts.md, "atlas" = ideas\2026-10-31_usage-atlas.md, "research1" = ideas\2026-10-31_usage-atlas\research_1_anthropic.md.
Settings facts checked in ~/.claude/settings.json today: model sonnet, Opus/Sonnet effort high, Haiku medium, SUBAGENT_MODEL sonnet, SUBAGENT_EFFORT high, PROMPT_SUGGESTION false, DISABLE_TERMINAL_TITLE 1, GOAL_CHECKIN 0, awaySummary false, idleCompaction false, autoCompactEnabled false, autoMemoryEnabled false, BASH_MAX_OUTPUT_LENGTH 30000, skillListingBudgetFraction 0.03.

## OPEN (detail)
1. A one-time nudge at about 175k context saying "/handoff" (a hook that only speaks). Est. note-and-/clear above 150-200k saves 8-12% (what-if, not a measurement). lean-protocol s7 item 2 and s6. Not built. Statusline shows cold-return dollars from 150k but nothing speaks.
2. Cold-window guard: block the first prompt to a cold, handed-off session once ("resend to go on anyway"). token-economy-from-videos.md "Handoff v2". Proposed, needs Max. Overlaps item 1 only partly (that one is about idle gaps; 60 re-writes after gaps cost $58 extra).
3. One CLAUDE.md line: "Bash heredocs can't hold backslashes (escape hook blocks them); use Write." 133 blocks in 8 days, about $10 of retries, line costs about $0.11. lean-protocol s7 item 3. A rule, so needs Max.
4. Create ~/.config/git/git-prompt.sh to stop the git-completion.bash error printed on every Bash call (it still prints in this session). About 33 tokens x 7,188 calls, about $3 (0.3%). Exact content in brain\library\lean-study\pipeline\git-prompt.sh. The permission system refused the write. lean-protocol s7 item 4.
5. `.rgignore` for data\ (690,909 files) and library texts: 82 Grep/Glob timeouts, about $10. Not timed; makes a search inside data\ find nothing. Max's call. lean-protocol s7 item 6. Related: Glob at workspace root timed out 50 of 137, cause unknown, CLAUDE_CODE_GLOB_NO_IGNORE=false did not fix it (atlas Open). Rule "no root Glob, use plans/PLAN_TOC.md" is done.
6. Allow `ListAgents` so sessions can SendMessage by id. lean-protocol s7 item 5. Convenience, no token figure.
7. Edit, don't rewrite: a third of all Write text rewrites a path the session already wrote; Write is 49% of visible output characters. lean-protocol s1 and s7. No hook or rule exists; could be a PreToolUse warning on Write to an existing, already-written path. Not built.
8. Shorten SessionStart hook output (6,606 chars seen at the proxy; all hook output about 0.7% whole-life; hook text changes each start so 2,407 tokens re-write on a repeat start). lean-protocol s4 and s7. Not done.
9. Decision-flip test of compaction summaries: 20 of the 304 compactions, give a copy only the post-compact context, compare its next action with the real one and with a full-context control; then summary sizes 1k, 2k, 4k, 8k. Cost a few dollars on Sonnet. If flips near zero, summaries and restarts get cheaper. ideas\2026-10-31_what-forgetting-costs.md. Not run.
10. Test Sonnet as main model for quality: settings now say "model": "sonnet" (Max set it, seen 13:45), but whether it needs more replies or fails work Opus passes is untested. lean-protocol s7 item 1 (price saving about 34% by arithmetic). Only the setting is done.
11. lean-main agent (whitelist of nine tools): measured about 4k a reply and 23% off first reply, but loses WebFetch, WebSearch, plan mode, Monitor; the .claude\agents\lean-main.md file vanished at 12:14 and only a test copy existed. Not adopted, not decided. cuts "lean-main measured"; savings.md line 6. Max decides.
12. Fix stale skills. (a) skill-library\token-usage-guide: price table dated 2026-10-06 and cache-read at 10%; Opus 5.5 and Sonnet 5.5 reads are 5% (Sonnet 5.5 read $0.10, Fable 5.1 $0.25 = 2.5%). (b) skill-library\context-audit: recommends BASH_MAX_OUTPUT_LENGTH 150000 and autocompact override 75, while we set 30000 and auto-compact off; and tells Claude to ask Max to run /context, though `MSYS_NO_PATHCONV=1 claude -p "/context all" --no-session-persistence` works free. (c) skill-library\token-thrift: says context re-reading is about 99% of usage; atlas puts reads at 16-24% of list spend and writes at 45-47%. Edit then commit and push (global CLAUDE.md says skills change in the library). Not done.
13. Env/setting switches listed in research1 (s1) but never tried or sized here: `includeGitInstructions:false` / CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS (drops git text in the Bash tool description and the git status snapshot; this repo uses git constantly, so check first); CLAUDE_CODE_DISABLE_CFC_PROMPT (Chrome section); CLAUDE_CODE_ATTRIBUTION_HEADER=0 (docs say no cache effect); CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC; CLAUDE_CODE_DISABLE_EXPLORE_PLAN_AGENTS (Explore is 2.5% of spend and cheap, so likely not worth it); `crossSessionInbound:"hold"`. None measured; each is likely under 0.2%.
14. Smaller Read results: CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS (default 25000 per read; research1 s1 only) and a focused-read question (d14: Read output is 76.1% of agent tokens in a paper, a focus question cut 23-38%). Reads are 8.3% of context whole-life here. Not tried.
15. `omitClaudeMd` on custom subagents (d09 33533f7d; Explore and Plan already skip CLAUDE.md, CLAUDE.md is 3.5k). Only lean-reader.md matched a grep for omitClaudeMd or context fork in C:\Autotrade\.claude; lean-worker and general-purpose not checked. Skill frontmatter "context: fork" (seeds, SFh6MMe-XcM) is used by none.
16. Subagent damping prompt and "parallel tool calls" block (d10 ce736160); and remove "verify before finishing" prompts on Opus 5 (d10 ce736160). Batching rule was added to global CLAUDE.md; the damping prompt and verify removal were not. Untested.
17. Drop role lines, tips and threats from standing and subagent prompts (d03, d04 bfee1d45, lean-protocol s9). Not done; no count of how many we have.
18. Minify or project fields in our own tools' outputs (d11 51744b77: 6,047 to 351 tokens per search). Candidates: tools\*.py printed to Bash. Not audited.
19. Learn repeated command failures per project and inject them at session start; stuck-check hook with one nudge (seeds 1kQ_1_QL5Es). Failures by cause in lean-protocol s5: about $47 looks avoidable. Not built.
20. HTML comments in CLAUDE.md cost zero tokens (d11 4ea00c50). Would alter rule files, so needs Max; no saving sized.
21. Habits only Max can do: /rewind or double-Esc instead of a correction prompt (d11, d12, seeds); give the whole task in one message (39% worse when sharded, d10 7866f673); "interview me first" brief (seeds, 22 vs 33 vs 79 min on one app); leave a session with /handoff, not by walking away; close idle sessions (four claude.exe at once, 1.3 GB of 3.9 GB RAM); /clear between jobs. Sources: lean-protocol s7 and s9, atlas, handoff 0219dacf.
22. Measurements due. `python tools/limit_fit.py` about 2026-11-07 (statusline logs to ~/.claude/mods-data/limit_log.jsonl). `python tools/usage_meter.py --since 2026-10-31` window due 2026-11-15 and skill-usage-audit steps (cuts "Every 16 days"). Check ~/.claude/mods-data/max-buttons/cap_stats.json in a week: notch right if opens stay under a third of cuts. Read `/usage` either side of a quiet hour to explain the 41% of the week with no transcript here (lean-protocol s8). Max can try `/btw` once; `/usage` press d or w for per-skill/subagent breakdown (d11 b61df012); `/skill-doctor` for unused skills (research1 s1).
23. Maybe: `/claude-api cost-optimize` (research1 changelog 2.1.247) not tried. Cost-per-task note: run-at-low then re-run failures at high about 97% at about $0.17 vs $0.29 high (research1 s6; Anthropic internal, SWE-bench subset, not our work). Not tried.

## DONE (one line each)
- Skills moved to skill-library, listing 7,099 to about 800 tokens; syncClaudeAiSkills false; bundled skills user-invocable-only (cuts Done table).
- BASH_MAX_OUTPUT_LENGTH 30000; PYTEST_ADDOPTS=-q --tb=short; whole-read Read hook (cuts).
- effort-optimizer plugin, duplicate rule_gate hook, duplicate skillOverrides cut (cuts).
- topic_switch 80K, pulse.ps1 slimmed, compact_warn/handoff_watch read last 4 MB only (cuts; token-economy).
- Deny rules for .venv, __pycache__, caches, node_modules, .git/objects (token-economy).
- Handoff watcher, handoff v2, status line cache-cold meter (token-economy).
- CLAUDE_CODE_SUBAGENT_MODEL=sonnet, SUBAGENT_EFFORT=high, PROMPT_SUGGESTION=false (cuts, atlas).
- PowerShell, Artifact, Claude Docs connector denied or off; four built-in skills user-invocable-only (cuts).
- Opus effort high (atlas ruling 1); lean-reader at medium (D197); lean-worker default subagent (lean-protocol s7).
- Helpers off: terminal title, away summaries, goal check-ins, idle compaction (atlas).
- Rules in global CLAUDE.md: batching, no root Glob, Fable only when named (atlas); PLAN_TOC.md built (tools\plan_toc.py).
- Statusline: rent per reply, cold-return dollars from 150k, calls/reply, FABLE flag; limit log (atlas).
- Output cap tight notch loosened to 200 lines, 10k chars, auto-tight from 150k (atlas).
- Cost-truth tools: tools\cost_truth.py, tools\token_backtest.py, tools\memhalt.ps1 (lean-protocol).
- MSYS_NO_PATHCONV=1 prefix for `claude -p "/usage"` noted (savings.md).

## REJECTED
- Deny data\, tv-screener\ for Read: Max, 2026-10-27 "no" (token-economy).
- Cheaper subagent model: Max "no" 2026-10-27, then reversed and done 2026-10-31.
- Artifact deny: Max KEEP 2026-10-30, then Max reversed 2026-10-31 (now denied).
- Opus medium effort as default: Max ruled high (lean-protocol s5; atlas ruling 1).
- Auto-compact on: Max's PC setting stays off (atlas ruling 3).
- Google Drive audit skill, /doctor trimming CLAUDE.md, sending work to Codex/GPT, MCP-to-CLI swap: rejected 2026-10-27 in token-economy.
- Stagger subagent siblings / send first subagent before fan-out: tested, siblings already share half their birth (atlas; d12 21e1e035).
- `--exclude-dynamic-system-prompt-sections`: no benefit for one user on one machine (research1).
- `--bare` / CLAUDE_CODE_SIMPLE: needs API key, not usable on subscription (research1).
- Block-at-write hooks, RAG or vector index, memory systems, repo graphs, RTK: tested or judged not worth it (lean-protocol s7, atlas).
- MAX_THINKING_TOKENS=0 / DISABLE_THINKING: no effect on 5.5 models (research1).
- CLAUDE_CODE_DISABLE_ULTRATHINK: not set; Max uses "ultrathink" for hard turns (atlas ruling 1).

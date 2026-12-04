# docs-practice: what Anthropic's own docs say about context, tools and agents

Reader: docs-practice. Status: DONE (no BLOCKED). Read-only on the mirror and on GithubMaster; no bench run.

Sources read (mirror, all under <mirror>/):
- cc/: context-window.md (all 112 lines), best-practices.md (39-68, 133-144, 225-330, 445-504, 540-565), large-codebases.md (148-205), common-workflows.md (481-500).
- eng/: effective-context-engineering-for-ai-agents.md (44-92), code-execution-with-mcp.md (31-75, 137-171), writing-tools-for-agents.md (119-152), advanced-tool-use.md (40-62, 176-183, 369), multi-agent-research-system.md (33-60), claude-think-tool.md (64-80, 272-294), effective-harnesses-for-long-running-agents.md (43-74), equipping-agents-for-the-real-world-with-agent-skills.md (37-66), contextual-retrieval.md (27-32, 85-102), demystifying-evals-for-ai-agents.md (254), claude-code-sandboxing.md (26), building-effective-agents.md (31-51, 133), harness-design-long-running-apps.md (91), claude-code-best-practices.md (grep: 151-260, 363, 190).
- Not read in full: changelog.md (1.5 MB), agent-view.md, the other 300+ cc/ pages, the postmortem, swe-bench-sonnet.md. Anything in them is NOT IN CONTEXT.

Caveat on numbers: most figures are Anthropic internal evals or illustrative tables. The context-window.md token counts are labelled "illustrative" (quote below). Treat every number as vendor-reported, unreplicated.

## What exists

| name | what model work it replaces or avoids | Claude Code event or command | mechanism in one line | measured effect (source) | evidence |
| :- | :- | :- | :- | :- | :- |
| Deterministic hook vs prompt rule | the model deciding whether a "never" rule applies this turn | PreToolUse, PostToolUse, Stop, SessionStart; permissions.deny | harness runs a command every time; prompt/agent hooks are themselves model-decided | not measured | best-practices.md:44, 63 |
| Stop hook gate | model judging "I am done" | Stop | exit code 2 sends stderr back to Claude and the turn does not end; cap of 8 blocks in a row with no tool call | not measured | best-practices.md:249, 272, 288 |
| PostToolUse formatter hook | model remembering to run the formatter | PostToolUse, matcher "Edit\|Write" | runs a shell command after every edit, reads tool_input.file_path via jq | not measured | best-practices.md:309-324 |
| PreToolUse path block | model editing protected paths | PreToolUse, exit 2 | blocks any path under a folder | not measured | best-practices.md:328 |
| Read deny rules | model opening vendored or generated files (reads cost context) | permissions.deny Read(...) | blocks Read tool; Grep/Glob best-effort filter; Bash cat/head can be covered when a denied path is an argument | not measured | large-codebases.md:152-183 |
| Ignore by .gitignore in search | reads of node_modules, dist, build | Grep/Glob | content search respects .gitignore by default | not measured | large-codebases.md:154 |
| Language-server (code intelligence) plugin | grep plus many reads to find a definition | /plugin install typescript-lsp | jump to definition, find references, type errors | not measured | large-codebases.md:187 |
| Short CLAUDE.md | every session paying attention cost for irrelevant lines | session start (CLAUDE.md load) | keep only what code cannot say | not measured (qualitative) | best-practices.md:135; claude-code-best-practices.md:151 |
| Skill progressive disclosure | loading full skill text up front | startup (name+description), Skill tool / Read of SKILL.md | body loaded only when relevant; extra files loaded on demand | not measured in mirror | equipping-agents...md:39-44 |
| Skill re-injection cap after compaction | full skill bodies re-entering context | /compact | re-injected, capped at 5,000 tokens per skill and 25,000 total, oldest dropped first | cap is documented (exact) | context-window.md:72, 81 |
| Subagent isolated context | large reads and search output in main context | subagent / Task; Explore agent | subagent works in its own window and returns a summary | "The subagent uses another 9,890 tokens" (illustrative) | context-window.md:53 |
| Subagent tool restriction | a reviewer that edits | .claude/agents/*.md "tools:" field | tools list enforced by harness | not measured | best-practices.md:471, 473-484 |
| Subagent model choice | expensive model on simple jobs | sub-agent definition "model: haiku" | cheaper model per request | not measured | best-practices.md:468 |
| Tool Search (deferred tool defs) | all MCP tool schemas loaded up front | MCP tool loading | load a search tool (~500 tokens), fetch 3-5 tools on demand | 77K to 8.7K tokens, "85% reduction" (vendor, 50+ tools) | advanced-tool-use.md:50-62 |
| Programmatic tool calling / code execution with MCP | intermediate tool results passing through the model | code execution | model writes a script; only the printed result enters context | 43,588 to 27,297 tokens, 37% (vendor, research tasks); 150,000 to 2,000 tokens, 98.7% (vendor, workflow example) | advanced-tool-use.md:181; code-execution-with-mcp.md:131 |
| Tool response cap and concise format | a huge tool result in context | tool output | Claude Code caps tool responses at 25,000 tokens by default; concise format returns fewer fields | "206 tokens" detailed vs "72 tokens" concise (vendor example) | writing-tools-for-agents.md:131-140 |
| Context budget command | guessing where tokens go | /usage, /context | per-category breakdown; /usage flags patterns past 10% of usage | not measured in mirror | context-window.md:101; best-practices.md:492 |
| Idle and cache expiry | paying full price for re-reading history | prompt cache (automatic) | cache about 1 hour on subscription, 5 minutes on API key; subagents 5 minutes | documented durations | best-practices.md:500 |
| /compact with a focus | automatic summary guessing what matters | /compact <focus>, /autocompact | summary keeps what the user names | not measured | context-window.md:89; best-practices.md:495 |
| Path-scoped rules and nested CLAUDE.md on demand | loading rules for unrelated files | rule frontmatter paths:; read or edit of trigger file | loaded when a matching file is touched | not measured | context-window.md:79 |
| Multi-agent fan-out | serial search in one window | orchestrator with parallel subagents | parallel subagents, each with own window | +90.2% over single agent (vendor, internal research eval); 15x tokens vs chat (vendor) | multi-agent-research-system.md:38, 40 |
| Think tool | none of the model's reasoning is replaced; it adds reasoning on tool output | tool call "think" | a no-op tool that gives a scratchpad before acting | +1.6% average (n=30 vs 144, vendor); airline pass^1 0.370 to 0.570 | claude-think-tool.md:79, 272 |
| JSON feature list with passes flag | model declaring a feature "done" | file read and edit | list of features, each with passes:false; agent may only flip passes | qualitative, no number | effective-harnesses...md:43-61 |
| Evidence before done | "all tests pass" with no output | prompt or /goal or Stop hook | ask for the command and its output | qualitative | best-practices.md:251-252 |

GithubMaster hooks today (names and event only; script behaviour NOT READ):
- Stop: check_gate.py (<repo>/.claude/settings.json:231); state_packet.py (:240); idle_handoff.py (:249, :254 with --wait).
- PreToolUse Edit|Write|MultiEdit: dupes_guard.py (:175); layout guard.py (:180). PreToolUse Bash: layout guard (:190), rtk_guard.py (:200), rtk hook claude (:210). PreToolUse Bash|PowerShell: herdr_guard.py (:220).
- PostToolUse Bash|PowerShell: trim_pointer.py (:354).
- PreCompact: compact_keep.py (:365), compact_indra.py (:374). SessionStart matcher "compact": compact_keep.py --after (:318-322).
- SessionStart: graph_fresh.py (:267), graph_map.py (:276), rtk_guard --start (:285), doctorGHM (:294), fractal hook (:303), state_packet (:312), readyGHM (:331), cache_keep.py (:342).
- SubagentStart: subagent_start.py (:385).
- Deny rules that block reads of secrets: Read(./.env) (:37), Read(**/*.pem) (:41).

## Mechanisms worth copying

Ranked by claude-usage they could save or focus they add (my judgment; the docs do not rank).

1. Keep raw output out of the main window (subagent, code execution, tool-result clearing). Numbers: 37% (PTC, vendor), 98.7% (code-exec example, vendor), subagent 9,890 tokens isolated (illustrative). Code form: run the search or filter in a script, print only the top rows. The docs say "The agent sees five rows instead of 10,000" (code-exec). Hooks enforce today: partly; a PostToolUse hook on Bash exists (settings.json:354), but whether it truncates output is NOT READ.
2. Tool Search: a stub list plus on-demand schema fetch. Number: 85% (vendor). Code form: a name-only index plus a detail-level parameter (name only, name and description, full schema) per code-execution-with-mcp.md:139. Hooks enforce today: NO. The docs do not say a hook can change what tools are loaded; NOT IN CONTEXT.
3. Tool response cap with steering. Default cap 25,000 tokens; the docs add that truncation should come with an instruction to use filters or pagination, and that errors should say what to change, not give opaque codes (writing-tools-for-agents.md:141). Code form: a cap plus a message that names the next call. Hooks enforce today: no explicit truncation hook found; GithubMaster has only the trim_pointer PostToolUse hook on Bash.
4. Deterministic stop gate with a retry budget. Exit 2 blocks the stop and returns stderr; after 8 blocks with no tool call, the harness ends the turn (best-practices.md:288). The cap can be raised with CLAUDE_CODE_STOP_HOOK_BLOCK_CAP. Code form: the gate runs the check and prints the failing line only. Hooks enforce today: YES, check_gate.py on Stop (settings.json:231).
5. Read deny rules for generated and vendored paths. Code form: a short list in permissions.deny; use "/**/*" not "/**" so the directory still lists (large-codebases.md:166). Hooks enforce today: YES for secrets (settings.json:37, :41); no generated-path rules in the deny list read here.
6. Formatter or check after every edit (PostToolUse, matcher Edit|Write). Code form: the hook reads tool_input.file_path and formats the file so the model never has to remember (best-practices.md:309-326). Hooks enforce today: the PostToolUse event is configured for Bash|PowerShell only (settings.json:350), not Edit|Write.
7. Effort scaling by rule, with a spawn cap. Docs: 1 agent for 3-10 calls, 2-4 subagents for direct comparisons, more than 10 for complex research; early agents spawned 50 subagents for simple queries (multi-agent-research-system.md:52, 55). Code form: cap the number of SubagentStart events per turn and reject beyond the budget. Hooks enforce today: subagent_start.py is configured (settings.json:385); what it counts is NOT READ.
8. Structured state file that only the status field can change. Docs: JSON was chosen because the model "is less likely to inappropriately change or overwrite JSON files" (effective-harnesses...md:61). Code form: PreToolUse on Edit to the state file that allows only the status field change. Hooks enforce today: PreToolUse Edit|Write matchers exist (settings.json:171), but none is documented as guarding a state file.
9. Compaction selection by recall first, then precision. Docs: "Start by maximizing recall to ensure your compaction prompt captures every relevant piece of information" (effective-context-engineering...md:75). Tool-result clearing is "one of the safest lightest touch forms" (line 76). Code form: clear old tool results deterministically before the model summarizes. Hooks enforce today: PreCompact (settings.json:365) and compact_keep on "compact" matcher (:322) exist.
10. Re-read the five most recent files after compaction; a file over 5,000 tokens comes back as a path reference (context-window.md:71, 77). Code form: write the pointer list yourself so the reload is predictable.
11. Push persistent rules to root CLAUDE.md, because path-scoped rules are summarized away on compaction (context-window.md:79). Hooks enforce today: n/a.
12. Think tool for policy-heavy, sequential steps only. +1.6% average; "does come at the cost of increased prompt length and output tokens" (claude-think-tool.md:294). Code form: none; this is a model judgment. Hooks enforce today: n/a.
13. Background checks with a fixed interval, skipping duplicate starts: the docs say compaction keeps background commands running and reminds Claude "so it doesn't start a duplicate" (context-window.md:73). Hooks enforce today: cache_keep and idle_handoff exist (settings.json:342, :249).
14. Keep the enforced set small: "If you ever find yourself at forty of them, most are probably preferences" (claude-code-best-practices.md:363). Hooks enforce today: n/a (a count of hooks is a code check).

Evidence quotes (each line is a machine-checked quote from the mirror):

Q| <mirror>/cc/best-practices.md | Almost every guideline has exceptions, and current models are good at reading the code in front of them
Q| <mirror>/cc/best-practices.md | whether Claude follows that line on a given turn is still Claude's call.
Q| <mirror>/cc/best-practices.md | Claude Code applies this every time, no matter what the model decided to do.
Q| <mirror>/cc/best-practices.md | with no tool call between them, Claude Code overrides the next block and ends the turn.
Q| <mirror>/cc/best-practices.md | whether Claude remembers the rule no longer matters, because Claude isn't the one running it
Q| <mirror>/cc/best-practices.md | which means every line in it takes a little of Claude
Q| <mirror>/cc/best-practices.md | If you fix every finding, you end up with extra abstraction layers and tests for cases that can't happen.
Q| <mirror>/cc/best-practices.md | What they cost you is mostly tokens, since every subagent sends its own requests and they count against the same usage as your main conversation.
Q| <mirror>/cc/best-practices.md | and that limit is enforced by Claude Code rather than requested in a prompt.
Q| <mirror>/cc/best-practices.md | a session that's collected three unrelated tasks re-reads all three on every turn of the fourth
Q| <mirror>/cc/best-practices.md | once one of them passes 10% of your usage
Q| <mirror>/cc/best-practices.md | lasts about an hour on a subscription and five minutes on an API key
Q| <mirror>/cc/best-practices.md | Claude stops when the work looks done. If it has nothing to run that tells it whether the work actually
Q| <mirror>/cc/best-practices.md | so the turn doesn't end until the typecheck passes
Q| <mirror>/cc/best-practices.md | you'd rather block the commit than let it through unscanned while the scanner is down.
Q| <mirror>/cc/best-practices.md | That kind of job doesn't need the bigger model
Q| <mirror>/cc/best-practices.md | bare mode doesn't use your claude.ai login
Q| <mirror>/cc/large-codebases.md | The settings below block reads of irrelevant paths and replace exhaustive file scans with language-server lookups.
Q| <mirror>/cc/large-codebases.md | Claude Code also makes a best-effort attempt to exclude denied paths from the results of the built-in Grep and Glob tools.
Q| <mirror>/cc/large-codebases.md | so it can jump to definitions, find references, and surface type errors directly instead of scanning the tree
Q| <mirror>/cc/common-workflows.md | Exploring a large codebase fills your context with file reads.
Q| <mirror>/cc/context-window.md | capped at 5,000 tokens per skill and 25,000 tokens total; oldest dropped first
Q| <mirror>/cc/context-window.md | Claude Code re-reads up to five, most recently modified first
Q| <mirror>/cc/context-window.md | A file over 5,000 tokens comes back as a path reference without its content
Q| <mirror>/cc/context-window.md | Path-scoped rules and nested CLAUDE.md files load into message history when Claude reads, writes, or edits their trigger file
Q| <mirror>/cc/context-window.md | The subagent uses another 9,890 tokens in its own context window.
Q| <mirror>/cc/context-window.md | The counts are illustrative and vary with your CLAUDE.md size, MCP servers, and file lengths.
Q| <mirror>/cc/context-window.md | Old conversation crowds out the files you need next and costs tokens on every message.
Q| <mirror>/cc/context-window.md | The summary keeps what you choose instead of what the automatic pass guesses is important.
Q| <mirror>/cc/context-window.md | To see your actual context usage at any point
Q| <mirror>/eng/writing-tools-for-agents.md | For Claude Code, we restrict tool responses to 25,000 tokens by default.
Q| <mirror>/eng/writing-tools-for-agents.md | If you choose to truncate responses, be sure to steer agents with helpful instructions.
Q| <mirror>/eng/writing-tools-for-agents.md | input parameters should be unambiguously named: instead of a parameter named user, try a parameter named user_id.
Q| <mirror>/eng/code-execution-with-mcp.md | When working with large datasets, agents can filter and transform results in code before returning them.
Q| <mirror>/eng/code-execution-with-mcp.md | The agent sees five rows instead of 10,000.
Q| <mirror>/eng/code-execution-with-mcp.md | This reduces the token usage from 150,000 tokens to 2,000 tokens
Q| <mirror>/eng/advanced-tool-use.md | This represents an 85% reduction in token usage while maintaining access to your full tool library.
Q| <mirror>/eng/advanced-tool-use.md | Average usage dropped from 43,588 to 27,297 tokens, a 37% reduction on complex research tasks.
Q| <mirror>/eng/advanced-tool-use.md | 58 tools consuming approximately 55K tokens before the conversation even starts
Q| <mirror>/eng/multi-agent-research-system.md | token usage by itself explains 80% of the variance
Q| <mirror>/eng/multi-agent-research-system.md | agents typically use about 4× more tokens than chat interactions, and multi-agent systems use about 15× more tokens than chats
Q| <mirror>/eng/multi-agent-research-system.md | outperformed single-agent Claude Opus 4 by 90.2% on our internal research eval
Q| <mirror>/eng/multi-agent-research-system.md | Early agents made errors like spawning 50 subagents for simple queries
Q| <mirror>/eng/multi-agent-research-system.md | Simple fact-finding requires just 1 agent with 3-10 tool calls
Q| <mirror>/eng/claude-think-tool.md | showed the isolated effects of including this tool improved performance by 1.6% on average
Q| <mirror>/eng/claude-think-tool.md | achieved 0.570 on the pass^1 metric, compared to just 0.370 for the baseline
Q| <mirror>/eng/claude-think-tool.md | does come at the cost of increased prompt length and output tokens
Q| <mirror>/eng/effective-context-engineering-for-ai-agents.md | Compaction typically serves as the first lever in context engineering
Q| <mirror>/eng/effective-context-engineering-for-ai-agents.md | maximizing recall to ensure your compaction prompt captures every relevant piece of information from the trace
Q| <mirror>/eng/effective-context-engineering-for-ai-agents.md | One of the safest lightest touch forms of compaction is tool result clearing
Q| <mirror>/eng/effective-context-engineering-for-ai-agents.md | Folder hierarchies, naming conventions, and timestamps all provide important signals
Q| <mirror>/eng/effective-harnesses-for-long-running-agents.md | the model is less likely to inappropriately change or overwrite JSON files compared to Markdown files
Q| <mirror>/eng/effective-harnesses-for-long-running-agents.md | This incremental approach turned out to be critical to addressing
Q| <mirror>/eng/equipping-agents-for-the-real-world-with-agent-skills.md | At startup, the agent pre-loads the name and description of every installed skill into its system prompt.
Q| <mirror>/eng/equipping-agents-for-the-real-world-with-agent-skills.md | Claude can run this script without loading either the script or the PDF into context.
Q| <mirror>/eng/contextual-retrieval.md | If your knowledge base is smaller than 200,000 tokens (about 500 pages of material)
Q| <mirror>/eng/contextual-retrieval.md | reduced the top-20-chunk retrieval failure rate by 49%
Q| <mirror>/eng/demystifying-evals-for-ai-agents.md | If your agent has a 75% per-trial success rate and you run 3 trials
Q| <mirror>/eng/claude-code-sandboxing.md | that sandboxing safely reduces permission prompts by 84%
Q| <mirror>/eng/building-effective-agents.md | we recommend finding the simplest solution possible, and only increasing complexity when needed.
Q| <mirror>/eng/harness-design-long-running-apps.md | The harness was over 20x more expensive, but the difference in output quality was immediately apparent.
Q| <mirror>/eng/claude-code-best-practices.md | If you ever find yourself at forty of them, most are probably preferences
Q| <mirror>/eng/claude-code-best-practices.md | keeps ignoring a line that is in CLAUDE.md, adding IMPORTANT probably won’t fix it.

## Limits and traps

- Prompt and agent hooks decide with a model, so they are not deterministic. The docs say to use command, http or mcp_tool hooks for real enforcement, and to add onFailure "block" when a hook can crash (best-practices.md:305-307).
- Read deny rules are best-effort for Grep and Glob, and Bash grep -r or find still lists denied files (large-codebases.md:183). A deny rule does not stop a Bash search.
- Relative deny patterns anchor at the session's current directory, not the repo root (large-codebases.md:163). Use //absolute paths from subdirectories.
- Stop hook: after 8 blocks in a row with no tool call, the turn ends anyway (best-practices.md:288). A gate that always fails will not hold the turn forever.
- Compaction drops path-scoped rules and nested CLAUDE.md until the trigger file is touched again (context-window.md:79). Rules that must persist belong in root CLAUDE.md.
- Skill truncation keeps the start of SKILL.md, so the important lines must be first (context-window.md:81).
- Compaction can lose "subtle but critical context whose importance only becomes apparent later" when overly aggressive (effective-context-engineering...md:75). The safe step is clearing tool results, not summarizing.
- Multi-agent: about 15x tokens vs chat; the docs say "some domains that require all agents to share the same context ... are not a good fit", and that most coding tasks have fewer parallelizable parts than research (multi-agent-research-system.md:40). Not a default for coding.
- Early multi-agent runs over-spawned and duplicated work; the fix was explicit task boundaries and effort rules, not more agents (multi-agent-research-system.md:52, 54).
- Think tool: the +1.6% average is an isolated effect; the largest gain (airline 0.370 to 0.570) is one domain with an optimised prompt; non-sequential calls showed no gain (claude-think-tool.md:272-294). Do not generalise.
- Tool-description and tool-count effects: "most common failures are wrong tool selection and incorrect parameters, especially when tools have similar names" (advanced-tool-use.md:48). Tool Search can increase this risk if names are similar.
- Prompt cache: 5 minutes on API key, cloud provider or usage credits; subagents get 5 minutes unless changed (best-practices.md:500). An idle gap longer than the TTL pays full re-read price.
- Adding IMPORTANT to a CLAUDE.md line "probably won’t fix it"; the docs advise a hook when the rule has no exceptions (claude-code-best-practices.md:190).
- The docs' own tables are illustrative (context-window.md:20, 53). Do not use them as measurements.
- Retrieval: the 49% and 67% gains in contextual-retrieval.md use an LLM to write a 50-100 token context per chunk. A no-model version is NOT IN CONTEXT.
- Eval pass^k (all trials pass) vs pass@k (one trial passes) differ sharply; a 75% per-trial rate over 3 trials gives 42% pass^3 (demystifying-evals...md:254). Measure consistency, not just a single run.

## Gaps for the lace

Model work in this area that no code does yet, with the code idea.

1. Choosing which files to read. Docs say folder hierarchies, naming conventions and timestamps are signals (context-engineering.md:62). Code idea: a ranked pointer list from git (recent change, co-change, path depth) printed at SessionStart, so the model reads only the top few. GithubMaster has graph_map on SessionStart (settings.json:276); its ranking is NOT READ.
2. Shrinking raw output before it reaches the model. Docs: keep the result, not the stream; the 25,000 token cap is a default, and steering text is recommended (writing-tools...md:141). Code idea: a PostToolUse hook that replaces output above N lines with head, tail and counts plus a pointer to the full file; this is partly what trim_pointer.py may do (NOT READ).
3. Tool-definition loading. No hook found in the docs can change which MCP tools load (NOT IN CONTEXT). Code idea: a static index file the lace writes, which the model consults before calling a tool.
4. Deciding a rule's scope. The docs say rule scope is a judgment (best-practices.md:56). A code gate can only enforce a list. Idea: maintain the zero-exception list in code and leave the rest to the model.
5. Spawn budget. Docs give a rule (1 / 2-4 / more than 10 subagents) but no hook counts it. Code idea: count SubagentStart events per task against the complexity band from the task text (multi-agent-research-system.md:55).
6. Evidence that the check ran. Docs say to ask for the command and its output (best-practices.md:252). Code idea: a Stop hook that reads the last test run's exit code from a log and refuses the stop if none exists after the last edit.
7. Correction loops. Docs: after two failed corrections, run /clear and write a better prompt (best-practices.md:508). Code idea: count consecutive corrections per file in a hook and print the /clear suggestion when the count reaches two.
8. Idle time versus cache TTL. Docs give 1 hour and 5 minutes (best-practices.md:500) and note that a session idle past about 200K tokens is compacted before expiry (best-practices.md:502). Code idea: a SessionStart or Stop hook that records the last-turn time and prints the cost of resuming.
9. Model per subagent by job size. Docs: Haiku is fine for simple subagent jobs (best-practices.md:468); the rule for "simple" is NOT IN CONTEXT. Code idea: route by file count and output size, decided in code.
10. Compaction tool-result clearing. Docs call it the safest step (effective-context-engineering...md:76) but give no numbers. Code idea: a PreCompact hook that drops tool results older than the last K turns before the summary runs.
11. Skill reload. Docs: skill bodies are re-injected up to 5,000 tokens each and 25,000 total (context-window.md:72). Code idea: keep the lace's own skill bodies under 5,000 tokens and check the size in a test.
12. Think-step trigger. Docs say think helps for tool-output analysis and policy-heavy steps (claude-think-tool.md:274-278). Code idea: a PostToolUse hook that detects a tool error and adds a one-line think prompt; the docs give no number for this.

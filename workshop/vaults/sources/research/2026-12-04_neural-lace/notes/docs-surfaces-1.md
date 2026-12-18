# docs-surfaces-1: extension surfaces that put knowledge or behaviour into a session

Scope: skills, subagents (CLI and SDK), commands, output styles, plugin loading and relevance, memory (CLAUDE.md, auto memory),
system-prompt reminders, Code Mode, /goal, advisor, tool search, code intelligence, the .claude directory, features overview.
Source: the docs mirror at <mirror>/cc/ (only the files in scope were read).
No repo was read and nothing was run beyond reading and grep. The docs contain no measurements of token cost for any surface,
so every "measured effect" cell says "not measured" unless the doc gives a configured constant. Evidence ids (E-n) point to
section 5, where each Q line is a verbatim quote from a mirror file.

## 1. What exists

| name | model work it replaces or avoids | Claude Code event or command | mechanism (one line) | measured effect | evidence |
| - | - | - | - | - | - |
| CLAUDE.md (cwd and ancestors) | re-stating standing rules each session | session start; full content in every request | concatenated root-to-cwd; CLAUDE.local.md after CLAUDE.md | not measured; doc gives a 200-line advice only | E1, E2, E70 |
| CLAUDE.md in subdirectories | telling the model where a local rule applies | first Read/Write/Edit of a file in that subdirectory | loaded lazily, once | not measured | E3 |
| CLAUDE.md HTML comments | maintainer notes that cost tokens | stripped before injection | block-level `<!-- -->` removed; comments inside code blocks kept | not measured | E4 |
| path-scoped rules (`.claude/rules/`, `paths:`) | loading a rule for files it never touches | Claude reads or writes a matching file | glob-conditional rule; frontmatter stripped before load | not measured | E5 |
| auto memory (MEMORY.md + topic files) | re-deriving user preferences | session start: first 200 lines or 25KB of MEMORY.md; topic files on demand | index file plus topic files read by normal file tools | not measured | E6, E7, E61 |
| skills (SKILL.md) | repeating a workflow in prose each time | name and description in every request; body on invoke or match | body enters conversation once; not re-read on later turns | not measured; doc says "Low" context cost | E8, E72, E74, E73 |
| skill `!` shell injection | model calls to gather state (diffs, PR data, versions) | skill render, before the model sees the body | `!` backtick span or a fenced ```! block replaced by command output | not measured | E11, E12, E13 |
| skill `disable-model-invocation: true` | a listing entry for a manual-only workflow | none; removed from listing | zero per-turn cost until `/name` | not measured | E14 |
| skillOverrides setting | listing cost of skills you did not write | settings file | per-skill state: on, name-only, user-invocable-only, off | not measured | E15 |
| skill `paths:` | a skill being offered on unrelated files | Claude touches matching files | glob relative to primary working directory | not measured | E16 |
| skill `context: fork` + `agent:` | main-context growth from a long procedure | skill invoke; runs as subagent | body becomes the subagent prompt; no conversation history | not measured | E17, E22 |
| skill `allowed-tools` | permission prompts for a known command set | the invoking turn only | grant clears at next user message; does not restrict tools | not measured | E18 |
| skill substitutions (`$ARGUMENTS`, `$N`, `$name`, `${CLAUDE_SKILL_DIR}`, `${CLAUDE_PROJECT_DIR}`, `${CLAUDE_SESSION_ID}`, `${CLAUDE_EFFORT}`) | model working out paths and arguments | skill render | string replacement before send | not measured | E19, E78 |
| skill `shell:` (bash or powershell) | choosing the interpreter for injected commands | skill render | picks the tool that runs injected commands | not measured | E20 |
| skill `hooks:` frontmatter | model remembering a per-skill check | hook events while the skill is active | hooks scoped to the skill | not measured (hook doc not in scope) | E21 |
| custom subagent (`agents` directory) | verbose work filling the main context | Agent tool or user invoke; fresh context | own system prompt, delegation prompt, CLAUDE.md, git status, preloaded skills | not measured | E22, E23, E77 |
| subagent `skills:` preload | a subagent discovering its own domain knowledge | subagent start | full skill body injected at launch, up to first 32 names | not measured | E24 |
| subagent `model:` | paying main-model rates for simple work | subagent start | alias (sonnet, opus, haiku, fable) or full ID; default is the parent's model | not measured | E25 |
| subagent `PreToolUse` hooks | model self-policing tool use | per tool call inside the subagent | hook command decides allow or block | not measured | E26 |
| subagent output scan | (safety) instruction-shaped text reaching the parent | subagent final report, before parent reads it | inserts a backslash or a `[harness: ...]` marker line; never removes text | not measured | E27, E109 |
| concurrency and depth caps | runaway delegation trees | Agent tool spawn | defaults: at least 20 concurrent, spawn depth 3; env vars override | not measured | E28, E29, E64 |
| SDK `maxBudgetUsd` | unbounded spend | query option | refuses new subagents at cap; ends with error_max_budget_usd | not measured | E30 |
| output styles | system-prompt edits per session | session start and style switch; sent every request | active style instructions added; Default adds nothing | not measured; doc says styles add input tokens | E31, E32, E108 |
| slash-command menu filter | typing a wrong command | keystrokes in the `/` menu | highlight rules on name, alias, word start | not measured | E33 |
| plugin relevance signals (`cwd`, `cli`, `hosts`, `filesRead`, `manifestDeps`) | model or user searching for the right plugin | session start (cwd); later (others) | local pattern match; suggests only, never installs | not measured; doc says no network traffic | E34, E35, E36, E93 |
| system reminders | (delivery of context) | each request; in conversation, not system prompt | CLAUDE.md, skill list, subagent list, hook additionalContext, task nudges | not measured | E37, E75 |
| Code Mode (`REPL` tool) | many round trips of tool calls | model writes one JavaScript block | one block runs commands in parallel and returns only what Claude reads | not measured | E38, E39 |
| Code Mode `PostToolUse` on `REPL` | secrets or noise in code output reaching the model | after each code run, including background and errors | hook reads tool_response; may return updatedToolOutput | not measured | E40 |
| `/goal` | model judging it is done | Stop hook after each finished turn | small model returns met, not yet met, or impossible | not measured; evaluation tokens billed extra | E41, E42, E43, E66 |
| advisor tool | model deciding when to ask a stronger model | model-chosen call at decision points | advisor model reads the full conversation and replies | not measured | E44, E45, E67, E98 |
| tool search | large tool definitions in context | session start | definitions deferred; up to 5 loaded per search; `auto:N` threshold | not measured | E46, E47, E48 |
| code intelligence plugins | reading files to find errors or symbols | after each edit; on LSP lookup | diagnostics after edits; read-only LSP symbol lookups | not measured; doc says it "can reduce file reads" | E49, E50, E102 |
| plugin loading stages | (diagnosis) why a plugin is missing | none | declared in settings, fetched to disk, loaded in session | n/a | E51 |
| session scratchpad | model writing temp files into the project | session start (if conditions hold) | per-session temp directory writable without a prompt | n/a | E52, E53, E79 |
| `/skill-doctor`, `/doctor`, `/context` | model guessing what the listing costs | user command | reports skill listing cost and unused skills; trims for CLAUDE.md | the reports are the measurement; no numbers in mirror | E54, E55 |

## 2. Mechanisms worth copying

M1. Zero-token pre-compute inside a skill. A `!` command runs at skill render and its output replaces the placeholder
before the model sees the body (E11). The inline form is a backtick-bang span; a fenced block opened by three backticks
and `!` is the multi-line form (E20). Stderr is merged into stdout under the default bash shell. Scripts beside the
skill are reachable through `${CLAUDE_SKILL_DIR}` (E78). Use it to inject the exact diff, file list or failing lines
the model would otherwise search for.

M2. Fail-closed render. A non-zero exit from any injected command aborts the whole skill; the model never sees the body
(E12, E90). To keep a check advisory, append `|| true` to the command. Exit 1 from search and compare commands is the one carve-out.

M3. Listing budget as a cost dial. The listing gets 1% of the model's context window (E9). Overflow drops descriptions
from the least-invoked skills first (E81). Per-entry text is capped at 1,536 characters (E71). Knobs: setting
`skillListingBudgetFraction`, env `SLASH_COMMAND_TOOL_CHAR_BUDGET` (fixed characters), setting
`skillListingMaxDescChars`, and skillOverrides `name-only` (E15).

M4. Behaviour on match, not on load. Three glob-scoped surfaces: rules with `paths:` (E5), skills with `paths:` (E16),
and plugin signals `cwd` and `filesRead` (E93). Plugin relevance uses only the working directory and what Claude has
read or written, with no network (E36). Subdirectory CLAUDE.md loads when Claude first touches that directory (E3).

M5. Hidden notes cost nothing. Block-level HTML comments in CLAUDE.md are removed before injection; comments inside code
blocks survive (E4).

M6. Compaction budget for skills. After compaction the most recent invocation of each skill is re-attached, keeping the
first 5,000 tokens of each, sharing a 25,000-token budget filled from the most recently invoked (E10). Older skills can
drop entirely. Put the most important instructions near the top of SKILL.md (E94).

M7. Hooks cost zero context unless they return output (E56). The return path is the only way code talks to the model
without a model turn.

M8. Subagent with a chosen payload. The only parent-to-child channel is the Agent prompt string (E23), plus preloaded
skills (E24) and CLAUDE.md (E96). Put file paths, errors and decisions in that string.

M9. Code Mode batching. One code block runs parallel commands and chains results; the transcript shows only a collapsed
Code row (E38). A PostToolUse hook can redact what the code returns (E40).

M10. Local relevance matching. Command names come from the first token of each shell command after env assignments and
sudo; compound commands record only the leading command (E34, E76). Manifest regexes are read only from manifests up to
512 KB (E35). Matches only suggest; the user confirms (E36).

M11. Done-check with a small model. /goal sends the condition and the conversation to a small model after every
finished turn (E41). A turn with background work still running is skipped (E66).

## 3. Limits and traps

L1. Descriptions are cut at 1,536 characters combined (description plus when_to_use) (E71) and dropped entirely when the
listing overflows (E81). A skill with a vague or late-keyword description is unlikely to be picked (E8).

L2. The skill body is not re-read after its first invocation (E73). Guidance that must hold for the whole task has to be
written as standing instructions, not one-time steps.

L3. allowed-tools clears at the next user message (E18). It does not restrict tools; permission rules still apply.

L4. Injected commands never prompt (E13). A deny-rule match aborts the invocation. PreToolUse hooks do not fire for
injected commands (E58). The doc also says allowed-tools is ignored in a bare-repository folder for git commands
(skills.md, "Bare repository folders"; no Q line yet, so treat as unverified until quoted).

L5. The inline `!` form is recognized only at line start or after whitespace (E59). `KEY=!`cmd`` stays literal and does not run.

L6. Output past the Bash tool's inline ceiling arrives as a file path plus a preview, not truncated text (E95). A
command the Bash tool never auto-backgrounds is killed at the 2-minute default timeout, which aborts the skill (E60).

L7. A non-fork subagent does not see the parent's conversation or invoked skills (E22), or main auto memory (E61), and
the output style does not reach it (E65). The SDK doc says the parent passes only the prompt string (E23); the CLI doc
says CLAUDE.md loads (E96). Treat restating critical rules in the prompt as required.

L8. `context: fork` does not inherit the conversation (E17); the background fork delivers its result later (E62).

L9. A subagent description set above the 15,000-token combined limit gets a startup warning, but every subagent still
loads (E63).

L10. The concurrency cap counts Agent-tool spawns only (E28); there is no cap on total spawns in a session (E64).

L11. Output styles change only the main conversation and forks; other subagents run their own system prompt (E65).

L12. The /goal evaluator cannot call tools; it judges only what Claude has already surfaced (E42). Several turns with no
tool use stop the loop and return control (E97). Check-ins come due after background work has waited 30 minutes (E88).
At most three idle check-ins per goal between prompts (E43).

L13. The advisor has no cap or force setting; timing is model-driven (E44). Each call processes the full transcript
anew and is not cached (E98). Advisor usage is billed on top of main usage (E45 context).

L14. Code Mode cannot be used with Remote Control, Claude in Chrome or computer use (E99). Code stops after
ten minutes (E39) unless backgrounded, and background code can run up to two hours (E100). Auto mode's classifier
reviews the code, not each call (E68).

L15. Tool search is not supported on Microsoft Foundry deployments on Azure (E101). It adds one round-trip per search
(E47) and loads at most five tools per search by default (E46).

L16. CLAUDE.md over 200 lines reduces adherence (E1). A subdirectory or rules file over its per-file limit is cut to its
start: 40,000 characters at a 200K window (E69).

L17. Auto memory: MEMORY.md is read only to 200 lines or 25KB (E6); topic files are not loaded at start (E7).

L18. The LSP tool is inactive until a code intelligence plugin is installed (E102).

L19. Plugin relevance never installs anything (E36). spinnerTipsEnabled=false suppresses tips and the session-start notice
(E103).

L20. A session has a scratchpad only when all hold: claude.ai sign-in, not an API key (E105); Anthropic API, not Bedrock
(E106); enableArtifact not false (E104). Scratchpad files last as long as the transcript (E53), and the OS can clear them (E79).

L21. The subagent output scan judges nothing; it only inserts a backslash or a marker (E27, E109). A tool call a report
prompts still goes through permission checks.

## 4. Gaps for the lace

G1. Skill choice is decided by the model reading descriptions. Code gap: a router that matches task words and changed
paths to skill names (paths: globs already do this for rules, E5) and injects only the winning skill, so the listing
never has to carry it.

G2. No surface hands the model "the exact files, lines and steps" for a task. Code gap: a skill whose `!` lines run
`git diff --name-only`, grep the touched symbols and print file:line hits. Each line should end in `|| true` (M2), so one
empty result does not abort the skill.

G3. /goal's done-check is a small-model call every turn (E41). Code gap: a deterministic check, such as tests passing,
returned as met or not met. Whether /goal accepts a command-based check is NOT IN CONTEXT in these docs; treat as a question.

G4. Subagent spawning is model-decided (E25 context, automatic delegation). The only code-side caps are the global count
and depth (E28, E29). Code gap: a PreToolUse hook on the Agent tool that refuses spawns below a size threshold. Whether
hooks match Agent calls is NOT IN CONTEXT in the scoped docs.

G5. The advisor fires at model-chosen points (E67). Code gap: a pre-computed signal (same error seen twice, same file
edited repeatedly) that adds "consult the advisor" text. The doc gives only the user-prompt route; no code route is stated.

G6. Skill survival through compaction is fixed by budget (E10). Code gap: a skill that writes state under
${CLAUDE_SESSION_ID} and re-reads it with a `!` line on each invoke, so nothing depends on re-attach. Whether that path
stays stable across compaction is NOT IN CONTEXT.

G7. Nothing in the mirror measures any surface. Gap: measure the listing with /skill-doctor and /context before and after
skillOverrides name-only (E54, E55). Not run here (the task said no bench runs).

G8. A subagent gets CLAUDE.md and git status at start unless omitClaudeMd is set (E107, E22). Gap: a per-subagent-type
preamble that carries only the rules that matter, written into the Agent prompt, the one channel the doc names (E23).

G9. Output styles add input tokens every request (E31, E32); Concise is the only built-in that cuts output length (E108).
Gap: no code picks a style per task type. Whether a hook can switch outputStyle mid-session is NOT IN CONTEXT.

G10. Pre-compute for CLAUDE.md. The docs show `!` injection only for skills; CLAUDE.md is static text in what is
documented. Gap: keep changing state in skills, not in CLAUDE.md. This is an inference from the absence of the feature.

## 5. Evidence (machine-checked Q lines)

Each id line is followed by one Q line: path of the mirror file, then a verbatim quote from that file.

E1
Q| <mirror>/cc/memory.md | Files over 200 lines consume more context and may reduce adherence.

E2
Q| <mirror>/cc/memory.md | Claude Code loads `CLAUDE.md` and `CLAUDE.local.md` from your current working directory and every directory above it.

E3
Q| <mirror>/cc/memory.md | Instead of loading them at launch, Claude Code loads each one once Claude reads, writes, or edits another file in that subdirectory.

E4
Q| <mirror>/cc/memory.md | Block-level HTML comments (`<!-- maintainer notes -->`) in CLAUDE.md files are stripped before the content is injected into Claude's context.

E5
Q| <mirror>/cc/memory.md | Rules can be scoped to specific files using YAML frontmatter with the `paths` field.

E6
Q| <mirror>/cc/memory.md | the first 200 lines or 25KB of `MEMORY.md`, whichever comes first, load at session start.

E7
Q| <mirror>/cc/memory.md | Claude Code doesn't load topic files such as `user_role.md` or `feedback_testing.md` at startup.

E8
Q| <mirror>/cc/skills.md | Claude Code loads a listing of skill names and descriptions into context so Claude knows what's available.

E9
Q| <mirror>/cc/skills.md | The budget scales at 1% of the model's context window.

E10
Q| <mirror>/cc/skills.md | Re-attached skills share a combined budget of 25,000 tokens.

E11
Q| <mirror>/cc/skills.md | Command output is inserted as plain text and is not re-scanned for further

E12
Q| <mirror>/cc/skills.md | A failed command aborts the entire skill invocation, not just its own placeholder.

E13
Q| <mirror>/cc/skills.md | Injected commands never prompt for permission while the skill renders.

E14
Q| <mirror>/cc/skills.md | Use for workflows you want to trigger manually with `/name`.

E15
Q| <mirror>/cc/skills.md | Use it for skills whose SKILL.md you don't want to edit

E16
Q| <mirror>/cc/skills.md | Glob patterns for the files that activate this skill

E17
Q| <mirror>/cc/skills.md | Set to `fork` to run in a forked subagent context.

E18
Q| <mirror>/cc/skills.md | The grant clears when you send your next message

E19
Q| <mirror>/cc/skills.md | All arguments passed when invoking the skill.

E20
Q| <mirror>/cc/skills.md | Shell to use for `` !`command` `` and ` ```! ` blocks in this skill.

E21
Q| <mirror>/cc/skills.md | Hook definitions as a YAML map keyed by event name, such as `PreToolUse`.

E22
Q| <mirror>/cc/sub-agents.md | A non-fork subagent's initial context contains:

E23
Q| <mirror>/cc/subagents.md | The only content you pass from parent to subagent is the Agent tool's prompt string

E24
Q| <mirror>/cc/sub-agents.md | The full content of each listed skill is injected into the subagent's context at startup

E25
Q| <mirror>/cc/sub-agents.md | By default, a subagent you define runs on the same model as the conversation that starts it.

E26
Q| <mirror>/cc/sub-agents.md | use `PreToolUse` hooks to validate operations before they execute

E27
Q| <mirror>/cc/sub-agents.md | Claude Code scans each subagent's final report before Claude reads it.

E28
Q| <mirror>/cc/sub-agents.md | By default, at least 20 subagents can run at once in a session.

E29
Q| <mirror>/cc/subagents.md | `3` layers of subagents below your main agent

E30
Q| <mirror>/cc/subagents.md | Enforces the cap in three ways: refuses to spawn more subagents

E31
Q| <mirror>/cc/output-styles.md | Claude Code sends the active style's instructions with every request.

E32
Q| <mirror>/cc/output-styles.md | A style's instructions add input tokens, though prompt caching reduces this cost after the first request in a session.

E33
Q| <mirror>/cc/commands.md | Claude Code leaves most of them out of the menu.

E34
Q| <mirror>/cc/relevance.md | Claude Code records one command name for each shell command Claude runs

E35
Q| <mirror>/cc/relevance.md | Manifest files larger than 512 KB are skipped

E36
Q| <mirror>/cc/relevance.md | Claude Code never installs the plugin automatically. The user always confirms.

E37
Q| <mirror>/cc/modifying-system-prompts.md | Claude Code sends them in the conversation, not in the system prompt

E38
Q| <mirror>/cc/code-mode.md | One piece of code can run commands in parallel, use one result in the next call

E39
Q| <mirror>/cc/code-mode.md | Claude answers after the code finishes, and the code stops after ten minutes.

E40
Q| <mirror>/cc/code-mode.md | that matches `REPL`, the tool that runs the code.

E41
Q| <mirror>/cc/goal.md | Each time Claude finishes a turn, Claude Code sends the condition and the conversation so far to your configured

E42
Q| <mirror>/cc/goal.md | It does not call tools, so it can only judge what Claude has already surfaced in the conversation.

E43
Q| <mirror>/cc/goal.md | Claude Code starts at most three idle check-ins per goal between your prompts.

E44
Q| <mirror>/cc/advisor.md | There is no setting to cap or force advisor calls

E45
Q| <mirror>/cc/advisor.md | The advisor model's own read of the conversation is not cached.

E46
Q| <mirror>/cc/tool-search.md | Up to five of the most relevant tools are loaded into context by default

E47
Q| <mirror>/cc/tool-search.md | Tool search adds one extra round-trip each time Claude searches for tools

E48
Q| <mirror>/cc/tool-search.md | until the definitions it can defer reach 10% of the model's context window

E49
Q| <mirror>/cc/code-intelligence.md | Claude gets the errors and warnings the server reports

E50
Q| <mirror>/cc/code-intelligence.md | The tool is read-only. For what Claude can look up with the tool

E51
Q| <mirror>/cc/loading.md | After you install, update, enable, or disable a plugin outside the `/plugin` panel, run

E52
Q| <mirror>/cc/claude-directory.md | and can create, edit, and read files in it without a permission prompt

E53
Q| <mirror>/cc/claude-directory.md | Scratchpad files last as long as the session's transcript

E54
Q| <mirror>/cc/skills.md | Run `/skill-doctor` to see what each of your skills costs and how often it gets used

E55
Q| <mirror>/cc/features-overview.md | Run `/context all` to see how many tokens each loaded MCP tool uses.

E56
Q| <mirror>/cc/features-overview.md | Zero, unless the hook returns output that gets added as messages to your conversation.

E57
Q| <mirror>/cc/sub-agents.md | Some main-conversation state never reaches a non-fork subagent

E58
Q| <mirror>/cc/skills.md | `PreToolUse` hooks don't fire for injected commands that run as the skill loads

E59
Q| <mirror>/cc/skills.md | The inline form is only recognized when `!` appears at the start of a line or immediately after whitespace.

E60
Q| <mirror>/cc/skills.md | When the command is one the Bash tool never auto-backgrounds, Claude Code kills it at the timeout.

E61
Q| <mirror>/cc/memory.md | The main conversation's auto memory isn't loaded into

E62
Q| <mirror>/cc/skills.md | you keep working while it runs, and its result arrives in your conversation when it completes.

E63
Q| <mirror>/cc/sub-agents.md | Keep descriptions brief: Claude Code shows a startup warning when your subagents' combined descriptions pass

E64
Q| <mirror>/cc/sub-agents.md | There's no limit on the total number of subagents Claude can spawn over a session.

E65
Q| <mirror>/cc/sub-agents.md | a subagent runs its own system prompt, so your

E66
Q| <mirror>/cc/goal.md | If a subagent or a background shell command is still running when a turn ends, Claude Code skips the evaluation for that turn.

E67
Q| <mirror>/cc/advisor.md | Claude calls the advisor at decision points rather than on every turn

E68
Q| <mirror>/cc/code-mode.md | In auto mode, the classifier reviews the code that makes the request

E69
Q| <mirror>/cc/memory.md | **200K context window**: 40,000 characters

E70
Q| <mirror>/cc/features-overview.md | Full content of each CLAUDE.md file that loads at session start (managed, user, and project levels).

E71
Q| <mirror>/cc/skills.md | truncated at 1,536 characters in the skill listing to reduce context usage

E72
Q| <mirror>/cc/skills.md | adds to your context on every turn, whether or not Claude ever uses it.

E73
Q| <mirror>/cc/skills.md | Claude Code does not re-read the skill file on later turns

E74
Q| <mirror>/cc/features-overview.md | By default, descriptions load at session start and full content loads when used.

E75
Q| <mirror>/cc/modifying-system-prompts.md | System reminders are messages Claude Code adds to the conversation during a session

E76
Q| <mirror>/cc/relevance.md | Compound commands contribute only their leading command

E77
Q| <mirror>/cc/features-overview.md | The agent's own system prompt, not the Claude Code system prompt

E78
Q| <mirror>/cc/skills.md | Claude Code substitutes `${CLAUDE_SKILL_DIR}` and `${CLAUDE_PROJECT_DIR}` in two places

E79
Q| <mirror>/cc/claude-directory.md | your operating system can also clear it, such as on restart

E81
Q| <mirror>/cc/skills.md | Claude Code drops some descriptions to fit the listing's character budget

E82
Q| <mirror>/cc/tool-search.md | Tool search is on by default, with the exceptions listed in

E88
Q| <mirror>/cc/goal.md | Once background work has kept the goal waiting for 30 minutes, a check-in is due.

E90
Q| <mirror>/cc/skills.md | Claude never sees the skill content for that invocation.

E93
Q| <mirror>/cc/relevance.md | Glob patterns matched against the paths of files Claude has read this session

E94
Q| <mirror>/cc/skills.md | put the most important instructions near the top of

E95
Q| <mirror>/cc/skills.md | arrives as a file path plus a short preview, not truncated text

E96
Q| <mirror>/cc/sub-agents.md | including `~/.claude/CLAUDE.md`, project rules, `CLAUDE.local.md`, managed policy files

E97
Q| <mirror>/cc/goal.md | without making progress (no tool use for several turns in a row)

E98
Q| <mirror>/cc/advisor.md | Each advisor call processes the full transcript anew

E99
Q| <mirror>/cc/code-mode.md | you can't use [Remote Control](https://code.claude.com/docs/en/remote-control.md)

E100
Q| <mirror>/cc/code-mode.md | you can keep talking to Claude, and the code can run for up to two hours

E101
Q| <mirror>/cc/tool-search.md | Tool search isn't supported on Microsoft Foundry

E102
Q| <mirror>/cc/features-overview.md | The LSP tool is inactive until you install a

E103
Q| <mirror>/cc/relevance.md | The spinner tip and the session-start notification both stop appearing when the user or project sets

E104
Q| <mirror>/cc/claude-directory.md | A session has a scratchpad only when all of these hold:

E105
Q| <mirror>/cc/claude-directory.md | You're signed in with a claude.ai account rather than an API key

E106
Q| <mirror>/cc/claude-directory.md | The session uses the Anthropic API, not Amazon Bedrock

E107
Q| <mirror>/cc/sub-agents.md | To launch one of your own subagents without the user, project, and local CLAUDE.md files

E108
Q| <mirror>/cc/output-styles.md | The Concise style does the opposite by instructing Claude to keep responses short by default.

E109
Q| <mirror>/cc/sub-agents.md | the scan prepends a line starting with `[harness: subagent output matched

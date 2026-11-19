# Briefs for the read-only analysts (wave 1)

You are one of about 26 analysts on Max's Windows PC (Git Bash). Two Claude Code plugins are being merged
into one leaner tool. Do ONLY the task whose ID you were given.

## Names and paths
- TE = tokeneconomizer. Plugin: C:/Users/Max/.claude/plugins/cache/tokeneconomizer/tokeneconomizer/0.1.0
  State: C:/Users/Max/.tokeneconomizer
- CV = caveman. Plugin: C:/Users/Max/.claude/plugins/cache/caveman/caveman/4.1.0
- TO = token-optimizer (a neighbour, not being merged).
  Plugin: C:/Users/Max/.claude/plugins/cache/alexgreensh-token-optimizer/token-optimizer/5.13.71
  Data: C:/Users/Max/.claude/plugins/data/token-optimizer-alexgreensh-token-optimizer ;
        C:/Users/Max/.claude/token-optimizer ; C:/Users/Max/.claude/_backups/token-optimizer
- Transcripts: C:/Users/Max/.claude/projects/<project-folder>/**/*.jsonl
- GM = GithubMaster checkout: C:/GithubMaster/.claude/worktrees/graphify-meaning-storage-design-df8efc
- OUT = C:/Users/Max/AppData/Local/Temp/claude/233f0306938c1df5/84eac287-d278-444a-a20f-8ea23c3bcc45/scratchpad/xp

## RULES (all tasks)
1. Read-only. Never edit, install, commit, or execute any plugin hook, installer or plugin program, unless
   your task names one exact command you may run. Open SQLite read-only (uri "file:...?mode=ro").
   The only file you may write is OUT/<your ID>.md.
2. Evidence. Every claim cites path:line, or the exact command and its output. Every count comes from a
   script whose code you include, never by eye. What you cannot determine is written UNKNOWN with the
   reason. Never guess. A tool's own claim about itself is a claim, not a fact: label it CLAIMED.
3. Privacy. Never print secret values (any key whose name contains KEY, TOKEN, SECRET, PASSWORD, AUTH):
   print the key name and "<redacted>". Do not copy conversation content from transcripts: names,
   counts and at most the first 60 characters of a repeated template. No network use.
4. Write plain English, whatever terse or caveman mode may be injected into you at start.
5. Bash: a hook may refuse a command and show an `rtk ...` rewrite; reissue exactly that rewrite.
   Prefer Read/Grep/Glob. For scripts use: python -B - <<'EOF' ... EOF
6. Final reply, at most 150 words: the 3 to 5 facts that most matter for deciding what to keep or drop,
   the path of your output file, and the model ID your harness reports for you (or UNKNOWN).

## HAIKU TASKS

### H01 TE file map
For every file in the TE plugin: relative path, bytes, one line on its role. Say which files Claude Code
itself loads (read .claude-plugin/plugin.json, hooks/hooks.json, the root hooks.json, slash-commands/) and
which exist only for other hosts (codex, cursor, copilot, opencode, pi, hermes, antigravity). Byte totals
for "loaded by Claude Code" versus "other hosts". Two hooks.json files exist: which one does Claude Code
use, and do they differ (diff them)?

### H02 TE state census
C:/Users/Max/.tokeneconomizer: tree two levels deep with file counts and bytes; full content of
config.json; structure of index.json (keys, number of repos, their paths); for each folder under repos/:
files, sizes, and every counter readable from JSON (sessions observed, facts learned, tools proposed or
applied, loop redirects) with key names quoted; errors.log: line count, date range, distinct messages
with counts; bin/: names, sizes, text script or compiled binary, first line if text; sessions/ and
hosts/: counts, sizes, one sample's key names. State plainly whether the state shows TE has EVER injected
a fact, applied a tool prune, or issued a loop redirect in any repo.

### H03 CV loaded surface
Read .claude-plugin/plugin.json. By script list every skill (skills/**/SKILL.md), command
(commands/*.md, commands/*.toml) and agent (agents/*.md): name, path, `disable-model-invocation`,
byte length of `description`, file bytes. Skills also exist under plugins/caveman/skills/: does Claude
Code load that copy too, and are the copies byte-identical (hash)? Totals: descriptions shown to the
model and their summed bytes, split into (a) terse-output modes and formats, (b) coding-workflow skills,
(c) Caveman Cloud / gateway / measurement. List the hook commands in plugin.json and the script each runs.

### H04 CV folder roles and reachability
For each top-level folder of the CV plugin: files, bytes, one or two lines on what it is from its own
README or package.json (cite). Reachability from a Claude Code session: start from
.claude-plugin/plugin.json (its hooks run src/hooks/*.js) and the skills/commands/agents folders; grep
for imports, requires and paths pointing into other folders; mark each folder REACHED (cite), NOT
REACHED, or UNKNOWN. Byte total REACHED versus NOT REACHED. Does a .mcp.json or `mcpServers` entry start
any server for Claude Code?

### H05 CV state and records
Read src/hooks/*.js and what they require; list every path they read or write (flag, stats, config) with
path:line. Do NOT run them. Look at those locations on disk: exists, size, modified time, content
summary. For any stats record: sessions recorded, date range, fields, totals of every numeric field (by
script). The currently saved mode and the default mode. State what the stats record does and does not
measure (output tokens only? estimate or count?), quoting the code that computes it.

### H06 transcript tool census
First list project folders with .jsonl counts and bytes. Learn the schema from a few lines (assistant
messages hold content blocks of type "tool_use" with "name" and "input"). Over ALL projects and
separately for folders whose name contains "GithubMaster": (a) tool_use by tool name; (b) for "Skill",
by skill name; (c) for "Agent"/"Task", by subagent_type and model; (d) user messages that are slash
commands, by command name. Extract every entry belonging to caveman (names containing "cave"),
tokeneconomizer or token-optimizer, with counts and distinct sessions. Report sessions and assistant
turns scanned, and lines that failed to parse.

### H07 transcript token shares
Assistant entries carry message.usage (check real key names: input_tokens,
cache_creation_input_tokens, cache_read_input_tokens, output_tokens). De-duplicate by message id (count
each id once, last occurrence). For all projects and for "GithubMaster" folders: sessions, assistant
messages, sum of each token kind, each kind's share of the total, and the output share when cache reads
are excluded. Per-session median and 90th percentile of each kind; median output tokens per assistant
message. Raw token counts only, no prices. Report parse failures and entries lacking usage.

### H08 TO data census
The three TO data locations: tree two levels deep with counts and bytes; 15 largest files; counts by
extension. Every SQLite database: tables, row counts, columns, date range of timestamp columns. Every
JSON/JSONL that looks like a ledger, log or config (names containing savings, stats, trend, usage,
config, events, decisions, quality): top-level keys or one record's shape, record count. Name the files
most likely to hold "tokens saved" figures and the config saying which features are on. Only sum
obviously named numeric columns and say exactly which.

### H09 settings census
Read C:/Users/Max/.claude/settings.json (+ settings.local.json), plugins/installed_plugins.json, and
.claude/settings.json (+ .local) of C:/GithubMaster, C:/autotrade.2, C:/brain, C:/Autotrade,
C:/Autotrade.3 where they exist. Report: (a) enabledPlugins as a table plugin x place; (b) every
user-level hook (event, matcher, command) and statusLine; (c) outputStyle if set; (d) env variable
NAMES related to caveman, tokeneconomizer, token optimizer, RTK, compaction, context window; (e) for
CV, TE, TO: version, install path, scope. List CLAUDE.md/AGENTS.md/rules files in those repo roots that
mention caveman, tokeneconomizer or token optimizer (path:line).

### H10 GithubMaster rules census
In GM, quote with path:line: (a) README.md: piece layout `loadout/<kind>/<thing>/<thing>.<variant>/`,
the kinds, "docstring is the documentation", "a variant holds only what differs", what guards
GithubMaster runs on itself; (b) each README.md under loadout/, one line; (c) config/checks.txt and
config/twins-allowed.txt; (d) deny rules in .claude/settings.json; (e) each file in
"C:/Program Files/ClaudeCode/sacred/": name, two-line summary, and in full any rule about where a new
file or folder is allowed and who decides; (f) from loadout/guards/layout/guard.py and
loadout/guards/dupes/dupes.graph/dupes_guard.py: when a new file is refused (docstrings, refusal
messages); (g) from workshop/bench/benchGHM.py's docstring: what a piece needs for the bench
(install.py, selftest, EXPECT). End with a checklist: what a new kit folder must contain, what gets it
refused.

### H11 TE status per repo
You MAY run exactly this report command and nothing else from the plugin:
`"C:/Users/Max/.claude/plugins/cache/tokeneconomizer/tokeneconomizer/0.1.0/scripts/te" --cwd "<repo path>" status`
Read C:/Users/Max/.tokeneconomizer/index.json for the repos TE knows. For each whose path exists, run
the command and paste the output (shorten the long `proposed tools:` list to a count plus five names).
One table: repo, sessions folded, effective tokens, plugin overhead, microskills on/off and facts
injected, toolprune mode and tools applied, loopguard mode and redirects/turns. Totals, and one line:
how many facts ever injected, tools ever pruned, loop redirects ever issued.

### H12 skill-list bytes of every enabled plugin
enabledPlugins from the user settings, then GithubMaster's overrides (C:/GithubMaster/.claude/settings.json
and .local). Install paths from installed_plugins.json. For each plugin enabled for GithubMaster: SKILL.md
files, commands/*.md, agents/*.md; parse frontmatter; count each distinct `name` once; list
`disable-model-invocation: true` entries separately. Per plugin: skills, commands, agents, model-visible
entries, summed description bytes, summed name bytes; grand total and shares. Compare with earlier
measurements and explain differences: caveman 4,649 bytes over 24 entries; token-optimizer 1,294;
tokeneconomizer 1,310. Also user-level skills under C:/Users/Max/.claude/skills (name, description bytes).

## SONNET TASKS

### S01 TE README: the mechanisms
Read the TE README.md in full (about 60 KB). Mechanism table: for each mechanism (microskills, toolprune,
loopguard, repomap, modes, shadow, history import, session folding and metering, per-host adapters, any
other): hook event that triggers it; what it reads; what it writes into the session (shape and stated
size) or blocks; config flag and default; the benefit CLAIMED with its number and how the README says it
was measured (quote, path:line); the README's own stated cost. Then every quantitative claim as a row:
claim, where, method stated or NONE. Then the README's own caveats.

### S02 TE engine trace
KNOWN FROM H02: C:/Users/Max/.tokeneconomizer/bin/te is a 205-byte shell shim that execs
C:/SLOPGITREPOS_andOtherpeoplesFormats/TokenEconomizer-main/TokenEconomizer-main/plugin/scripts/te .
The engine's real source is therefore under C:/SLOPGITREPOS_andOtherpeoplesFormats/TokenEconomizer-main/
(read it there; say whether it is the same version as the plugin cache copy). Also explain, from the
code, what `untool_applied`, `nudges`, `injected_chars`, `overhead` and "sidecall" mean, and what the
three errors.log lines "sidecall claude: no reply (timed out after 180s)" tell us about a model call TE
makes on its own (when, which model, what it costs, where that cost is recorded).
Read scripts/te-hook, scripts/te, scripts/te_bootstrap.py, hooks/hooks.json, lib/*, and what is in
C:/Users/Max/.tokeneconomizer/bin. If the engine's source is on disk, read it; if it is a compiled
binary, report size and type and stop (no execution, no decompiling beyond listing obvious strings such
as config keys and URLs). For each hook event: process chain; stdin it reads; what it can print back
(additionalContext, systemMessage, block); timeouts; what it writes to state; any URL or socket;
behaviour when the engine is missing (where does bootstrap fetch from, is there an integrity check).
Windows specifics.

### S03 CV hooks deep read
Read src/hooks/*.js and what they require. Per hook (SessionStart, SubagentStart, UserPromptSubmit,
SessionEnd): what it prints into the session for each mode (off, lite, full, ultra, wenyan/megacave and
any other); the source file of each mode's rule text and its bytes; how the mode is chosen and saved;
how `/caveman` commands and "stop caveman" are detected; default mode on a fresh install; what the
subagent variant injects; what the stats hook records and how savings are computed (quote the formula);
any network call. By script, without running hooks: bytes injected per session start and per prompt, per
mode.

### S04 CV skills deep read
Read every SKILL.md under the top-level skills/ (ignore the copy under plugins/). Per skill: name, file
bytes, description bytes, model-invocable or not, its job in one line, what it tells the model to do,
external service needed, cluster label. Clusters: skills that say the same thing at different strengths
(caveman / ultracave / megacave: quantify shared rule lines by script); generic coding-workflow skills
(lean-build, surgical-patch, safe-refactor, migration, investigate-first, verify-and-stop); Caveman
Cloud skills. Per cluster: the smallest subset keeping every distinct behaviour, and the bytes dropped.
Quote each skill's own statement about token savings with path:line.

### S05 CV subsystems
mem/, shrink/, mcp/, browse/, agents/, integrations/, extension/, proxy/, engine/, packages/: what each
does (README/package.json, cite), how it is meant to be activated, and whether it IS active on this PC:
check C:/Users/Max/.claude/settings.json and C:/Users/Max/.claude.json for MCP servers or hooks pointing
at it (no secrets), and `where caveman`, `where cavemem` on PATH. For agents/*.md (cavecrew-investigator,
-builder, -reviewer): the output format each imposes and its stated purpose. Per subsystem: its CLAIMED
token effect with the quote and stated method, or NONE.

### S06 CV evidence triage
Find every quantitative claim about savings or quality in CV's README.md, docs/, evals/, benchmarks/,
skills/*/README.md (grep %, "tokens", "saved", "fewer", "benchmark"). Per claim: text, path:line, what was
measured (output tokens? total cost? which model, which tasks), whether the raw data or script behind it
is on disk (path), and a bin: DATA-PRESENT (raw results on disk agree: check by script), DATA-ABSENT,
CONTRADICTED, or UNSTATED-METHOD. No credit for the tool's own say-so. Report every place CV's own docs
warn that savings are small or noisy.

### S07 TO hooks and features
Read TO hooks/hooks.json, hooks/*.py, and the scripts they dispatch to under
skills/token-optimizer/scripts/ (read_cache.py, refetch_guard.py, codemap_hint.py; in measure.py only the
functions the hooks call: checkpoint-trigger, dynamic-compact-instructions, compact-capture,
quality-cache; find them by grep). Per hook event: what it does, what it can print into the session
(templates with byte lengths), what it can block, the flags or env vars that switch it and their
defaults. List every TO feature (read cache, code map, bash compression, loop detection, checkpoints,
quality score, delta reads, any other): default on/off, implementing file. Mark features doing the same
job as TE's (microskills, toolprune, loopguard, repomap) or CV's (terse output, compress, stats).

### S08 TO savings record
Max asked for this record to be read. Find where TO writes savings (grep "saved", "savings",
"tokens_saved", table names in the plugin's scripts) and read the ledgers in the three data locations
(read-only). Report: ledgers, schema, totals by feature and by project (script), date range. For each
savings figure say MEASURED (difference of two observed counts) or ESTIMATED (formula or assumed ratio),
quoting the code path:line that computes it. TO's own recorded overhead, if any. GithubMaster-specific
numbers separately if a project field exists.

### S09 hook-injected context in transcripts
Find the entries that carry hook output added to the model's context (types such as "attachment",
"hook_additional_context", "hook_success", or text starting "[Token Optimizer]", "Caveman mode", "RTK is
on", "WHAT ALREADY EXISTS HERE", "TokenEconomizer"; inspect the schema first). By script, per source
(caveman, tokeneconomizer, token-optimizer, RTK, graphify map, superpowers, other): occurrences,
distinct sessions, total bytes, mean bytes per occurrence, split by hook event if recorded; for
GithubMaster folders and for all projects. Only the first 60 characters of each distinct template.

### S10 caveman modes in practice
Per session, determine whether a caveman mode was active (the mode tracker's injected line, or
/caveman, /caveman:ultracave, /caveman:megacave, "stop caveman", "normal mode"). By script: sessions
with any caveman mode versus none; for each group, median output tokens per assistant message and per
session, and assistant text bytes per turn (text blocks only). Report group sizes. This is
observational and confounded by task: say so, and claim no causal saving. Also the share of CJK
characters in assistant text for megacave sessions, as a check the mode was really on.

### S12 GithubMaster's existing pieces against the jobs
In GM read loadout/kits/*/*/ (plugins.lean, rtk.base, compact.base, subagents.base, skills.base,
memory.base, settings.base, deny.base, graphify.*), workshop/bench/benchGHM.py (measure(), skill_lists(),
run_hooks()), workshop/maps/PIECES.md, workshop/bench/STACKS.md. For each job say which existing piece
does it (path:line) or NONE: (1) switch off unused plugins per repo; (2) cut skill-list bytes; (3)
filter shell output; (4) terse reply style; (5) prune the tool list; (6) detect a looping session; (7)
inject learned repo facts at start; (8) tell subagents what the session knows; (9) keep what matters
through compaction; (10) measure a piece's start cost and hook time; (11) measure whether a piece is
used. Quote how plugins.lean decides which plugins to switch off. End with the jobs that have NO
existing piece.

## OPUS TASKS

### O01 what leaves the machine
The code paths Claude Code actually runs for TE (scripts/te-hook and the engine it starts) and CV
(src/hooks/*.js), plus what CV's skills instruct the model to send out (caveman-compress, caveman-setup,
caveman-discover, caveman-evidence-review, caveman-manage, caveman-optimize, caveman-learn). Per path:
what data leaves the machine, to which host, on what trigger, by default or only on an explicit
command (path:line). What each stores locally about sessions (prompts? transcript text?) and whether it
is ever pruned. TE's bootstrap: download source and integrity check. Verdict per path: NO EGRESS FOUND
(with coverage: which files you read) / EGRESS ON COMMAND / EGRESS BY DEFAULT.

### O02 failure modes of the active hooks
For each hook TE and CV register with Claude Code: what happens when bash, node or the engine is
missing, slow or failing on Windows (exit codes, timeouts); whether it can block a session or a tool
call; whether it runs on every tool call and what its cheapest path is (cite the early exits); what can
go wrong with two sessions at once (locks); real failures in C:/Users/Max/.tokeneconomizer/errors.log
(counts by message). Do not execute hooks and do not invent millisecond figures: describe cost by the
process chain (how many processes each event starts). Output a table hook x failure x consequence x
evidence, then the three sharpest edges.

## ADDED SUBJECTS (Max, mid-mission: megacave and his own protocols join the cross)

### H13 tokens per character, by script (haiku)
From transcripts, take assistant messages whose content holds ONLY text blocks (no tool_use, no thinking
or redacted_thinking). For each: output_tokens (from message.usage), text characters, UTF-8 bytes, and the
share of characters in CJK ranges. De-duplicate by message id. Buckets: CJK share 0%, 0-20%, 20-50%,
over 50%. Per bucket: count, median and quartiles of tokens per character and tokens per UTF-8 byte.
Report the model name field per bucket (counts by model). State the confounds plainly. This is the only
local measurement of what a Chinese-character reply costs in real output tokens.

### S13 megacave and the other modes (sonnet)
In the CV plugin read skills/megacave/ (SKILL.md, README.md), skills for ultracave and caveman,
commands/megacave.toml, ultracave.toml, caveman.toml, and the rule text each mode injects through
src/hooks. Report: each mode's rules side by side; which rules are shared (by script); what each says
about its own savings (quote, path:line). Then search evals/, benchmarks/, docs/ and tests/ for any
measurement that separates the modes (token counts per mode, wenyan versus English): give the numbers,
the method, the model, and the data path; if none exists say NONE FOUND and list what you searched.

### S15 TE evidence triage (sonnet)
TE's full project is at C:/SLOPGITREPOS_andOtherpeoplesFormats/TokenEconomizer-main/TokenEconomizer-main
(241 files, about 6.2 MB: tokeneconomizer/ package, experiments/, tests/, docs/, scripts/). Find every
quantitative claim about savings, overhead or accuracy in its README.md, docs/ and experiments/. Per
claim: text, path:line, what was measured (which tokens, which model, which tasks, how many runs),
whether the raw data and the script behind it are on disk (path), and a bin: DATA-PRESENT (check the
raw results by script against the claim), DATA-ABSENT, CONTRADICTED, UNSTATED-METHOD. No credit for the
tool's own say-so. List the experiments/ folder's contents with one line each and say which mechanisms
(microskills, toolprune/untool, loopguard, repomap, sidecall) each experiment tested and what it found.
Report every caveat the project states about its own results.

### S16 TE mechanisms in code (sonnet)
In C:/SLOPGITREPOS_andOtherpeoplesFormats/TokenEconomizer-main/TokenEconomizer-main/tokeneconomizer/
read the modules that implement: microskills (learning and injecting repo facts), toolprune/untool
(proposing and applying a tool deny list), loopguard (nudges, aborts, "envelope"), repomap, the
"sidecall" (a model call TE makes itself), session folding and the ledger, modes and shadow mode. Per
mechanism, from code (path:line): the hook event that drives it; exactly what it adds to or removes
from the session (text templates with byte lengths; where a tool deny list is written and in what
form); the thresholds and defaults; what it costs (model calls, tokens recorded as overhead); how it
decides it helped. Give module sizes in lines and the share of the package each mechanism takes. Say
which mechanisms are on by default and which were switched off on this PC (config: microskills=off,
repomap=off, toolprune=auto, loopguard=nudge), and where that config lives.

### S14 Max's protocols as cross subjects (sonnet)
Corpus: C:/SLOPprotocols (every folder, including "Protocolsforrunning - Copy", Claudeprojects,
FromGithubMaster; skip .git). (a) Find the measured pilot behind KERNEL's size law (look for
protocol_eval_pilot_2026-08-27 and any evaluation tables): quote the numbers for gain over control by
protocol size, "+14 over control", "gains flatten by ~6KB", and the protocol-tax finding, with
path:line; if the pilot file is absent say so and list the files that cite it. (b) From
KERNEL_PROTOCOL_v0.1, SPARK_PROTOCOL_v0.1, COUNTERWEIGHT_PROTOCOL_PORTABLE, LOADOUT_CARD_v0_1,
GOAL_DRIFT_DETECTOR, PROTOCOL_RENT_LEDGER, THE_LIVING_PROTOCOL_v1 (rules 5.3-5.5), extract every rule
about spending fewer words or tokens, size limits, invisibility of apparatus, or a rule paying rent:
rule text, path:line, and the receipt it cites. (c) Grep the whole corpus for caveman, megacave,
tokeneconomizer, token optimizer, "terse", "compress": report every hit (path:line, 80 characters), so
nobody claims the corpus never touched this. (d) List what FromGithubMaster/OPEN_SUBJECTS.md leaves
open that bears on token cost or on GithubMaster pieces.

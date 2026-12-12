# 22 The great loadout: 888+ skills used without paying for 888, in waves

Mission from handoff `perm handoffs/2026-11-24_2230_012R3Cnd_...great-loadout.md`. Max's ruling: skills are not
installed; each is reverse engineered (throwaway install, real task, bench, write the one mechanism, remove).
Files for this ticket: `22-loadout/`.

## Wave 1 (2026-11-25): foundations. Each item has a receipt
| Part | Result | Receipt |
|---|---|---|
| lean-long at start | setup script failed at build (clone was pre-PR-15 master, no `--local`); applied by hand; 2 hook false alarms in multi-repo folders fixed (PR 18) | resume hooks: `RTK is on`, graph silent |
| catalogue, ours | 2,552 skills in `brain/skill-library` (~510 imported MIT/K-Dense, ~2,040 ours) | `ls brain/skill-library/*/SKILL.md` |
| catalogue, found | 15 repos -> 8,418 unique skills; 4,983 copyable; 23 held for secret-like strings, 1 for network at load | `brain/skills-extras/found/catalogue.tsv`, `harvest.py --selftest` |
| the lamp | `librarian/find.py` ranks ours + found in ~1 s; no dilution: ours top-8 64/80 with and without found | brain PR 7 |
| connectors | 7 on the account; only Gmail connected (not loaded in this chat); GitHub, Claude Docs, remote-session MCPs live | ListConnectors |
| graphify MCP | `.mcp.json` points at `C:/Users/Max/...python.exe`: it can never start on Linux/cloud | `.mcp.json` |
| ask the graph vs grep | 10 real lookups: right on 9/9 that exist; 11.2k chars vs 31.6k (-65%); grep smaller only for rare names (3/10) | table below |
| every variable | 483 levers read from the binary itself (311 env by keyword + lean-long's + 14 settings); lean-long sets 20; 8 have verdicts; 475 untested | `22-loadout/levers.py`, `levers.tsv` |

### Ask the graph vs grep (chars of output an answer costs; `graphify explain X` vs `grep -rnw X --include=*.py`)
| Symbol | Graph | Grep | Grep hits / files |
|---|---|---|---|
| holds_repos | 683 | 248 | 2 / 1 |
| stale | 738 | 3,988 | 28 / 12 |
| alive | 742 | 680 | 6 / 3 |
| merge | 3,112 | 11,319 | 86 / 56 |
| load_index | 36 (none) | 0 (none) | right: it lives in brain |
| rebuild | 764 | 10,298 | 69 / 23 |
| aim | 570 | 639 | 5 / 3 |
| apply_local | 766 | 574 | 6 / 1 |
| check_gate | 1,563 | 413 | 4 / 2 |
| dupes_guard | 2,223 | 3,490 | 29 / 14 |
Rule found: ask the graph when a name is common (>10 grep hits); grep when it is rare. Not yet a bench row
(chars, not billed tokens; one session).

## Wave 2 (2026-11-25): every skill read for its mechanism. CUT as a verdict tool
`brain/skills-extras/found/mechanism.py` -> `reverse-log.tsv`: 10,970 rows (ours 2,552 + found 8,418; 3,435 found are
catalogue-only, "unread"). Scored by a separate session, blind, on 40 random skills: 9/40 agree (chance is 8/40);
17/40 after tuning on those same 40 (optimistic). The scorer itself called 10/40 hard. Kept only to pick candidates.

## Wave 3 (2026-11-25): the lamp race, 5 v 5 (E0's rule), haiku, task t3 (count merge callers; truth 43)
| Arm | Right | Median list $ | Mean list $ | Turns |
|---|---|---|---|---|
| none | 5/5 | 0.0057 | 0.0071 | 7 5 5 4 7 |
| lamp: one CLAUDE.md line, find.py over ours + found (11k) | 4/5 (one said 46) | 0.0039 (-32%) | 0.0042 (-41%) | 4 3 4 4 3 |
| 60 installed | 5/5 | 0.0069 (+21%) | 0.0066 | 7 6 4 3 6 |
Reading: the lamp still saves with 8,400 found skills behind it (fewer turns); per RIGHT answer -26% by mean.
Installing 60 still costs. Limits: one short task that needs no skill; one model; the lamp's wrong answer is a
miscount, not a lamp fault, until shown otherwise. Next: a task only a found skill solves, sonnet, a long session.

## Connectors (2026-11-25): 135 read; 3 sure uses, 4 to test
Read: the account's 7 + ~128 from 16 directory searches (description + tools). Sure: GitHub (live), graphify
(below), claude-code-remote (parallel bench sessions). To test: Parallel Search, Exa, Lacuna Research / alphaXiv,
Notion or Drive only if Max's notes live there. Context7 already COSTS (ticket 17). The rest: no task here.

graphify in the cloud, fixed (piece `loadout/kits/find/graphify/graphify.cloud`): two causes, `.mcp.json` names
Max's Windows python and the cloud graphify had no `mcp` extra. The piece registers one server per repo in local
scope (~/.claude.json: no approval prompt; project `.mcp.json` servers stayed "pending approval" even when
`enabledMcpjsonServers` named them). `claude mcp list`: graphify-githubmaster and graphify-brain Connected; a live
`get_node holds_repos` answered in-session. Setup script updated (installs `graphifyy[mcp]`, runs the piece with
`--build`): unproven until a fresh container starts, and the piece reaches master only when PR 18 merges.
Stray: `/home/user/.mcp.json` from the first try (untracked; deleting it is deny-ruled; harmless).

Connector test plan (once Max connects them): the same 10 real lookups each way, chars returned and turns, as
the graph table above. Parallel `web_fetch` vs the web-fetch helper on 10 URLs from the allowed hosts;
Exa `get_code_context` vs a docs fetch on 10 library questions; Lacuna/alphaXiv vs fetching the arXiv PDF on
10 paper questions from the wayfinder tickets. A winner then gets a 5 v 5 bench row.

## Wave 4 (2026-11-25): C++ as the lens, ~330 of Max's files mined, 14 outside sources, two crossbreeds
Read: the C++ protocol files in `brain/protocols/harnesses` (no C++ source exists in either repo); three helpers
read ~330 of Max's protocols, harnesses, saved prompts and memory skills (tables: `22-loadout/mine-1..3.md`;
each says which files were read whole and which by slice or keyword). Exa is connected but out of credits
(402): untested.

The C++ map (idea -> session):
| C++ | Session | Where it already lives |
|---|---|---|
| precompiled header (included by every unit) | the fixed prefix re-read every turn | Max's size law (flat at 6 KB, cost x2 by 50 KB) |
| translation units + linker | short sessions + a handoff | Max's D201 (hand off at 180k), protocol 26 snapshot + addenda |
| headers, not bodies | signatures, not files | graphify (now live in the cloud), aider repo map, repomix --compress, Serena |
| include guard | read once | reads.once (measured: COSTS) |
| one definition rule | one copy of each fact | dupes guard |
| zero overhead: pay for what you use | dark skills, deferred tools | the lamp (-32%), ENABLE_TOOL_SEARCH |

Measured on this session's own transcript (split.py replays, list-price ratios):
- the fixed prefix: this cloud chat starts at 82,476 tokens; a bench `claude -p` session in the same repo at
  36k (44k with 60 skills: +136 each, E6 again); my helpers started at 51-55k. Re-reading the prefix was 29% of
  this session's cost (22% if a cache read is 0.05x). A skeptic traced the extra 46k: the remote-session tools'
  schemas (59 tools, ~140k chars, ~32k tokens) and the remote-environment prompt; repo files explain ~0. That is
  platform-set: no setting found yet moves it.
- separate compilation: fresh start with a 3k handoff and 15k re-read: best fixed threshold -11%; the ski
  rule -13%; with a start 46k smaller -38%, 60k smaller and a split at 80k -45%. Short sessions: never split.
These are a model of real turns, not a race. A 5 v 5 race of a long task, told vs not told, is next.
CORRECTED by a skeptic (a separate session told to refute, 2026-11-25): this session's cache writes were all the
1-hour tier (2x, not 1.25x) and its helpers were left out. Re-priced (split.py now prices each write tier and
takes `--helpers`): ski rule -9% lead only, -5% with helpers; 46k smaller start + ski, helpers counted, -20%
(was -38%). Helpers were 39% of this session's whole spend (3.13M of 8.0M units): agent count is a lever as big
as the prefix (Max's mined rule, trailofbits row).

Crossbreed 1 built: `loadout/kits/limit/budget/budget.fresh` (ski rental from the web, D201 + token_usage_guide from
Max, split.py from this session): a Stop hook tells the owner once when a fresh session has become cheaper.
Selftest ok; installed in this session's folder; replayed it would have spoken at turn 60 (152k context).
A second skeptic found 4 defects, all fixed: a missing hook file made python exit 2 (a Stop hook's "block"; the
command is now guarded), an unwritable mark repeated the line every reply (now silent), no `from __future__
import annotations` (Python < 3.10), and the fresh start was priced at 1.25x (now the transcript's real tier).
Its reset after a /compact differs from split.py's and is not yet replayed on a real /compact.
Crossbreed 2, next: the prefix diet. What fills the cloud chat's extra ~46k (the remote-session tools'
descriptions, connector notes, the skill listing) is set by the platform, not by settings found so far; the
levers map lists the candidates. Max's own top picks from the mining: snapshot + addenda handoff (cache-stable
body), agent count as the cost lever (one checklist agent matched a 1.07M pipeline at 198k), look-up-not-read
with a `wc -c` gate, the usage_hooks read cap + batch nudge.

Sources (web): aider repo map (aider.chat/2023/10/22/repomap.html; deepwiki Aider-AI/aider 4.1; NousResearch
hermes-agent issue 535); repomix code-compress (repomix.com/guide/code-compress); Serena evaluation
(oraios.github.io/serena); Microsoft "compare inclusion methods" (learn.microsoft.com/cpp/build); Wikipedia
"Modules (C++)"; Computing for Geeks tool benchmark (20-43%); wearedevelopers 6 tools; Chroma context rot
(research.trychroma.com/context-rot); Anthropic prompt caching + pricing (platform.claude.com); Claude blog
"Maximizing the value of your Claude Code sessions"; LLMLingua (arxiv 2310.05736); Lost in the Middle (arxiv
2307.03172); Anthropic "Effective context engineering for AI agents".

## Wave 5 (2026-11-25): a helper's start is its tool list. subagents.lean, -85% 5 v 5
Probe (a helper that only replies "ok", start tokens): cloud chat general-purpose 54,308, Explore 53,750,
claude-code-guide (5 tools) 22,057. Headless: general-purpose 16,394, lean-reader (Read, Grep, Glob, Bash) 3,881.
Race, headless haiku, task t3 (count loadout/ files calling settings_merge.merge(; truth 55), 5 v 5, the same lead
calling both: lean-reader 5/5 right, median 3,515 units (1-hour writes 2x); general-purpose 5/5, median 22,708;
-85%, ranges apart (3,492-6,003 vs 22,080-30,966). Bin: SAVES-NEW (Gate 2: Claude Code documents `tools:` in agent
files; no GithubMaster piece set it). Built: `loadout/kits/limit/subagents/subagents.lean` (lean-reader, lean-worker),
added to lean-long (pieces + workflow step 3). Single point of failure: one short read-only task; a task needing
web or MCP must use general-purpose.

Decider run (wave 6, 2026-11-25): wide reading (14 pieces of lean-long.json, read each install.py docstring, name
the ones stating a measured %; truth N=14, tools.lean, compact.window, subagents.lean), sonnet lead, 5 v 5, order
alternating. Both helper types ran on haiku (the lead named no model; the platform picked haiku for both).
lean-reader 5/5 right, median 27k units (range 21k-36k); general-purpose 5/5, median 50k (41k-57k): -45%, no run
overlapped. Reading: the saving is a fixed ~20k a helper start, so it shrinks as the helper reads more; still
SAVES-NEW on both tasks. Seen in passing: the sonnet lead cost ~8x both helpers together ($0.063-0.067 v
$0.006-0.009 a run), so the lead's own turns, not helpers, decide this kind of run. Scripts: scratchpad only
(race.py, score.py; the scorer was first run on wave 5's runs and read them right).

## Wave 7 (2026-11-25 to 27): 46 arms, headless, what a GithubMaster session starts with
Bench: `claude -p` from GithubMaster, haiku, list-price $ a run (`total_cost_usd`), each arm against the repo's
default session on the same task. Screen: 3 tasks x 2 runs. Finals: 5 tasks x 5 runs (t1 count merge callers,
t2 the 15 pieces' docstrings, t3 one number in fresh_start.py, t4 longest docstring, t5 a return value). Left out,
counted as errors, not wrong: 109 runs that hit the account's weekly limit (it ran out mid-finals) and runs that
timed out (the repo's Stop hooks run selftests on a dirty tree). Finals, cost v default, right / answered:

| arm | what | cost | right |
|---|---|---|---|
| stackE | no setting sources, 3-sentence system prompt + terse + one-command rule, Bash only, no MCP, no slash | -81% | 25/25 |
| leanp (run.lean) | stackE + the repo's deny rules + FLOOR | -81% | 19/20 |
| E_lowthink | stackE + effort low + no thinking | -82% | 21/21 |
| E_defsys | stackE with the default system prompt | -77% | 25/25 |
| stackF | no setting sources, Bash/Read/Grep/Glob, no MCP, no slash, no dynamic sections | -68% | 25/25 |
| stackD | local settings only, 4 tools, no MCP, no slash, terse | -64% | 25/25 |
| lean_p4 (budget.lean's runner) | | -57% | 16/16 |
| nohooks_nomcp | no setting sources, no MCP | -34% | 24/24 |
| localonly | local settings only | -28% | 25/25 |

Screen, single levers (6 runs each): skill/slash listing off -45%, no setting sources -35%, Bash only -30%, no Bash
-28%, 4 tools -23%, no MCP -8%; onecmd, nodyn, nothink, terse, minsys, wcgate, effort low each -1 to -5% (small; 6 runs,
no spread measured). Max's protocol texts appended cost more: spark +5%, batch rule +7%, LAYER 0 +7%, KERNEL +9%. On sonnet: the
stackE cuts (sonnet_E, 9/10 right, one wrong on t5) $0.0093 a run v $0.0633 default on t1 (-85%); sonnet default cost 16x haiku default.
Mechanism: the cost of a short session is its start. The default start carries the tool definitions, the skill and
slash listing and hook text that differs each run (default runs wrote 25-27k tokens to the cache and read only 11k). Cutting the
start is the whole win; telling the model to be brief does almost nothing.
Start size, a normal session (2026-11-27, 3 runs each, its own settings and hooks, "Reply with only: OK", medians): 36,868
tokens; skillListingBudgetFraction 0: 20,218 (account skills vanish from slash commands, 113 fell to 49); Skill
denied: 16,865 (-54%, all 113 kept; typed /anthropic-skills:sutra still loaded the skill, +1,408 tokens, 1 run each). Built:
`loadout/kits/limit/tools/tools.noskill`, added to lean-long; lean-long's fraction back to 0.03.
Bins: SAVES-NEW run.lean (leanp), tools.noskill. SAVES-KNOWN subagents.lean (wave 5/6), budget.lean's Skill deny
(session 4 found it first; tools.noskill is it alone, without effort low and no thinking). COSTS: appending KERNEL,
LAYER 0, spark, the batch rule to the system prompt. UNMEASURABLE-AS-STATED: none. OPEN-WITH-DECIDER: effort low +
no thinking on hard work (cheaper here, 21/21, but these tasks are easy); the S_* settings arms (limit-truncated).
Single point of failure: short read tasks over-weight the start; on a long session the start is paid once and
cache reads dominate, so these percentages are expected to shrink on long work (not measured). Seen in passing: the repo changed
under the bench (t1 56 to 57, t2 14 to 15 pieces), so the scorer takes both states; KERNEL order 7 caught it.
leanp --edit --check, live run 2026-11-27 (haiku): m.py with two bugs, the task named only add(), the check tested
add and mul. Cheap run fixed add; the check failed; one resume at effort high fixed mul; check passes, exit 0,
$0.0039 for both runs. One run: proves the path works, not a saving.
Not done: one runner. run.lean/leanp.py and budget.lean/lean_p.py overlap; leanp is cheaper (-81% v -57%) because
it drops setting sources; one should call the other.

## Wave 8 (2026-11-27): a long job, and what a start re-saves
Start (item 2): a logging proxy (scratchpad w9/logproxy.py) and cache_probe --drift on two starts. Hook text lands in
a system message after the user's first prompt, so it can never be read from cache across sessions; the start's
first 10,729 tokens (tools, system prompt) are read, ~6,700 re-saved each new session (the prompt, the hook text,
an environment block with a per-session scratchpad path). Found: RTK's line and the map printed twice at every start
(presetGHM's local apply carried .claude/hooks copies of hooks settings.json already runs by kit path). Fixed
(cdab797: a local apply skips a hook the repo runs by any path); re-saved at start 6,019 -> 5,702.
Long job (item 1): 8 messages of one real job (build budget.tally: tally.py, its CLI, dedupe, install.py, two
selftests) in a worktree of a throwaway clone, haiku, graded after by 12 hidden tests (verified: a reference passes
12/12, an empty copy 0/12). Session cost = the last result's total_cost_usd (it is the session so far).
First bench, one `claude -p --resume` process per message: hooks looked to cost +31%. Wrong: SessionStart hooks
re-ran on every resume (15 times, 26.7k characters). Redone as one process fed 8 messages (stream-json), as a chat
is. Medians of 3, all 36 sessions 12/12:

| arm | $ | v stock | range |
|---|---|---|---|
| leanp (resume chain) | 0.0118 | -49% | 0.0112-0.0163 |
| as-is, Stop check_gate off | 0.0159 | -31% | 0.0137-0.0168 |
| as-is, hooks off | 0.0168 | -27% | 0.0163-0.0171 |
| as-is (lean-long + repo settings) | 0.0181 | -22% | 0.0163-0.0201 |
| stock (no setting sources) | 0.0231 | | 0.0226-0.0284 |

Each other hook group off (SessionStart, idle_handoff, state_packet, trim_pointer, RTK, the edit guards): -1% to
-10% v as-is, every range overlapping as-is. Heavy job (the same 8 plus 4 big-output messages: git log --stat,
a repo-wide grep, a 22-function file, every selftest), 18 sessions 12/12: leanp -57%, as-is -34%, hooks off -35%,
RTK off -35%, trim_pointer off -31% (it saves ~5%, ranges overlap), stock 0.0326.
Mechanism: the saving is the settings (fewer tools, Skill denied, output caps such as BASH_MAX_OUTPUT_LENGTH, which
already cut a big output before trim_pointer sees it). The hooks are neutral on tokens here and cost time: the Stop
gate runs every selftest after each turn (as-is 515s a job, hooks off 62s).
Bins: SAVES-NEW leanp on a long job (-49%, -57%; first arm past 50% on one). SAVES-KNOWN lean-long's settings (-22%,
-34%). OPEN-WITH-DECIDER each hook group (n=3 cannot split a 5-10% effect; a job built for each hook's case is the
decider: idle past an hour for idle_handoff, a compaction for compact_keep, a failing check for the gate).
Single point of failure: one job, haiku, short outputs on the first; sonnet not run.

## Wave 9 (2026-12-03/04): a bench for any job, the gate made cheap, the cloud tools cut
Tool: workshop/bench/jobGHM.py (`run <job> [--arms] [--runs] [--jobs]`, `score <job>`, `list`). A job is a folder
in workshop/bench/jobs/ (job.toml: the messages, the arms, a grader). Each run: a worktree of GithubMaster, one
`claude -p` process fed every message (stream-json, as a chat is), rows in scratch/jobs/<job>/, a paired table v the
first arm with compactions and gate send-backs counted. New job = a folder; no new bench script (wave 7 and 8 each
wrote one: 22-bench/).
Jobs: tally (8 messages, 12 hidden tests), rename (a function renamed across the repo, 4 tests), compact (12 heavy
messages, autoCompactWindow 60000: compact_keep's case), idle (4 messages, a 65-minute pause, then resume v a
handoff: idle_handoff's case), route (one message with every step; the route arm is told to run it through
`leanp --edit --job <file> --check`: lean-long running long jobs through leanp).
End-of-turn gate (item 2): `benchGHM --selftests` ran every selftest after every turn, ~39 s (as-is 515 s a job,
hooks off 62 s: wave 8). Now under the Stop gate (GHM_GATE=stop) a selftest whose files are byte for byte the ones
it last passed is skipped (a digest in git's common dir). Nothing changed 0.6 s; one piece changed 6 s; a broken
piece still fails; a shared module (settings_merge.py) reruns all, 39 s. Commits (`check_gate --run`) run every one.
Incident, kept as a rule: the bench's reference answer was committed as tally.py mid-bench; the duplicate check then
saw each chat's tally.py as a twin and the Stop gate sent it back 8 times a message (5 of 12 chats near tripled).
Answers are stored as .txt (22-bench/README: never commit a job's answer as .py). That round was thrown out.
Interactive cuts (tally, one chat, haiku, run i of each arm in the same round, 4 v 4, all 12/12):

| arm | $ median | v as-is, paired | pairs |
|---|---|---|---|
| as-is (lean-long) | 0.0183 | | |
| tools.cloudcut (deny SendUserFile, ReadNotifications, ListAgents, ShowOnboardingRolePicker) | 0.0140 | -21% | -9% to -27% |
| + trim.style (3-line output style) | | -7% | -27% to +26% |

Kept: tools.cloudcut, preset lean-chat (lean-long + tools.cloudcut, applied nowhere until Max says). trim.style is a
stackable in no preset. blessGHM's UNUSED list already names three of the four tools: cloudcut is the kit form.
One runner: budget.lean's lean_p.py is a shim over leanp (stack p4); leanp gained --job FILE (messages split by
`---`, one session), --chat, --more (resume the last), --stack/--stacks (e, lowthink, defsys, f, p4, d).
Races on the new jobs (jobGHM, haiku, 3 v 3, run i of each arm in the same round; verdict by code):

| job | arm | right | median $ | v as-is (paired) | minutes | verdict |
|---|---|---|---|---|---|---|
| tally | as-is (gate skips unchanged selftests) | 3/3 | 0.0157 | | 5.4 | base |
| tally | fullgate (every selftest every turn, as before) | 3/3 | 0.0177 | +4% | 9.0 | OPEN |
| route | as-is (the job typed in) | 3/3 | 0.0108 | | 1.7 | base |
| route | route (the session hands the job to leanp --job) | 3/3 | 0.0188 | +67% | 2.3 | COSTS |

Gate (item 2): tokens the same, time -40% (9.0 -> 5.4 minutes a job): the gate was code time, never tokens.
Lean-long mode (item 1): in route the leanp run itself did the whole job for $0.0043 (-60% v as-is), but the
session that wrote the job file, waited and checked cost $0.0145, more than doing the job ($0.0108). leanp saves
when it is started from a terminal (`python .claude/bin/leanp.py --edit --job steps.txt --check "<cmd>"`); a session
that hands its job to leanp pays twice. No rule added to a preset.
Thrown out, kept as lessons: rename r1 (all 6 runs 3/4: the grader grepped workshop/, which holds the grader itself,
naming the old name; fixed). compact r1 (no compaction fired: Claude Code raises an autoCompactWindow under 100,000
to 100,000, binary constant wL=1e5; context peaked ~42k; the job now reads four big files, window 100,000).
And a bench bug every drop arm had: a session in the worktree reads the worktree's own .claude/settings.json, but
jobGHM dropped hooks from the main checkout's, so a "nogate" chat was still sent back (gatefire nogate.0: twice).
Now the arm's changes go in the worktree and are committed before message 1 (git status clean, the gate sees no
work of the arm's). Wave 8's arms were set another way (22-bench/wave8-long) and are not touched by this.
New: gatefire (setup breaks trim.style's selftest before message 1, so the Stop gate really fires; a small edit in
the same file; grader proved 0/3 -> 3/3). jobGHM gained `setup`, `new`, `from` (a job from a real session's typed
messages), `proof`, `preset`/`kits` arms and the verdict column.
gatefire (3 v 3): as-is $0.0134, 4.0 minutes, sent back 16 times a run (8 a message; 48 in all), 0/3 fixed; nogate $0.0037 (-73%),
0.6 minutes, 0/3. The broken file was not the session's own, so it said each time that the fix was Max's decision
(right: the gate's own text tells it to ask) and the gate sent it back 7 more times, twice (once a message). The
gate's cost here is that loop: 3.6x the job for no change. Asked of Max, not done: stop sending back when the same
checks fail and nothing changed since the last send-back (Max is shown the failure, as after 8 now).
gateown (the gate's real case: the job's own edit breaks a selftest it does not name), 3 v 3: both arms 3/3, the gate
never fired: haiku ran the selftest itself and fixed it in the turn. nogate -3% $, 0.8 v 1.8 minutes.
rename (fixed grader, drop fixed), 3 v 3: both 4/4, the gate never fired; nogate -2% $, 2.0 v 2.9 minutes.
Gate, so far: on three jobs it caught nothing the session had not; it costs time, not tokens; when it fires on a
change not the session's own it loops (gatefire). Bin: OPEN-WITH-DECIDER (a job where a slip goes unseen).
Lean-long mode, literal (item 1): kits/run/run.long. A message that starts with `long:` is taken by a
UserPromptSubmit hook, run by `leanp --edit --job` (blocks split by ---, optional last line `check: <cmd>`), and
the prompt is blocked, so the session's model is never called for it (headless test: total_cost_usd 0; Claude Code
shows leanp's answers and cost). Route, 3 runs (as-is rows from the earlier round): longmode $0.0058 median v as-is $0.0108, -45%, 12/12 every run,
0.7 v 1.7 minutes; the session's part $0 in each run, leanp's $0.0056-0.0059. Bin: SAVES-NEW. Added to preset
lean-chat (applied nowhere); lean-long, the default, untouched until Max says.
jobGHM sweep: one arm on every job, each against its own as-is (`SAVES on k of n jobs`). First: tools.cloudcut on
tally, rename, route, gateown, gatefire.
Worker restarts, found: in this cloud session every commit restarted the worker within 1 second of graphify's
post-commit rebuild writing graph.json (commit 05:40:47, graph 05:41:35, up 05:41:36; same at 04:52, 05:13); a push
alone did not. A restart kills every background job (races, waits). Bench commits now set GRAPHIFY_SKIP_HOOK=1 (the
hook's own switch); jobGHM keeps a checkpoint for paused runs and removes clones of dead runs (44 were left, ~9 GB).
Haiku's long-prompt price, found: Claude Code's price table (in its binary, `haiku_55`) prices a haiku-5-5 request
over 100,000 tokens at 5 times (cache read $0.01 -> $0.05 a million, output $0.5 -> $2.5, 1-hour write $0.2 -> $1);
no other model has such a tier. It is why autoCompactWindow's floor is 100,000. compact job, run 0: compaction off
$0.2907 (context to 135k; the token counts priced flat give $0.084, with the 5x tier past 100k they give $0.29),
window 100,000 $0.0605, both 12/12. leanp now sets autoCompactWindow 100000 on haiku (it ran with no setting sources,
so its long jobs compacted only near the 1M window). GithubMaster's own window (compact.window, 300,000) was set
for opus and fable; a haiku main session there would pay 5x from 100k to ~268k.
compact (3 v 3, haiku, 16 messages, every run 12/12):

| arm | median $ | v asis (paired) | minutes | compactions | verdict |
|---|---|---|---|---|---|
| asis (session, window 100,000, compact_keep on) | 0.0624 | | 6.8 | 2 a run | base |
| nokeep (compact_keep's two hooks dropped) | 0.0633 | -5% | 6.8 | 2 a run | OPEN |
| nocompact (compaction off) | 0.3073 | +380% | 6.5 | 0 | COSTS |
| leanp (leanp's session, haiku window 100,000) | 0.0507 | -16% | 3.7 | 1 a run | SAVES |
| leanpwide (leanp as it was: window 1,000,000) | 0.2008 | +213% | 3.1 | 0 | COSTS |

So: on haiku, compacting before 100,000 is worth 4 to 5 times the bill; leanp's fix is -75% against leanp before it
(0.0507 v 0.2008), and leanp on a long job beats the session by 16% in half the time. compact_keep: no saving
shown (pairs +7%, -6%, -5%); it stays for what it is for (the state after a compaction), not for cost.
cloudcut sweep (tools.cloudcut on five jobs, 3 v 3 each): SAVES on 1 of 5.

| job | right | median $ | v asis (paired) | verdict |
|---|---|---|---|---|
| tally | 3/3 | 0.0162 | -9% | OPEN |
| rename | 3/3 | 0.0060 | +7% | COSTS |
| route | 3/3 | 0.0088 | -2% | SAVES |
| gateown | 3/3 | 0.0035 | -8% | OPEN |
| gatefire | 0/3 | 0.0134 | +2% | WRONG/OPEN (the job cannot be done; see gatefire) |

So: the -21% of wave 9's interactive race does not carry to short headless jobs (-9% to +7%); a cut of tool lists
pays per message, and these jobs are 1 to 8 messages. Kept where it is (lean-chat), not made a default.
jobGHM's send-back count, fixed twice: it counted each send-back twice (a feedback line and a system line), and a
tool's output that said CHECK FAILED (compact's selftest run) as one. Now only `Stop hook feedback ... CHECK FAILED`
messages count; every row recounted from its transcript (gatefire as-is: 48, 16 a run).
idle (3 v 3, haiku, the tally job with a real 65-minute pause after message 4, every run 12/12):

| arm | median $ | v resume (paired) | minutes | verdict |
|---|---|---|---|---|
| resume (same session goes on; idle_handoff off) | 0.0193 | | 69.9 | base |
| handoff (idle_handoff's instruction, then a fresh session reads the note) | 0.0374 | +74% (+67%, +162%, +74%) | 71.1 | COSTS |

Why: at the pause the conversation was ~25k tokens. Resuming wrote 13.9k-16.8k of it again; the fresh session wrote
6.7k-7.1k, a saving of ~$0.002. But the note turn and the fresh session finding its way again cost more: 37-62
requests and context to 45k-57k, against 31-41 and 35k-39k resumed. The real idle_handoff does not fire there: its
FLOOR is 100,000 tokens, and the bench forced it. So this confirms the floor (under it a handoff costs); it does
not test the hook's own case. And on haiku the case cannot happen: a 100,000 window compacts near 68k, so a haiku
conversation never reaches the floor (and over 100k it would pay 5x).
idlebig, idle_handoff's real case (sonnet, the compact job's 16 messages, a real pause after message 10 of 65
minutes, 72 for this round: a worker restart stopped the race in its pause and it went on from its checkpoint;
no run had started its second half). Context at the pause 110k-126k, over the hook's 100,000 floor. 3 v 3, 12/12:

| arm | median $ | v resume (paired) | after the pause | first write after it | context after it |
|---|---|---|---|---|---|
| resume (the same session goes on) | 1.5568 | | $0.86-0.87 | 111k-119k (all of it again) | to 129k-137k |
| handoff (idle_handoff's note, a fresh session) | 1.0882 | -30%, SAVES | $0.23-0.31 | 16k | to 32k-40k |

So idle_handoff saves where it fires: past its floor a cold cache rewrites the whole conversation, and the fresh
session carries on from the note at an eighth of the size. Under the floor (idle, ~25k, haiku) it cost +74%: the
floor is right, and the hook is measured on both sides of it.

Wave 9, second half (2026-12-04): eight more, chosen for what they make measurable.
1. repowin (compact job, haiku, no window setting: GithubMaster's own compact.window, 300,000): $0.2691, +313%,
   COSTS, 12/12. A haiku main session in this repo pays about 4 times: 87% of its cost is requests over 100,000.
   Where haiku runs here: leanp (fixed: 100,000), the bench (its arms set the window), lean-reader helpers (price.py
   over all 33 haiku helper transcripts on this machine, 168 requests: none over 100,000). So only a haiku MAIN
   session is exposed. compact.window is not changed: that is Max's (question for him: a haiku session's window).
2. longjob (compact job, run.long, all 16 messages as ONE `long:` message, blocks split by --- lines): $0.0575,
   -8%, SAVES, 12/12, 3.8 minutes against 6.8. The session's own model cost $0 every run; leanp did the job.
   With leanp's haiku window (item 1's fix) it is lean-long mode's measured case on a long job.
3. price.py (workshop/bench): any transcript priced request by request with the price table read from the
   installed `claude` (pricing_tiers and each model's tier). It matches total_cost_usd to the cent on 66 of 75
   rows across 7 jobs (the 5x tier included); the other 9 are exactly the runs with a compaction and names the requests over a long-prompt line; `--as`
   prices the same tokens as another model. What it does not find is what the transcript does not hold: the
   compaction calls. So a haiku compaction costs ~$0.003 (asis: 2 for $0.0055 a run; leanp: 1 for $0.0029).
   Every model's tier, read from the binary: haiku-5-5 0.1/0.5 (5x over 100k), sonnet-5-5 2/10 (read 0.1),
   opus-5-5 4/20 (read 0.2), fable-5-2 8/40 (read 0.2); a million tokens, input/output.
4. jobGHM score --why: each arm's requests, largest prompt, share paid over the long-prompt line and the cost
   the transcript does not hold, from price.py. compact: nocompact 90%, repowin 87%, leanpwide 85% over the line.
5. jobGHM: each row keeps the commit it was raced at (score names an arm whose rows mix commits); `join` sends a
   job as one message; `kits` takes any piece (checks/gate/gate.still); `run --again` moves an arm's old rows
   aside (a rerun silently reused them: found when a re-race printed the old table).
6. The dupes check's verdict depends on the graph's age: graph nodes include nested functions, a file newer
   than the graph is read for top-level names only. Commits made with GRAPHIFY_SKIP_HOOK=1 (to stop the worker
   restarts) leave the graph old, so gate.still's nested `sent_back` passed here and failed in every race clone
   (whose post-commit rebuilt the graph): 2 send-backs a run that were the check's, not the job's. Renamed. The
   check is not changed (a question for Max: should top-level only be the rule both ways?).
   Answered (Max, 2026-12-04: option D): dupes_guard's index() reads every live code file for the names a line
   starts with, and no longer reads the graph. Measured on GithubMaster: 0.03 s against 0.44 s for each write the
   guard sees (and defs_map 0.74 s against 1.35 s); the graph had 41 nested names and missed 11 real ones (seed.py's
   check_layout, check_startup, stamp_matches, ...); names of two words in 2+ files: 0 both ways. A nested copy is
   still caught by its body (dupes.clones walks every function). dupes.graph no longer needs graphify installed.
   Every dependent selftest passes (guard 22, clones 6, island 8, judge 9, merge 28, seed, prototype, notice,
   index.defs). Weak spot, stated: a language whose functions do not start a line with def/class/function/func/fn
   (Go methods: `func (r *T) Name`) is read less than the graph read it.
7. gate.still (loadout/checks/gate/gate.still, opt-in, in no preset): the gate, but when a check fails exactly as
   it did at the last send-back (the same output, the same commit, the same bytes in every changed file) the
   response stops and Max is shown it, instead of the same answer again. 3 v 3, haiku:

   | job | as-is | gate.still | sent back (all runs) | right |
   |---|---|---|---|---|
   | gatefire (a change not the session's breaks a selftest: Max's decision) | $0.0134 | $0.0058, -57% | 48 -> 6 | 0/3 both (the job cannot be done by the session) |
   | gateown (the session's own edit breaks a selftest) | $0.0038 | $0.0039, OPEN | 0 both (haiku ran the selftest itself) | 3/3 both |

   It keeps the gate where the session fixes things (a fix changes the bytes, so it is sent back as before) and
   cuts the loop where it cannot. The first race of it was spoiled by item 6 (its rows: scratch/jobs/*.r3-still-dupename).
   Max, 2026-12-04: "yes replace": GithubMaster's Stop hook runs gate.still in place; ship-guarded adds it.
Max's rulings, 2026-12-04: GithubMaster's default preset is lean-chat ("yes change it to lean-chat"; applied, its
.githooks pinned-python edits from this container left uncommitted); gate.still replaces the gate; for haiku "do
what you recommend": compact.haiku (loadout/kits/compact/compact.haiku, in lean-chat): a UserPromptSubmit hook that
stops a haiku session's message once when its last request was 90,000 tokens or more and says to /compact first;
the same message sent again goes through. 38 ms on a real 147k haiku transcript (repowin.0): blocked, then let
through. Not raced: what it saves is item 1's +313% when Max compacts; a job cannot type /compact for him.

## Open, next waves
- w2 reverse-engineer: classify every catalogued skill's mechanism by reading (rule / check / format / script /
  workflow), bench one representative per class 5 v 5, log `reverse-log.tsv` (skill, mechanism, row, verdict,
  removed). 888 skills x 10 runs is ~9,000 sessions: classes are benched, not every skill.
- w4 levers: bench the untested levers most likely to move cost first (compaction, thinking/effort, cache TTL).
- Max's 4,000+ library on his PC is not pushed: 2,552 here.

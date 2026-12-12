# Token cuts (Max, 2026-10-29)

Plan: C:\Users\Max\.claude\plans\memoized-sauteeing-scone.md. Max: "be somewhat ruthless but make sure what you cut
doesn't save us more tokens then it uses in the longest of terms."

## Baseline (2026-10-29, before the cuts)
- Skill listing at session start: ~7,099 tokens (`maestro.py cost --listing`): 22 described ~4,230, 154 name-only
  ~1,183, 18 built-in ~1,686. Opus effort set by the effort-optimizer plugin; Bash output cap 150000.
- Usage, 2026-10-14..2026-10-29 (`python tools/usage_meter.py --since 2026-10-14 --until 2026-10-29`, millions of
  tokens): 23,807 replies; input 0.08, cache write 111.43, cache read 5,321.26, output 14.21; weighted 786.22
  (49.14 a day). Cache reads are 68% of the weighted total, about 224K of context re-read per reply: long sessions
  are the main drain, not the listing.
  SUPERSEDED 2026-10-31 (usage atlas, `2026-10-31_usage-atlas.md`): at list price this week reads are 16%, cache
  writes 47%, output 37%. Opus 5.5 reads cost 0.05x, the meter assumes 0.1x. This baseline mixes two eras; compare from
  10-25 on (22.5 M a day).
- /usage plan-limit figures: not recorded (only Max can run /usage; paste them here if wanted).

## Done
| item | verdict | evidence |
|---|---|---|
| ~1,220 custom skills installed twice | CUT: moved to skill-library/, librarian finds them | find.py "land a code change" -> land-a-change first |
| 1,208+1,208+1,057 skillOverrides, 2 listing.py start hooks | CUT (obsolete) | settings rewritten, backups *.bak-tokendiet-2026-10-29 |
| BASH_MAX_OUTPUT_LENGTH 150000 | SLIM to 30000 | |
| effort-optimizer plugin (extra Sonnet call per prompt) | CUT; Opus effort high | |
| 9 kept skills reinstalled in ~/.claude/skills (same as the library) | CUT; their names are in the librarian's description | custom listing ~253 tokens (was ~5,400) |
| 15 claude.ai synced skills | CUT: `syncClaudeAiSkills: false` (user settings) | |
| 13 bundled skills (loop, schedule, init, dataviz ...) | SLIM: `user-invocable-only`, Max can still type them | kept for the model: code-review, simplify, update-config, claude-api |
| whole listing | ~800 tokens in a fresh `claude -p` (was ~7,099) | |
| verbose pytest output | SLIM: `PYTEST_ADDOPTS=-q --tb=short` (project env) | a check parses the verbose output; confirm the check reads `-q` output before slimming |
| user-level rule_gate hook, same file as tools/hooks/rule_gate.py | CUT (ran twice) | backup settings.json.bak-dedupe-2026-10-30 |
| topic_switch nudge | SLIM: fires from 80K context, not 40K | ~/.claude/hooks/topic_switch.py.bak-2026-10-30 |
| pulse.ps1 at session start | SLIM: git count instead of a 6,865-file scan; only ripe seeds; closed handoffs skipped | ~10.6 s |
| no way to measure usage without /usage | NEW: tools/usage_meter.py | selftest PASSED |
| ~/.claude/skills.bak-2026-10-29 and skills.bak-2026-10-30-kept | DELETED by Max 2026-10-30: every file was in skill-library (6 older there), only cache and maestro state were not | state kept in ~/.claude/skill-maestro-state.bak-2026-10-30 (65 files) |
| KEEP | compact_warn, turn_log (0 model tokens), handoff_watch, tv-guard, escape_check, type_guard, usage_hooks, no_test_weakening, judge_bash_guard, after_compact, required_context_pointer | they block damage or cost ~0 |
| KEEP (Max, 2026-10-30) | Artifact, ArtifactData, ArtifactComments denies stay OFF ("We do not want to cripple our selves to save usage"). Publishing habits, Max's words: 1. Republish only when the build changed. The rebuild step already skips the build when nothing changed, and the --published step records which build is live. 2. Never read back the 2.59 MB published page. The local file is the source; reading the live page would cost far more than the tool ever does. 3. Never rewrite the page only extreme edits and huge additions are allowed. | ArtifactData/Comments are deferred (~0); the Artifact description is cache-read |

## Compaction and subagents (measured 2026-10-30; Max: "cut it", "I like long conversations")
Measured: a compaction cycle restarts at 64-76k, grows about 1.4-1.9k a reply and compacts again at about 116k
after about 28 replies. The first reply after each compaction costs about 90k weighted. Claude Code re-adds up to 5
recently changed files (at most 5k tokens each) and invoked skills (at most 5k each, 25k in all), and no setting
changes that (docs, context-window page). Changing `autoCompactWindow` (150000) comes out about even on the
measured cycles, and the 1h cache beats 5m (130.4 M against 142.3 M simulated since 10-24), so both stay.
Practices:
1. Fewer round trips: send independent tool calls together; one script instead of several small commands.
2. Long sessions: load a big skill (artifact-design, artifact-capabilities, dataviz) only when its job is in hand.
   Once that job is done, offer Max `/handoff`, so the next session starts without those skill bodies (about 12k
   tokens re-read on every later reply). If he keeps going, `/compact <focus>` keeps the summary short.
3. Read slices of big files, never whole ones, so fewer large files come back after a compaction.
4. Subagents: ask for a short report, tell them to read excerpts, prefer Explore for searches. Fixed already: the
   claude-code-guide prompt held the whole skill list (696 KB, 270k tokens per run on 10-28); since the skill move it
   is 31 KB. Subagent use fell from 56 M (10-24..27) to 4.3 M (10-28..30).

## Every 16 days
Run `python tools/usage_meter.py` and compare its weighted-a-day figure to the baseline above; add a line here.
The steps, with the skill-use count and the install break-even: `skill-library/skill-usage-audit/SKILL.md`.
Next: window 2026-10-30..2026-11-14, due 2026-11-15.

## Spot check (2026-10-30 16:50, session 436b9a9d)
`claude -p "/usage"` and `claude -p "/context"` work from a session, so plan limits no longer need Max to type them.
- /usage: session 5%, week (all models) 20%, resets Nov 5 09:00 New York, with about 19% of the week gone.
- usage_meter: 10-29 10.13 M, 10-30 22.81 M weighted so far, against the 49.14 M a day baseline. Two days, so not yet a trend.
- Rough ceiling: 20% of the week = at most 32.9 M weighted, so about 165 M a week, about 23.5 M a day.
  WRONG (2026-10-31): full weeks that hit the wall ran 201 M to 548 M weighted, and no token weighting predicts the
  limit yet (`tools/limit_fit.py`).
- Today's cost (scratch script, 15 sessions): cache read 41%, cache write 38%, output 21%; main chat 97%, subagents 3%.
- /context in `claude -p`: 18.6k at start. Interactive first replies today: mostly 36-40k. The gap is not explained yet.
- `maestro.py cost --listing` reports ~186k because it counts skill-library; the real listing is 1.4k.
- ~/.claude/mods-data/max-buttons/cap_stats.json does not exist yet: the output cap has recorded no live cut.

## Context audit (2026-10-31, session 0219dacf; Max: "wouldn't we be leaner if we got rid of most of this?")
Sizes: `MSYS_NO_PATHCONV=1 claude -p "/context all" --no-session-persistence --disallowedTools X` (cost_usd 0). Use and cost: transcripts
10-24..10-31, all projects, 9,835 unique replies, 227 M weighted (usage_meter says 244 M; the 7% gap is not explained).
- Free space and the 33k autocompact buffer cost nothing. The real start is 31.8k interactive, 18.6k headless.
- The gap above (18.6k against 36-40k) is mostly explained: Artifact and AskUserQuestion exist only interactively
  (system tools 22.7k against 9.9k). This session's first reply was 40.6k against 31.8k on /context; part of that is the
  pasted /context table, the rest is not broken down.
- 1k of fixed start is about 0.66 M weighted a week (5,940 main replies x 0.1 + 32 cold writes x 2), about 0.33% of
  about 199 M a week. The whole 31.8k is about 10.5%: the most this list could ever save.

| item | tokens | share of weekly use | use in 8 days | verdict |
|---|---|---|---|---|
| Artifact | ~11.7k (22.7k - 9.9k - AskUserQuestion ~1.1k estimated) | 3.9% | 10 | KEEP (Max's ruling above) |
| PowerShell | 3.8k | 1.3%, more with subagents | 2,468 | Max to decide: "Use PowerShell" is his rule |
| Agent | 1.7k | | 132 | keep |
| Bash | 1.4k (5.2k - PowerShell 3.8k) | | 4,607 | keep; denying it also removes PowerShell and Monitor |
| Claude Docs connector | 1.4k | 0.46% | 0 | CUT 2026-10-31 under D196 (`deniedMcpServers`) |
| Grep, Read, Edit, Glob, Write | 1.3k, 0.7k, 0.4k, 0.3k, 0.3k | | daily | keep |
| code-review, claude-api, update-config, simplify listings | 1.06k | 0.35% | 0 by the model | Max to decide: `user-invocable-only` |
| ToolSearch | removing it ADDS 10.4k | | | keep: it is what defers the other tools |

Bigger than anything in the list: session 1dc5b89b's council (33 agents, 983 replies) spent 24.94 M on 10-30..31, about
three weeks of what Artifact costs.

Changed on the PC during the audit, not by session 0219dacf: `"autoCompactEnabled": false` appeared in
~/.claude/settings.json at 01:05 on 10-31, so /context now shows a 1m window and no buffer. Left as it is. Estimate from
the compaction numbers above: compacting at 116k drops about 46k, which saves about 4.6k weighted a reply and costs
about 90k once, so it pays for itself after about 20 more replies. Sessions that run past that now cost more.

### Second pass, real prices (2026-10-31, same session; replaces the shares and the 20-reply estimate above)
Max: "Go with what you recommended", then "can you make any of this run leaner without hurting our functions? if so do so."
The shares above weigh cache reads at x0.1. The pricing page lists x0.05 for Opus 5.5 and Sonnet 5.5, and models differ,
so `usage_meter.py` overstates reads. It stays unchanged so its baseline still compares. Whether plan limits follow list
price is an assumption.
List price since 10-24: $876 in 8 days, about $767 a week: writes 45%, output 31%, reads 24%. The whole fixed start is 6.1%.

| applied | share of weekly spend | notes |
|---|---|---|
| `CLAUDE_CODE_SUBAGENT_MODEL=sonnet` | up to about 9% | general-purpose on Opus was 18.8%; Sonnet 5.5 is half price. A `model` passed to Agent and agent frontmatter still win: edge-adversary stays Opus. Explore and Plan are not affected. Pass `model: opus` for hard analysis |
| `CLAUDE_CODE_ENABLE_PROMPT_SUGGESTION=false` | about 1.0% | 625 turns in 8 days at 72k context, cache reads only. Never in transcripts, so usage_meter cannot see it |
| `PowerShell` denied | about 0.5% (net 2.7k: system tools fell from 9.9k to 7.2k, not the 6.1k measured with `--disallowedTools`; cause not looked into) | Tested from Git Bash: `./check.bat` (tv-shapes passed), `unset` reaches cmd, a .ps1 through powershell.exe. check_all not run (3 h) |
| Claude Docs connector off | 0.27% | |
| code-review, claude-api, update-config, simplify `user-invocable-only` | 0.20% | Max can still type them |

| `Artifact` denied (Max, 2026-10-31: "clean up our artifact"; replaces his 10-30 KEEP) | 2.2% | about 11.7k off every interactive start; ArtifactData and ArtifactComments go with it. Undo: remove "Artifact" from the deny list |
Measured after the first five: headless start 13.6k (was 18.6k), cost_usd 0. A test general-purpose subagent ran on Sonnet.
Undo any of these in ~/.claude/settings.json; the copy before this pass is settings.json.bak-lean-2026-10-31.

Side effect of Bash: Git Bash rewrites an argument that starts with `/` into a Windows path, so `claude -p "/usage"` or
`"/context"` becomes a real paid prompt instead of a free local command. Prefix `MSYS_NO_PATHCONV=1` on those commands.
It is not set globally, because Windows programs given `/c/...` paths need the rewriting.

### The levers bigger than the fixed start (2026-10-31, Max: "you did not over look anything did you?")
Spend since 10-24 is $876 at list: writes 45%, output 31%, reads 24%. Fixed context is 6%. What moves the rest:
1. Model. Fable 5.1 is 2.5x Opus 5.5 per token and was 23% of spend ($200) for 713 main replies. Settings default is
   `opus`; `/model` switches are per session. Use Fable only for a job that failed on Opus.
2. Context length, now that auto-compact is off. A reply re-reads the whole history: at 230k on Fable that is $0.06 of
   reads before a word is written, and a cold restart after an hour writes it all again at $20/M. `/clear` between
   jobs (with /handoff) is worth more than every cut in the table above.
3. Output. Thinking is billed as output, 31% of spend. `modelSettings` has Opus at `xhigh`; the 10-29 decision in this
   file says `high`. Not changed (intelligence is also something to save); `/effort high` is the one-word switch.
4. Fan-out jobs. One council (33 agents, 983 replies) cost $25+, more than three weeks of Artifact. Rule of thumb
   before spawning: agents x expected replies x 100k context x $0.20/M for reads alone. Research reads go to
   `lean-reader` (Read and Write only) or Sonnet, not Opus.
5. Open sessions. Four claude.exe sessions were alive at once (1.3 GB of 3.9 GB RAM); each one touched after an idle
   hour is a full cache rewrite. Close a session when its job is done.
Not changed, each under 0.2%: session recap, UserPromptSubmit hook lines, SessionStart pulse, statusline (compute only).

### lean-main measured (2026-10-31, session 0219dacf; the .claude/agents/lean-main.md file vanished at 12:14 mid-test,
an identical copy `lean-main-test` in ~/.claude/agents was measured and then removed)
Headless, probes on Haiku: start 12.1k against 15.6k (system prompt 166 against 3.7k; the 7.6k deferred-tool list is
gone); first reply 13,571 against 17,523 tokens (-23%). Nine tools (Read, Edit, Write, Grep, Glob, Bash, Task, Skill,
ToolSearch); ToolSearch has nothing left to load, so no WebFetch, WebSearch, plan mode, Monitor, TaskStop, SendMessage.
Works as usual: CLAUDE.md (3.4k) and its rules, hooks (escape-proof and tv-guard both blocked), Skill, subagents
(lean-worker ran on Sonnet). The agent sticks on resume; no mid-session switch is documented. Artifact cannot be seen
headlessly; the whitelist dropped the other interactive-only tools, so it would drop Artifact too (inference).
Verdict: about 4k a reply saved for a long list of missing tools and an untested loss of the harness prompt. It does
not change the Artifact trade: pages need a plain `claude` session with Artifact un-denied.

Left alone:
- Artifact, 2.2%: Max's ruling.
- Session recap, 0.19% (117 in 8 days): Max sees it, and it is cheap.
- Auto-mode classifier: the permission-modes page says it counts toward usage only on Enterprise and API accounts. Max is on Ultra.
- Scheduled tasks: 700 fires since 10-24, the last on 10-30 at 19:23 UTC. Nothing is firing now.
- Effort: settings say xhigh for Opus, the table above says high. Max's setting; effect not measured.
- Auto-compact off: almost certainly Max in /config (session b8d0643a's /status read 3m11s at that minute). New estimate:
  compacting saves about 2.3k a reply and costs about 120k, so it pays for itself after about 50 replies.

## Correction (2026-10-31, session b8ac0e3c; tests and evidence: 2026-10-31_lean-protocol.md)
The 0.1 read weight used above and in tools/usage_meter.py overstates reads for the 5.5 models: the price page says 0.05x
(Opus, Sonnet) and 0.025x (Fable), and two Opus run receipts fit $4, $8, $0.20, $20 to the cent. Subagent writes are all 5-minute
(1.25x), not 2x. usage_meter stays as it is, so the 2026-11-15 comparison is like for like; tools/cost_truth.py and
tools/token_backtest.py use the true prices. "Long sessions are the main drain" and "the 1h cache beats 5m" were retested: the
first depends on restarts, the second holds (5 min costs 12-19% more).

# vault-lessons: what past sessions measured, killed and asked for

Read-only pass. Read: `workshop/vaults/perm handoffs/` (31 notes; the 6 newest by range or grep: 2026-11-30_0438, 11-30_0638 and 11-30_1334 by grep only, 11-30_1000, 12-01_0048, 12-02_0250), `vaults/proposals/second-reader/SKILL.md`, `vaults/rules/` (small files whole; the four largest harness files by heading only), `vaults/pieces/VAULT.md`, `vaults/upkeep/VAULT.md`, `vaults/sources/VAULT.md` and the 13 `sources/insights/` notes (headers and `verified:` lines), both research READMEs, REPORT.md (verdict table and gap rows), `2026-12-04_workflow-design-lenses/notes/3_repo_lessons.md` (whole), the `archived/brain/brain/savings/` lesson notes, `bench/INCIDENTS.md`, `bench/incidents.txt`, `.claude/error-atlas.jsonl`.

NOT READ: `bench/usage.txt` (6.9 MB), `bench/exams.txt`, `bench/speed-waves.md`, the 2026-11-24 replay-lab and handoff notes, the 2026-11-02 online-sessions note, `archived/brain/brain/ideas/2026-10-31_usage-atlas.md`. NOT IN CONTEXT for their content.

Counts: `perm handoffs/` has 31 `.md` notes. `bench/incidents.txt` has 18 typed lines (lines 14-31). `bench/INCIDENTS.md` has 18 rows, all `✓ held`. `.claude/error-atlas.jsonl` has 4 rows, all dated 2026-11-30. All 13 `sources/insights/` notes have an empty `verified:` field.

Out of scope: `rules/harness-do-not-reopen-list.md` covers a physics program, not usage.

## What exists

Evidence for each row is the Q block below with the matching file. "NOT IN CONTEXT" marks an event or number the notes do not give.

| name | model work it replaces | event or command | mechanism | measured effect | evidence |
|---|---|---|---|---|---|
| statusline calls/reply | noticing one tool call per reply | statusline | calls/reply over last 20 replies; green from 1.6 | 12,762 of 25,066 replies were one call after one call, up to 40% of use | usage-atlas |
| cache keep-alive (`tools/cache_keepalive.py`) | cold re-write on return to a parked session | command `claude -p --resume <id> ping`, every ~50 min | keeps prompt cache warm | re-read 12,373 of 14,057 tokens from 20 s old cache, wrote 1,716; ping ~0.05C vs cold ~2C | usage-atlas |
| plan_toc.py | reading a whole plan | command, writes plans/PLAN_TOC.md (44 sections) | Grep the index, Read one slice | before: PLAN.md read 485 times, 683k tokens | usage-atlas |
| output cap / tight mode (`cap_stats.json`) | re-opening cut tool output | tool output cap; event NOT IN CONTEXT | tight 100 to 200 lines, 5k to 10k chars; auto-tight from 150k | 15 of 29 cut outputs reopened in a week (before loosening) | usage-atlas |
| usage_meter.py | judging cost | command | weighs cache reads at 0.1x | wrong: Opus 5.5 reads are 0.05x | savings.md |
| escape hook | Bash heredoc with backslashes | hook, event NOT IN CONTEXT | blocks, says use Write | blocked 133 times in 8 days | cost-truth |
| cost_truth.py, token_backtest.py | guessing spend | command | reads the bill from receipts; what-ifs | writes 45%, reads 24.5%, visible output 17%, thinking 13% | cost-truth |
| context_rent.py | guessing context cost | command `python tools/context_rent.py --last 140 --min-replies 50` | characters x later replies in the same window | over 180k: 67% of replies, 80% of price | context-rent |
| work_ledger.py | guessing cost per ask | command | per-ask spend | asks past 300k: 21.5% of asks took 44.6% of main-chat spend | permanent-setup |
| upkeep hook_time.py, hook_run.py | guessing hook timeouts | commands | per-hook runs and seconds from transcripts; runs each hook once | numbers NOT IN CONTEXT | upkeep VAULT |
| raise_limits.py | plugin hook timeouts | command in `~/.claude/hook-limit-backups/` | raises both copies Claude Code reads | raising only the cache left timeouts | upkeep VAULT |
| benchGHM preflight | test runs that never compact | bench command | refuses autoCompactWindow under 100,000 | round 1 at 80,000: no arm compacted | handoff 12-02 |
| benchGHM exam_fill | line counting by shell instead of reading | bench exam question | pastes a file slice, at most 120,000 bytes | 11 fill turns, 955,626 bytes | handoff 12-02 |
| cache.handoff | writing a handoff note | Stop, per "holding every stop" | holds each stop for a note | round 2 lost 4 turns; stand-down added, not yet seen live | handoff 12-02 |
| compact.indra | context lost at compaction | PreCompact | KEEP list; entry added with 1800 s limit | not measured | handoff 12-01 |
| layout guard (guards/layout, dupes, rules) | duplicate packages, misplaced notes | PreToolUse on Write; SessionStart prints newest handoff | refuses writes; prints handoff (CAP 3,000 B) | every write line in the incident replay held | REPORT; INCIDENTS.md |
| goal line (goal.line kit) | model losing the task | prompt prefix `goal:`; PreCompact `KEEP GOAL` | stores goal, prints once | not measured | REPORT |
| shutdown stub (+ask) | ready-to-resume note from memory | Stop; `+ask` blocks one Stop | writes stub from disk and transcript facts | not measured | REPORT |
| briefs (kits/shrink/briefs.base) | start text re-sent on every resume | SessionStart | prints only what changed | resume 2,623 B to 752 B, 0 B unchanged, `full` workspace | 2026-11-20 README |
| cache.keep (kits/cache) | cold-cache re-write | PreModelSwitch | holds message once if gap > TTL and context > 20000 | not measured live | REPORT |
| settings_merge.py | hand-editing settings | install command | merges hook, deny, env entries; LIMIT 1800 s | not measured | REPORT |
| distillGHM.py (sources) | source text in session prompt | command | one note per source, at most 12 bullets, sha256 | `verified:` empty in all 13 notes | sources VAULT |
| benchGHM --incidents | repeating known mistakes unseen | bench command | types each incidents.txt line into a throwaway session | 18 lines, all held in current replay | INCIDENTS.md; incidents.txt |
| flowGHM.py check | a dry run that proves nothing | command | kills each agent once; WARN on prompt pointing outside itself, 3+ identical prompts, over 25 agents | before fixtures, dry run printed FLOW OK after 1 of 6 phases | repo lessons; 2026-12-04 README |
| lean-reader / lean-worker / apex-worker | big reads in main context; expensive general-purpose helpers | subagent start | short reports; Read and Write tools only | Sonnet helper median $0.022, ~11k first context (140 helpers); lean-worker $0.24 vs general-purpose $2.28, not controlled | repo lessons |
| watch.merge (native floor) | asking the model whether a merge is ready | hook, event NOT IN CONTEXT | answers from git and GitHub | not measured | 11-30_1000 handoff |
| owner.todo, "YOU:" marker | Max missing his own actions | hook, event NOT IN CONTEXT | lists owner actions | not measured | 11-30_1000 handoff |
| error-atlas (`.claude/error-atlas.jsonl`) | repeating a failed command | writer NOT IN CONTEXT | one row per error: sig, line, failed, edits, fix, date | 4 rows, no effect measured | <repo>/.claude/error-atlas.jsonl:1-4 |
| second-reader (proposal, NOT installed) | author-only checks | skill, on a new piece | reproduces each fault by script; plants bugs; "caught n of m" | 20, 18, 31 faults in three second readings | proposals SKILL.md |

## Mechanisms worth copying

1. Keep-alive ping. `claude -p --resume <id> ping` every ~50 minutes; measured re-read and write numbers in the table.
2. Cold-cache hold, once. `cache.keep`: gap longer than the TTL and context above `FLOOR = 20000` holds the message once, one line. TTL 1 hour on subscription, 5 minutes on API (REPORT row 10).
3. Goal as a stored fact. `goal: <one line> | done: <command>` stored in `scratch/goal/<session>.txt`, printed once, reprinted after compaction. A second, different goal prints one line and never refuses. Never infer a goal with a model.
4. Shutdown stub from disk facts: goal, branch or worktree, uncommitted files (capped), commits since start, last gate verdict, open `waiting_on` notes, `trim.pointer` files, last OPEN/Next block found by plain string search. The next SessionStart prints it; no new hook needed.
5. Stop hook that blocks once: `+ask` blocks one Stop when there is uncommitted work and the last reply has no RESULT, FILES or OPEN, guarded by `stop_hook_active` as in `rule_guard.py`.
6. Incident replay as regression: `benchGHM.py --incidents` types each line into a throwaway session and writes `want` and `got` into INCIDENTS.md. Lines run in order; a Prompt line follows the refusal it reports.
7. Refuse a known-bad config before the run: preflight refuses `autoCompactWindow` under 100,000, Claude Code's minimum (CLI 2.1.332: `n>=iF, iF=1e5`).
8. Paste, do not ask the model to read: `fill` pastes at most 120,000 bytes into the question, after round 2 counted lines with a shell command.
9. Fixture per workflow: `<name>.fixture.json {args, stubs}`; the selftest must reach every phase.
10. Chaos dry run: `flowGHM.py check` kills each agent once; a TypeError is a WARN; 3+ identical prompts and over 25 agents are WARNs with a rough cost line.
11. Distill once, record a hash: `distillGHM.py`, at most 12 bullets with the speaker's own words, sha256 recorded.
12. Copy, test, copy back: edit a copy of a live mod, run `claude plugin test <copy>`, copy back only when all pass.
13. Measure per session: context rent, characters x later replies in the same window. Bands are not randomized, so the 2x penalty is an upper bound.
14. Ground truth from transcripts: the compaction exam's arms were checked against per-request usage in transcripts, not the model's own claim.

## Limits and traps

### Dead, refuted, harmful, rolled back

- Concurrency cap and stagger: judged DEAD; refuses extra agents, says do not retry, 1 of 3 tasks lost.
- Subagent damping prompt: 0 spawns in 16 runs, $3.02 vs $3.20; not applied.
- Terse "caveman" prompts and RTK-style output filters: not worth it (output prose 3-5%; -5% to +1% in 1,740 runs). Memory or cache proxies: unsafe or unmeasured. Cutting CLAUDE.md further: not worth it.
- Automatic handoff at 200k: REMOVED. A live mod edit reached three sessions over 200k, which got an unasked handoff prompt; one tab's process ended, cause unknown.
- Re-read guard: same-slice re-reads 0.28 M of 4.56 M characters; not worth building.
- Hooks as a lever: largest hook over 7 days was after compaction at 32,493 tokens; not a lever.
- Moving big results into subagents saves about nothing.
- The token study: about $177 of hand work returned $6-11 of measured savings; no new paid token experiments unless Max asks.
- Thinking at 35.8% of rent: retracted (the count was encrypted signatures); true token rent unknown.
- "A third of Write text rewrites a path": overtaken by a narrower count (60 rewrites at 1k+, 0.30 M).
- DISABLE_NONESSENTIAL_TRAFFIC to shrink the system prompt: unproven, stops the updater; left off.
- Windows under 100,000 as a test: closed, Claude Code ignores them.
- Model-inferred goal: closed verdict.
- Helper-summary test ("row 21"): modelled $280-347 in 14 days, unproven; largest open lead, awaiting Max.
- Idle sessions re-bill the full context on return: 60 such returns cost $58 extra.
- Token counts do not predict the weekly limit: best weighting still 2.2x off.
- Start-context "before" numbers go stale when another session lands a cut mid-run.
- Headless `claude -p` does not show the attribution reminder or agent-deny savings (A/B 13,443 both ways).
- Blocked-call ledger row was noise: adding `is_error` cut it from 23,132 to 645 tokens.
- Hook message shortening: about 20 tokens per block.
- Keep-going nudges past 180k: p 0.0033, but p 0.30 without the 3 most-nudged sessions; leads only.
- Sonnet vs Opus price: not like for like.
- The "not controlled" helper comparison ($2.28 vs $0.24): saving unmeasured.

### Hard constraints and traps hit

- A window under 100,000 is ignored by Claude Code; no compaction happens. Preflight refuses it now.
- A worktree copy lacks `core.hooksPath`; run preflight from the main checkout.
- The email history rewrite (2026-11-30 13:52 UTC) changed every commit id; push only after the email check prints 0.
- In cloud sessions, auto mode refuses edits to `.claude/settings.json` hooks until Max approves.
- Messages to another session can be refused; Max then carries them.
- Glob at the workspace root timed out 50 of 137 times; a subfolder works.
- Weekly limit hit mid-workflow: 5, 17 and 12 agents errored; check headroom before a fan-out.
- Plugin hooks time out (limits 5 to 30 s); 1 of 10 tasks lost under a trim-hook timeout.
- A dry run is not a test: it said FLOW OK after 1 of 6 phases.
- "DONE" is the verdict to distrust: 6 of 54 wrong in a blind audit.
- Verifiers can be wrong: "Honesty verifier was wrong; fixed."
- Sessions skip reading when not told to paste.
- A prompt in a transcript is not proof Max typed it; the mod can submit prompts.
- A compaction summary drops what it was not told to keep.

### Outside sources and tools already judged

- Chroma: kept as evidence in REPORT. Other REPORT sources (METR, Breunig, Anthropic tool search, Mark et al.) are cited in REPORT's text and are not re-quoted here. REPORT's verdict on the family: "STRONG for actions. Weak for build-up".
- Video claims: "doubled paper rate" has no source; "contested" for the 4-hour deep-work claim; others in REPORT table.
- Oracle agent memory: "feedback on every use" idea kept in notes; no build verdict NOT IN CONTEXT.
- Second-reader skill: proposal, NOT installed; Max must say yes first.
- Do-not-reopen list: physics; do not import its reopen rule.

### Corrected or unproven

- Plugin hook limits must be raised again after any plugin or marketplace update.
- "Helpers switched off" 2026-10-31: no auto-titles in /resume afterwards.
- `CLAUDE_CODE_SUBAGENT_MODEL=sonnet` is set; test general-purpose subagents ran on Sonnet.

## Gaps for the lace

1. Task switch. Nothing records the objective or notices a task switch. Code idea: compare each prompt's file set and first noun phrase with the stored goal; print one line; never refuse.
2. Session end and subagent end. No SessionEnd, PostCompact or SubagentStop hook exists in `loadout/` (as of 11-20). Code idea: SubagentStop counts report lines and blocks above the 10-line cap.
3. Piece usage. No piece measures whether a piece is used. Code idea: extend `hook_time.py` (already reads transcripts) to count invocations per piece.
4. Done claims. Code idea: each DONE line must name a file, commit or exit code; a checker blocks Stop when one is missing.
5. Short prompts. Prompts of 6-20 characters averaged 500k weighted. Code idea: UserPromptSubmit asks for scope, done criterion and what not to do below a set length.
6. Fan-out cost before spawn: count agents x replies x context. Code idea: print `work_ledger.py` estimate before an Agent call; refuse only when limit headroom is short.
7. Model routing: Sonnet medium 10/10 at $0.174 a task; Opus medium 6 of 9 at $0.672. Nothing routes automatically; NOT IN CONTEXT whether a router exists.
8. Long-chat cue: the status cue at 180k is the only nudge. Code idea: a status-line cue that names the handoff command; no forced action.
9. Glob at the root (50 of 137 timed out). Code idea: rewrite to the nearest subfolder or refuse with the subfolder list; NOT IN CONTEXT whether a check exists.
10. Cache-cold hold: written, not measured live. Code idea: count gaps and held messages; compare cold resumes with and without the hold.
11. Compaction exam round 3: a compacting arm with 0 compactions is void. Code idea: grader marks such arms void automatically.
12. Second readings: one review pass is not enough (18 faults, then 31). Code idea: planted-bug selftests with "caught n of m"; PROP-1 is not installed.
13. Owner actions and open items: the self-sweep rule is prose. Code idea: Stop-time transcript sweep that blocks "done" while a Max item lacks evidence.
14. Output caps: 15 of 29 cut outputs reopened. Code idea: two reopens of one cut widen the cap for that file.
15. Verifier defects unmeasured. Code idea: seeded-defect files per verifier, run on each change.

## Evidence lines

Each line is a verbatim doc quote, checked by machine against the file named.

Q| <repo>/workshop/archived/brain/brain/savings/2026-10-31_usage-atlas-lessons.md | Reply count is the lever, not reply size. 12,762 replies were one tool call after one tool call: up to 40% of use.
Q| <repo>/workshop/archived/brain/brain/savings/2026-10-31_usage-atlas-lessons.md | The statusline now shows calls/reply over the
Q| <repo>/workshop/archived/brain/brain/savings/2026-10-31_usage-atlas-lessons.md | Tested: `claude -p --resume <id> ping` re-read 12,373 of 14,057 tokens from a 20-second-old cache and wrote 1,716.
Q| <repo>/workshop/archived/brain/brain/savings/2026-10-31_usage-atlas-lessons.md | ping every 50 minutes keeps a parked session warm for about 0.05C each against 2C on a cold return.
Q| <repo>/workshop/archived/brain/brain/savings/2026-10-31_usage-atlas-lessons.md | Wake-ups from background tasks cost 132 M in 16 days (16.8%).
Q| <repo>/workshop/archived/brain/brain/savings/2026-10-31_usage-atlas-lessons.md | Prompts of 6-20 characters averaged 500k weighted; 2k-10k briefs averaged 346k with fewer replies.
Q| <repo>/workshop/archived/brain/brain/savings/2026-10-31_usage-atlas-lessons.md | plans/PLAN.md was read 485 times (683k tokens).
Q| <repo>/workshop/archived/brain/brain/savings/2026-10-31_usage-atlas-lessons.md | `tools/plan_toc.py` writes plans/PLAN_TOC.md (44 sections with line
Q| <repo>/workshop/archived/brain/brain/savings/2026-10-31_usage-atlas-lessons.md | The output cap's go-backs: 15 of 29 cut outputs were opened again this week, each a round trip.
Q| <repo>/workshop/archived/brain/brain/savings/2026-10-31_usage-atlas-lessons.md | Notch loosened on 2026-10-31 (tight 100->200 lines, 5k->10k chars; auto-tight from 150k instead of
Q| <repo>/workshop/archived/brain/brain/savings/2026-10-31_usage-atlas-lessons.md | Replies after an error: 5.4%. Known causes: Glob at the workspace root (50 of 137 timed out; a subfolder works)
Q| <repo>/workshop/archived/brain/brain/savings/2026-10-31_usage-atlas-lessons.md | Not worth doing, per the research: terse "caveman" prompts (output prose is 3-5% here), RTK-style output filters
Q| <repo>/workshop/archived/brain/brain/savings/2026-10-31_usage-atlas-lessons.md | (-5% to +1% in 1,740 runs), memory or cache proxies (unsafe or unmeasured), cutting CLAUDE.md further.
Q| <repo>/workshop/archived/brain/brain/savings/2026-10-31_usage-atlas-lessons.md | Token counts on this PC do not predict the weekly limit (best weighting still 2.2x off across four walls).
Q| <repo>/workshop/archived/brain/brain/savings/2026-10-31_usage-atlas-lessons.md | Tested: lean-worker siblings spawned in one message each read 5,351 and wrote 5,718 at birth, identical.
Q| <repo>/workshop/archived/brain/brain/savings/2026-10-31_usage-atlas-lessons.md | Helpers switched off 2026-10-31 (settings): terminal title and its Haiku title request, away summaries, goal check-ins,
Q| <repo>/workshop/archived/brain/brain/savings/2026-10-31_cost-truth.md | Most of the bill: writes 45%, reads 24.5%, visible output 17%, thinking 13%. Prose is 6% of visible output by characters.
Q| <repo>/workshop/archived/brain/brain/savings/2026-10-31_cost-truth.md | A restart after /compact is about 71k; a note and /clear about 25k. With auto-compact off, hand off near 150-200k
Q| <repo>/workshop/archived/brain/brain/savings/2026-10-31_cost-truth.md | Leaving a session idle over an hour re-bills all of it at the write price: 60 of those cost $58 extra.
Q| <repo>/workshop/archived/brain/brain/savings/2026-10-31_cost-truth.md | Moving big results into subagents saves about nothing. Use subagents for parallel work or isolation.
Q| <repo>/workshop/archived/brain/brain/savings/2026-10-31_cost-truth.md | Bash heredocs with backslashes are blocked by the escape hook (133 times in 8 days): use Write.
Q| <repo>/workshop/archived/brain/brain/savings/2026-10-31_cost-truth.md | A third of Write text rewrites a path the session already wrote: Edit instead.
Q| <repo>/workshop/archived/brain/brain/savings/2026-10-31_cost-truth.md | Prices: Opus 5.5 $4 input, $8 1 h write, $0.20 read, $20 output; Sonnet 5.5 half that; Fable 5.1 2.5x Opus, reads 1.25x.
Q| <repo>/workshop/archived/brain/brain/savings/2026-11-02_context-rent.md | Rerun: `python tools/context_rent.py --last 140 --min-replies 50`
Q| <repo>/workshop/archived/brain/brain/savings/2026-11-02_context-rent.md | Over 180k holds 67% of replies and 80% of price (279.6 M of 350 M).
Q| <repo>/workshop/archived/brain/brain/savings/2026-11-02_context-rent.md | Work return by context size, price in input-token units per reply: 50-100k 20.6, 100-180k 20.1, over 180k 40.1.
Q| <repo>/workshop/archived/brain/brain/savings/2026-11-02_context-rent.md | Errors per reply fall with size (10.2%, 8.7%, 5.2%), so long sessions do not look sloppier, only dearer.
Q| <repo>/workshop/archived/brain/brain/savings/2026-11-02_context-rent.md | Same-slice re-reads of an unedited file: 0.28 M of 4.56 M Read characters, 53 results. Small: a re-read guard is not worth building.
Q| <repo>/workshop/archived/brain/brain/savings/2026-11-02_context-rent.md | Hooks: largest over 7 days is AFTER COMPACTION at 32,493 tokens, so hooks are not a lever.
Q| <repo>/workshop/archived/brain/brain/savings/2026-11-02_context-rent.md | Trap: thinking signatures are 22.4 M characters of encrypted base64 against 0.52 M of visible thinking.
Q| <repo>/workshop/archived/brain/brain/savings/2026-11-02_permanent-setup.md | Sonnet medium 10/10 real tasks at $0.174 a task; Opus medium 6 of 9 at $0.672 on its passes
Q| <repo>/workshop/archived/brain/brain/savings/2026-11-02_permanent-setup.md | its 3 failures logged at a false $0, so the prices are not like for like
Q| <repo>/workshop/archived/brain/brain/savings/2026-11-02_permanent-setup.md | 21.5% of asks past 300k took 44.6% of main-chat spend; $0.202 a reply against $0.076 at 50-100k
Q| <repo>/workshop/archived/brain/brain/savings/2026-11-02_permanent-setup.md | The token study. It cost about $177 by hand class and returned $6-11 in measured savings, Sonnet subagents aside (unaudited).
Q| <repo>/workshop/archived/brain/brain/savings/2026-11-02_permanent-setup.md | lean-worker unless the job needs web or nested agents; count agents x replies before a fan-out
Q| <repo>/workshop/archived/brain/brain/savings/2026-11-02_permanent-setup.md | "Keep going" nudges were 7.1% past 180k against 3.1% under it (27/381 and 23/747, p 0.0033), but without the 3 most-nudged sessions it is p 0.30.
Q| <repo>/workshop/archived/brain/brain/savings/2026-11-02_permanent-setup.md | Row 21's helper-summary test also needs Max's answer, since it is the largest open lead, modelled at $280-347 in 14 days.
Q| <repo>/workshop/archived/brain/brain/savings/savings.md | Fixed start context is about 6% of weekly spend at list price. Model choice, context length,
Q| <repo>/workshop/archived/brain/brain/savings/savings.md | Cache reads cost 5% of input on Opus 5.5 and Sonnet 5.5; tools/usage_meter.py weighs them at 10%.
Q| <repo>/workshop/archived/brain/brain/savings/savings.md | `CLAUDE_CODE_SUBAGENT_MODEL=sonnet` is set; a test general-purpose subagent ran on Sonnet. Pass
Q| <repo>/workshop/archived/brain/brain/savings/2026-10-31_card-hunt-lessons.md | A `lean-reader` turned about 300 KB of asks into a table for about 220k tokens with 3-5 tool calls.
Q| <repo>/workshop/archived/brain/brain/savings/2026-10-31_card-hunt-lessons.md | In a blind audit 6 of 54 sampled were wrong against 2 of 136 for REJECTED; re-reading 249 of them found 78 wrong or partial.
Q| <repo>/workshop/archived/brain/brain/savings/2026-10-31_card-hunt-lessons.md | It cut tool calls from 136 to about 60-90 for similar rows.
Q| <repo>/workshop/archived/brain/brain/savings/2026-10-31_card-hunt-lessons.md | A tv-tests `check.bat` costs 49 minutes on this PC under load.
Q| <repo>/workshop/archived/brain/brain/savings/2026-11-01_live-mod-incident.md | Automatic handoff is removed. The 2.9 billion token figure (sessions past 180k went on a mean 395 more requests, 14 days) still stands
Q| <repo>/workshop/archived/brain/brain/savings/2026-11-01_live-mod-incident.md | Do instead: copy the mod folder, edit and run `claude plugin test <copy>`, and copy files back only when all pass.
Q| <repo>/workshop/archived/brain/brain/savings/2026-11-01_live-mod-incident.md | Also wrong: Max had not asked for automatic handoff. It was Claude's own reading of "apply all our tests".
Q| <repo>/workshop/archived/brain/brain/savings/2026-11-01_applied.md | A ledger row can be noise: adding `is_error` to the blocked-call test cut it from 23,132 to 645 tokens, which changes which hooks look worth trimming.
Q| <repo>/workshop/archived/brain/brain/savings/2026-11-01_applied.md | Hook messages: the escape hook already said what to do; shortening to one line saves only about 20 tokens a block.
Q| <repo>/workshop/archived/brain/brain/savings/2026-11-01_applied.md | Headless `claude -p` does not show the attribution reminder or agent-deny savings: an A/B gave 13,443 both ways.
Q| <repo>/workshop/archived/brain/brain/savings/2026-11-01_applied.md | `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC` shrinks the system prompt by about 500 tokens in /context but also stops the updater: unproven, left off.
Q| <repo>/workshop/archived/brain/brain/savings/2026-11-01_applied.md | A start-token "before" goes stale when another session lands a CLAUDE.md cut mid-run: my /context went 14k to 11.7k
Q| <repo>/workshop/vaults/sources/research/2026-11-20_deep-work-for-ai-workflows/REPORT.md | Focused context beats full context on all 18 models Chroma tested.
Q| <repo>/workshop/vaults/sources/research/2026-11-20_deep-work-for-ai-workflows/REPORT.md | The mind tires; about 4 h of deep work a day | Contested | Willpower-as-fuel failed a
Q| <repo>/workshop/vaults/sources/research/2026-11-20_deep-work-for-ai-workflows/REPORT.md | No source found for "doubled paper rate".
Q| <repo>/workshop/vaults/sources/research/2026-11-20_deep-work-for-ai-workflows/REPORT.md | STRONG for actions. Weak for build-up: "no piece has an uninstaller" (`presetGHM.py`).
Q| <repo>/workshop/vaults/sources/research/2026-11-20_deep-work-for-ai-workflows/REPORT.md | GAP. Nothing records the session's objective or notices a task switch.
Q| <repo>/workshop/vaults/sources/research/2026-11-20_deep-work-for-ai-workflows/REPORT.md | GAP. No SessionEnd, PostCompact or SubagentStop hook exists in `loadout/`.
Q| <repo>/workshop/vaults/sources/research/2026-11-20_deep-work-for-ai-workflows/REPORT.md | GAP as a mechanism: "GithubMaster has no piece that measures whether a piece is used"
Q| <repo>/workshop/vaults/sources/research/2026-11-20_deep-work-for-ai-workflows/REPORT.md | GAP. No piece sets the TTL, sees idle gaps or schedules runs.
Q| <repo>/workshop/vaults/sources/research/2026-11-20_deep-work-for-ai-workflows/REPORT.md | `kits/cache/cache.keep` (PreModelSwitch, `FLOOR = 20000`).
Q| <repo>/workshop/vaults/sources/research/2026-11-20_deep-work-for-ai-workflows/REPORT.md | Never infer a goal with a model (that is a closed verdict).
Q| <repo>/workshop/vaults/sources/research/2026-11-20_deep-work-for-ai-workflows/REPORT.md | Max starts a prompt with `goal: <one line>`, optionally with
Q| <repo>/workshop/vaults/sources/research/2026-11-20_deep-work-for-ai-workflows/REPORT.md | Writes a ready-to-resume stub into the workspace's existing handoff folder, using the handoff template's headings.
Q| <repo>/workshop/vaults/sources/research/2026-11-20_deep-work-for-ai-workflows/REPORT.md | Space walls: `guards/layout`, `guards/dupes`, `guards/rules`, `kits/deny`
Q| <repo>/workshop/vaults/sources/research/2026-11-20_deep-work-for-ai-workflows/REPORT.md | the layout guard already prints the newest handoff (CAP 3,000 B)
Q| <repo>/workshop/vaults/sources/research/2026-11-20_deep-work-for-ai-workflows/REPORT.md | It installs with `install.py` through `settings_merge` (with the 1800 s `LIMIT`), carries `--selftest`, prints nothing when clean
Q| <repo>/workshop/vaults/sources/research/2026-11-20_deep-work-for-ai-workflows/REPORT.md | Its start is 8,106 B, of which the map is 8,022, and Max kept the map whole on measured evidence.
Q| <repo>/workshop/vaults/sources/research/2026-11-20_deep-work-for-ai-workflows/README.md | resume 2,623 B -> 752 B, 0 B unchanged, on a `full` workspace; fresh start unchanged.
Q| <repo>/workshop/vaults/sources/research/2026-12-04_workflow-design-lenses/README.md | WARN over 25 agents; a rough cost line on every check
Q| <repo>/workshop/vaults/sources/research/2026-12-04_workflow-design-lenses/notes/3_repo_lessons.md | First live githubmaster run: plan 6 agents 455k tokens, build 4 agents 442k (e67a4345).
Q| <repo>/workshop/vaults/sources/research/2026-12-04_workflow-design-lenses/notes/3_repo_lessons.md | Multi-agent ~15x chat tokens, agents ~4x (A/ideas/2026-10-31_lean-protocol.md:178; usage-atlas/research_2_builders.md:31).
Q| <repo>/workshop/vaults/sources/research/2026-12-04_workflow-design-lenses/notes/3_repo_lessons.md | Cache TTL: subagents, workflows, forks get 5 min cache unless CLAUDE_CODE_SUBAGENT_PROMPT_CACHE_TTL set
Q| <repo>/workshop/vaults/sources/research/2026-12-04_workflow-design-lenses/notes/3_repo_lessons.md | Per-helper first reply: Sonnet helper median $0.022, first ctx ~11k tokens (140 helpers
Q| <repo>/workshop/vaults/sources/research/2026-12-04_workflow-design-lenses/notes/3_repo_lessons.md | Median $2.28 (general-purpose) vs $0.24 (lean-worker) is not controlled; saving unmeasured
Q| <repo>/workshop/vaults/sources/research/2026-12-04_workflow-design-lenses/notes/3_repo_lessons.md | Verifier subagents: 31 runs, $66, open question whether they found real defects
Q| <repo>/workshop/vaults/sources/research/2026-12-04_workflow-design-lenses/notes/3_repo_lessons.md | Weekly usage limit hit mid-workflow: 5, 17 and 12 agents errored
Q| <repo>/workshop/vaults/sources/research/2026-12-04_workflow-design-lenses/notes/3_repo_lessons.md | Generic dry-run stubs stop at the script's own validation: dry run reached 1 of 6 phases yet printed FLOW OK.
Q| <repo>/workshop/vaults/sources/research/2026-12-04_workflow-design-lenses/notes/3_repo_lessons.md | Concurrency cap CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS refuses extra agents and says do not retry; 1 of 3 tasks lost
Q| <repo>/workshop/vaults/sources/research/2026-12-04_workflow-design-lenses/notes/3_repo_lessons.md | Subagent damping prompt: 0 spawns in 16 runs, $3.02 vs $3.20, not applied
Q| <repo>/workshop/vaults/sources/research/2026-12-04_workflow-design-lenses/notes/3_repo_lessons.md | 1 of 10 task lost under a trim hook timeout
Q| <repo>/workshop/vaults/sources/research/2026-12-04_workflow-design-lenses/notes/3_repo_lessons.md | Verifier can be wrong: "Honesty verifier was wrong; fixed. Same failure mode hit sql and intervals"
Q| <repo>/workshop/vaults/sources/research/2026-12-04_workflow-design-lenses/notes/3_repo_lessons.md | "Six new pieces each built, reviewed, fixed and confirmed by separate agents" still needed a 2nd and 3rd reading: 18 faults, then 31 faults found
Q| <repo>/workshop/vaults/sources/research/2026-12-04_workflow-design-lenses/notes/3_repo_lessons.md | Pattern: separate verifier agent per package, with planted-bug selftests (32 of 33 planted bugs caught, ff15aef9).
Q| <repo>/workshop/vaults/sources/research/2026-12-04_workflow-design-lenses/notes/3_repo_lessons.md | Fixture lesson: first live run stood in for a test; ship a fixture with every script the writer writes (e67a4345).
Q| <repo>/workshop/vaults/sources/research/2026-12-04_workflow-design-lenses/notes/3_repo_lessons.md | Test whether verifier subagents find real defects vs cost (open-tasks.md:46).
Q| <repo>/workshop/vaults/sources/research/2026-12-04_workflow-design-lenses/notes/3_repo_lessons.md | D180: rules are "design hints", never enforced; ask before adopting a hint.
Q| <repo>/workshop/vaults/perm handoffs/2026-12-02_0250_8bb5a5b4_handoff.md | Round 1 used window 80,000, which Claude Code ignores (minimum 100,000): no arm compacted.
Q| <repo>/workshop/vaults/perm handoffs/2026-12-02_0250_8bb5a5b4_handoff.md | Round 2: sessions counted lines with a shell command instead of reading; peaks 190,000 to 251,000; no compaction.
Q| <repo>/workshop/vaults/perm handoffs/2026-12-02_0250_8bb5a5b4_handoff.md | Round 2's ceiling lost 4 turns to cache.handoff holding every stop for a note the headless session could not write.
Q| <repo>/workshop/vaults/perm handoffs/2026-12-02_0250_8bb5a5b4_handoff.md | Sessions skip reading: fill turns paste the text.
Q| <repo>/workshop/vaults/perm handoffs/2026-12-02_0250_8bb5a5b4_handoff.md | Caught from the transcripts' per-request usage.
Q| <repo>/workshop/vaults/perm handoffs/2026-12-02_0250_8bb5a5b4_handoff.md | A window under 100,000 is silently ignored: benchGHM preflight refuses it.
Q| <repo>/workshop/vaults/perm handoffs/2026-12-02_0250_8bb5a5b4_handoff.md | A worktree copy lacks core.hooksPath, so a preflight run from a worktree fails a gate check: run preflight from the main checkout.
Q| <repo>/workshop/vaults/perm handoffs/2026-12-02_0250_8bb5a5b4_handoff.md | Windows under 100,000 in a test: closed (Claude Code ignores them); reopen only if the CLI's minimum changes.
Q| <repo>/workshop/vaults/perm handoffs/2026-12-02_0250_8bb5a5b4_handoff.md | a compacting arm with 0 compactions is void.
Q| <repo>/workshop/vaults/perm handoffs/2026-12-02_0250_8bb5a5b4_handoff.md | The email rewrite (2026-11-30 13:52 UTC) changed every commit id: work only from a fresh clone or from branches made after it
Q| <repo>/workshop/vaults/perm handoffs/2026-12-02_0250_8bb5a5b4_handoff.md | Live and unsolved: round 3's outcome; the handoff note's folder against the layout guard.
Q| <repo>/workshop/vaults/perm handoffs/2026-12-01_0048_012R3Cnd_installer-and-bench-refresh.md | In cloud sessions, auto mode refuses edits to `.claude/settings.json` hooks and `git config core.hooksPath`
Q| <repo>/workshop/vaults/perm handoffs/2026-12-01_0048_012R3Cnd_installer-and-bench-refresh.md | Messages to another session can be refused (`elevated_session_untrusted_device`); Max then carries them.
Q| <repo>/workshop/vaults/perm handoffs/2026-12-01_0048_012R3Cnd_installer-and-bench-refresh.md | sure-quality lists it and its hook file was in `.claude/hooks`, but
Q| <repo>/workshop/vaults/perm handoffs/2026-12-01_0048_012R3Cnd_installer-and-bench-refresh.md | One real bug: the script puts `~/.local/bin` on its
Q| <repo>/workshop/vaults/perm handoffs/2026-12-01_0048_012R3Cnd_installer-and-bench-refresh.md | the bench's `--plan-stop` guard stopped it with the plan's week at 82% (limit 70%).
Q| <repo>/workshop/vaults/perm handoffs/2026-11-30_0438_3d5b78d9_handoff.md | Breeders mostly did not use the soup: `skill_soup.py` child names came out garbled (`led-a-ledger`), so 13 of 14 bred by hand with the cross-breed operators.
Q| <repo>/workshop/vaults/perm handoffs/2026-11-30_0438_3d5b78d9_handoff.md | Builder worktrees were made from 1f641222 (PR 100 merge), an ancestor of our head, not from 26d9987c
Q| <repo>/workshop/vaults/perm handoffs/2026-11-30_0438_3d5b78d9_handoff.md | Brain repo is attached read-only (push access was refused by the auto-mode classifier).
Q| <repo>/workshop/vaults/perm handoffs/2026-11-30_0438_3d5b78d9_handoff.md | Builders need Bash approval from Max; with no approval they stall. Meanwhile: nothing.
Q| <repo>/workshop/vaults/perm handoffs/2026-11-30_1000_012R3Cnb_native-floor-and-owner-hooks.md | "Do I merge yet?" was a question Max had to ask Claude, and Claude
Q| <repo>/workshop/vaults/perm handoffs/2026-11-30_1000_012R3Cnb_native-floor-and-owner-hooks.md | ghm-lean's C++ port: the worker was stopped before writing anything. Same method as `find.cpp`.
Q| <repo>/workshop/vaults/perm handoffs/2026-11-30_1000_012R3Cnb_native-floor-and-owner-hooks.md | Do not tell Max again that GitHub jobs do not run (billing): he knows.
Q| <repo>/workshop/vaults/perm handoffs/2026-11-30_1000_012R3Cnb_native-floor-and-owner-hooks.md | watch.merge passed its selftest and still had 3 bugs on the real
Q| <repo>/workshop/vaults/perm handoffs/2026-11-30_1000_012R3Cnb_native-floor-and-owner-hooks.md | Hooks that read CI must tell the two apart (annotations:
Q| <repo>/workshop/vaults/perm handoffs/2026-11-30_1000_012R3Cnb_native-floor-and-owner-hooks.md | Starting Python is ~40 ms of every hook.
Q| <repo>/workshop/vaults/perm handoffs/2026-11-30_1000_012R3Cnb_native-floor-and-owner-hooks.md | Mark owner actions with "👉 YOU:" (owner.todo depends on it).
Q| <repo>/workshop/bench/INCIDENTS.md | Generated by `workshop/bench/benchGHM.py --incidents` from `incidents.txt`. Never edited by hand.
Q| <repo>/workshop/bench/INCIDENTS.md | a denied command ran through hc and staged two files
Q| <repo>/workshop/bench/INCIDENTS.md | 2026-11-18: a session was refused a second copy and Max typed his next message knowing nothing
Q| <repo>/workshop/bench/INCIDENTS.md | a compaction summary drops what it was not told to keep
Q| <repo>/workshop/vaults/proposals/second-reader/SKILL.md | Three second readings of the repo's pieces (2026-11-24, ticket 19 "Corrections") found 20, 18 and 31 faults that the
Q| <repo>/workshop/vaults/sources/VAULT.md | Each source becomes one note in `insights/`: at most 12 bullets, each with the speaker's own words. The note
Q| <repo>/workshop/vaults/sources/VAULT.md | `verified:` stays empty until someone checks a note
Q| <repo>/workshop/vaults/upkeep/VAULT.md | Plugin hooks ship limits of 5 to 30 s; on this PC they run slower than that when many sessions are open.
Q| <repo>/workshop/vaults/upkeep/VAULT.md | Raising only the cache left the timeouts in place until 2026-11-20.
Q| <repo>/workshop/vaults/upkeep/VAULT.md | raise the plugin limits again, after any plugin or marketplace update
Q| <repo>/workshop/vaults/rules/harness-do-not-reopen-list.md | This list exists to prevent accidental or sentimental revival of paths that were sealed or pressure-tested under full Multi-Protocol Stack discipline.
Q| <repo>/workshop/vaults/rules/harness-self-sweep-before-done.md | Before listing what is left, or saying anything is complete, run the transcript sweep and reconcile it with the open
Q| <repo>/workshop/vaults/rules/harness-keystone.md | Before declaring anything done, state the strongest reason it might be wrong and run the check that would show it (§4).
Q| <repo>/workshop/vaults/rules/batch.md | Every turn re-reads the whole context, so turns are the cost.
Q| <repo>/workshop/vaults/rules/noreread.md | Never print a file, or a part of one, that you already printed in this session: it is still in your context.
Q| <repo>/workshop/vaults/rules/VAULT.md | written 2026-11-25 for ticket 22, each aimed at a cost the deep mine of ticket 20 found (turns, re-reads, test runs, wide reads)
Q| <repo>/workshop/vaults/rules/harness-stop-wasting-tokens.md | no tests unless I ask for them or they improve the software
Q| <repo>/workshop/vaults/rules/harness-keystone.md | if two consecutive cycles add zero progress units, stop building.
Q| <repo>/workshop/vaults/rules/harness-keystone.md | Write the acceptance check first, run it, watch it FAIL for the stated reason, then build.
Q| <repo>/workshop/archived/brain/brain/savings/2026-10-31_usage-atlas-lessons.md | Cost: sessions no longer get auto-titles in /resume.
Q| <repo>/workshop/archived/brain/brain/savings/2026-11-01_live-mod-incident.md | Also, a prompt in the transcript is not proof Max typed it: the mod can submit prompts.
Q| <repo>/workshop/archived/brain/brain/savings/2026-11-02_context-rent.md | Write bodies are real work, not waste: tools/write_overlap.py, 136 transcripts, 1,767 Writes, 6.51 M characters
Q| <repo>/workshop/archived/brain/brain/savings/2026-11-02_context-rent.md | Bands are not randomized: big jobs reach big contexts.
Q| <repo>/workshop/vaults/sources/research/2026-11-20_deep-work-for-ai-workflows/REPORT.md | Every line is a fact read from disk or the transcript: the goal line (if piece 2 is installed), branch/worktree, uncommitted files (capped)
Q| <repo>/workshop/vaults/sources/research/2026-11-20_deep-work-for-ai-workflows/REPORT.md | `+ask` blocks one Stop (`stop_hook_active` guard, as in `rule_guard.py`) when there is uncommitted work
Q| <repo>/workshop/vaults/sources/research/2026-11-20_deep-work-for-ai-workflows/REPORT.md | A second, different `goal:` in the same session prints one line
Q| <repo>/workshop/vaults/sources/research/2026-11-20_deep-work-for-ai-workflows/REPORT.md | If the gap is longer than the cache TTL and the context is above `cache.keep`'s `FLOOR = 20000`, it holds Max's message once
Q| <repo>/workshop/vaults/perm handoffs/2026-12-02_0250_8bb5a5b4_handoff.md | preflight refuses an autoCompactWindow under 100,000 (Claude Code's minimum, `NLs`: n>=iF, iF=1e5 in CLI 2.1.332)
Q| <repo>/workshop/bench/incidents.txt | `python workshop/bench/benchGHM.py --incidents` types each
Q| <repo>/workshop/vaults/sources/research/2026-12-04_workflow-design-lenses/README.md | the dry run again once per agent with that agent dead; a TypeError is a WARN
Q| <repo>/workshop/vaults/sources/research/2026-12-04_workflow-design-lenses/README.md | 3+ identical prompts is a WARN; designer lenses are a deck of 7, never clones
Q| <repo>/workshop/vaults/sources/research/2026-12-04_workflow-design-lenses/notes/3_repo_lessons.md | Fix: fixtures (<name>.fixture.json {args,stubs}) per workflow, --selftest requires all phases reached (e67a4345).
Q| <repo>/workshop/vaults/sources/insights/2026-11-16_oracle-agent-memory.md | Record feedback on every use (helpful, stale, irrelevant, harmful) and feed it back into ranking and lifecycle decisions.

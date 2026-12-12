# remaining_c: rows 7, 8, 9, 12, 13, 15, 16, 2026-11-01 (session after da4dfb85's handoff)
Scripts run: pipeline/rows_scan.py and pipeline/fails_by_version.py, read only, 14 days of transcripts. No benchmark.

## test_nightly failures
Not caused by the dry run or the plant.py work. 425b2e62 and 941b2fb8 (11-01) added factory-tick, factory-aftercare, factory-feedback to tools/nightly.py and did not update experiments/test_nightly.py. Lists updated, 860aa9a9; 24 pass.
The 28 dry-run lines from 21:39Z: tools/doctor.py and catchup_eta.py filter dry_run, so no harm there. tools/status.py prints the last line raw, so it shows a dry-run line until the next real night. Lines left in place.

## Row 7: closed
LIVE: plant.py one run 75 to 33 tokens (-56%); 10 tests pass, rerun here. DEAD: nightly.py 28 tokens a run. maestro.py nothing to cut. Limit: one run, and plant's 85.6k in 14 days would only fall by that share on similar output.

## Row 8: DEAD, by bound, no spawn run
14 days: 58 lean-worker spawns, 1,470 requests, median first request 10,792. Whole CLAUDE.md 1,100 tokens (board #14). Most it could save: 1,100 x 1,470 x $0.30/M = $0.49, plus 58 x 1,100 x $3.75/M = $0.24, so $0.73 in 14 days. It would take the Never list from helpers that hold Edit and Bash. Not applied. Not measured: a real with-and-without start; the bound does not need one.

## Row 9: closed
Version regroup (requests, mean tokens carried, failed per 100 requests):
2.1.292 872, 440,862, 4.8. 2.1.296 1,803, 392,412, 3.8. 2.1.301 4,650, 330,386, 5.4. 2.1.302 1,896, 328,929, 3.7. 2.1.311 673, 94,187, 5.6. 2.1.314 5,953, 144,587, 8.2. 2.1.316 1,590, 163,350, 6.8.
The fall in carried tokens lines up with our own cuts and with new versions alike, so no version effect can be claimed.
Failed calls, 2.1.301-302 (321 in 6,546 requests) against 2.1.314-316 (598 in 7,550): largest rises per 100 are Ripgrep timeouts 0.09 to 0.85, Bash guard blocks 0.31 to 0.74, Edit before Read 0.05 to 0.40. The Edit retry and the .ignore refusal went live during the later window, so this window mixes before and after.
Burn gauge: DEAD. statusline.py already shows plan usage left per window from the real meter; the proposed gauge would be a transcript-based floor of the same thing.
RAM gate: not answerable from old rows (goal 82: 152 of 205 no reading). Goes with row 19.

## Row 12: closed
Guard start, imports only, so no chain record, 7 runs each, machine busy: no flags 265 ms, -B 297, -S 219, -S -B 291. Row's -S -B: no gain. -S alone about 46 ms, no tokens, and it hides site-packages from an engine with lazy imports I did not trace. DEAD, not applied. Not covered: the real handle path.

## Row 13: closed
227M against 244M: DEAD as unanswerable. No note found records the window or command behind either figure, so nothing can be rerun against them. Cause not established. Size 7%.
280 refill drafts and the 10,000-skill plan: not token work. Held by the primordial-soup plan (PLAN.md lines 86, 273; REACTOR_REGISTER RG3). Left there.

## Row 15: DEAD
Token Economizer: claims 23.6-30.9%, its own test; the channel's two small tests about 21-29%, mostly pruning unused tools, already done here (lean-protocol s9). Its stuck check built here fires 18 times, about $1.91 in 14 days (row 6). Not installed.

## Row 16: stays open, recheck 11-15
Since 15:00Z (trim2_live.txt is dated 15:22Z, so the first 22 minutes may predate the silencing), one main session started and passed 100k: 25538050, 76 requests, peak 303,678, failed 3.9 per 100 against 9.0 before, no compaction. One session cannot show a failure signal either way. Rerun pipeline/rows_scan.py on 11-15 with the usage compare.

## Row 14: docs done, videos partly, books not read
Docs: research3_docs.md, 10 pages, 23 findings, doc claims only. Its three test picks are already settled here: tool trim live (11,874 to 6,378), prompt suggestions and recap already off (settings.json lines 8 and 213), Haiku tested 5 of 10 and not applied. Limits: several pages searched rather than read line by line; changelog 25 of the newest 30 entries.
Videos: the block had lifted. One probe of Ib5GBkD555M (not among the picks) passed, then 50 of the 90 unread were picked by title: 10 pulled, 1 had no transcript, 1 hit IpBlocked, the 38 after it not tried. 6 of the 11 pulled were digested (digests/captions_2026-11-01.md); 5 not, by title off topic or too general (Altman, MCP vs API twice, agents explained, the probe). The other 39 unread were not tried. Picks: repeated scripts into a skill is already goal 74 and row 5; prefetch at start DEAD by path hints, 215 of 322 turns searched nothing first; plan in a separate session needs the queue, so it joins row 24. None of the speakers shows a test.
Issue threads beyond the first page: not read, 16157 alone has 1,400+ comments. Books: 35 not read, by decision, with the week projected about 118%, and they hold nothing about this PC.
Retry: PYTHONPATH=<scratch>/pylib python -B pipeline/pick_caps.py <scratch> --pull. It stops at any block.

## Other leftovers checked
Stray worktree agent-a85508a9a40f0e44d: gone. Branch lean-bench-cloud: not on origin, so the cloud benchmark never landed. COLD_USD_PER_M: no longer in the mod (items 44, 59).

## Max's rulings, evening: rows 10 and 33
Row 10. TOPIC SWITCH: already off before he ruled; tools/remove_nonpaying_hooks.py took it out of settings, and no settings file names it. The 4,799 in the ledger were fires from before that, so my "18k per 2 days" overstated what was left to save. AFTER COMPACTION shortened: stamps dropped, each ask capped at 220 instead of 350, shorter header; all 15 asks and the plan line stay. Same 4 real transcripts 8,229 to 6,064 characters, -26%. tools/hooks/test_after_compact.py 8 pass. Not yet seen in a real compaction.
Row 33. Cold gate retired on Max's word ("assume"). Taken out of the mod: coldHold, freshFromNote, the cold question with Send anyway and Fresh from note, their constants. Tests: 7 failing and 4 passing that covered only the gate removed, 1 unused helper. On a copy, then live: 119 pass 7 fail became 115 pass 0 fail. Backups tools.tsx and tools.test.tsx .bak-coldretire-2026-11-01. brain/cold_note.py moved to brain/_archive/2026-11-01_cold_note.py.

## Issue threads, by script
All comments of the 16 issues pulled with gh api, 2.1 M characters; 92938 returned none. Not read whole: filtered by setting names we do not hold and by lines reporting a fix with a number. Read in full only the end of 86879.

## Hidden agent_summary calls: the largest open lead (row 21)
Issue 86879, a commenter reading the bundles and logging with --debug-file on 2.1.309-2.1.314: a background Agent-tool helper gets a summary call about every 30 s when its transcript changed. These are not in transcripts. Logged usage 2.8k-13k fresh input and 195-526 output per call. Claims 10-26% of spend for others. Nobody here has seen it on our PC.
Our exposure, MODEL by their method (pipeline/agent_summary_model.py), 14 days, 315 helpers: 5,382 calls, $280 (cache read plus 65 output) to $347 (plus 2.8k fresh input, 200 output), against $789 visible helper spend and $2,171 total, so 13-16% of total. Prices are the script's assumed list. It treats every helper as background and the feature as on; if either is false the figure falls.
Off switch: none supported. CLAUDE_CODE_FORK_SUBAGENT=0 stops them only in an interactive session, by that commenter's tests; another report says it failed on Linux, the commenter blames a settings entry. It also removes subagent_type fork, used 2 times of 321 helpers here. NOT applied: unproven on this PC, and it may hide progress text on helpers. Test: b23_summaries.py both arms, row 21. It needs one extra interactive Claude, so it stays paused on Max's "not yet".

## Root Grep timeouts: cause found, cold disk cache
The same ripgrep search at the root: first run over 45 s (killed), then 2.6, 2.7, 2.9, 2.0 s. --hidden makes no difference warm, and adds 92 files of 8,891. My first reading blamed --hidden from one out-of-order pair; the interleaved repeat killed it. So the 20 s limit trips when the file cache has been pushed out, which fits this PC's 3.9 GB. Inferred from one cold run. Without skill-library (3,798 files) 1.0 s warm; not excluded, since searches there are real work. No fix made: scoped searches already avoid it.

## Small fixes and leftovers
pulse.ps1: open notes count for 14 days, not 2, and Status DONE counts as closed; it now shows 2 open, both real. sleep.py: a path cut at a wildcard is no longer a dead pointer (checked on `plans\MAX_*.md`; sleep.py itself not run, its sources reach the packet).
7 handoffs closed, each with its rows named. db02b806's 0256 left open for its owner.
10-28 nightly exit 1: Alpaca could not be reached (URLError), so a network failure, not ours. No nightly on 11-01: Sunday, the task runs Tuesday to Saturday.
maestro cost --listing's 218,920 tokens is an estimate over skills not in the start listing; the billed listing is 1,142 tokens. Closed. 273 PostToolUse errors: the is_error fix explains the same class, not recounted. 36-40k start: now 12,252.

## Max's "adress these fully" and "proceed to every row"
Row 21. pipeline/b24_summaries.py written because b23 could not show the effect: its off arm set a variable that does nothing interactively, and its helper made one long blocking call, which the timer skips. The classifier refused a script launching an interactive Claude ([Create Unsafe Agents]); not worked around. Not run. Max can run it (command in the handoff).
Root search timeouts. The engine's shared ripgrep function reads CLAUDE_CODE_GLOB_TIMEOUT_SECONDS (read in the 2.1.316 bundle), for Grep as well as Glob. Set to 60 in ~/.claude/settings.json, backup .bak-globtimeout-2026-11-01. New tabs only. Not yet seen to stop a timeout; the error text will still say 20 s.
10-28 nightly. alpaca_daily.fetch now asks again after a dropped connection, up to 6 tries, then stops with the old message. 2 new tests. tv-harvest check 324 of 324, f66fca9, pushed. My first check failed because the 2 tests were not in tests.json: one CHECK FAILED row in shared/registry.chain.jsonl, 11-01 19:4x, mine.

## Rows 19, 20, 25
Row 19, explained: not the trim. Both arms time out at the 900 s limit, on tasks whose passes often run long: screener_jumps passes 466-685 s, timed out 3 of 5 in the plain arm and helper arm rows; core_signing_chain 75-753 s, one timeout in each arm. Free memory 622-870 MB at the timeouts, so the 500 MB wait did not catch them. Why a run sometimes takes over 900 s is not shown.
Row 20, n=1, no null pair: general-purpose 5 of 5, $1.025. lean-worker 4 of 5, $0.551, its miss a screener_jumps timeout at $0 logged. On the 4 both passed: $0.733 against $0.551, -24.8%.
Row 25, flip test, 20 points in 12 sessions, $3.28: summary only 19 of 20 differ from the real next action, full context 16 of 20, both 15; only summary 4 (p02, p12, p17, p19), only full 1. A gap of 3 of 20 cannot be told from noise, and 80% with full context means the judge's bar or the task dominates. In p12 and p17 the summary named a stale next step while full context and the session agreed; suggests real loss, does not prove it. Summary-length curve not run: this noise would swamp it. No change made.

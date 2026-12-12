# Everything still owed on Max's token job, 2026-11-01 (session da4dfb85)
Source: the 0f77bdf2 handoff, this session's asks, 2026-10-31_open-tasks.md, handoff-backlog, ten-picks-tests, open_items_2026-11-01.md. Mark a row with its result when closed; do not delete it. State: NOW = Claude can do it with no heavy job. RAM = needs memory, paused on Max's word until MT5 is healthy and he says go. MAX = needs his hand or his word. DATE = cannot run before then.

## NOW
1. [x] Item 20: bring lean-protocol.md and lean-experiments.md up to date, including corrections listed in open-tasks. DONE: protocol s13 and experiments board results added (remaining_a.md).
2. [x] Item 43 and open-tasks Corrections: tell Max the old disclosures, in the final report. RESULT: Told in the 17:00 report; repeated at close.
3. [x] Item 42: put the guard-chain count (198 rows, 7 CHECK FAILED) in the final report. RESULT: Told in the 17:00 report; repeated at close.
4. [x] Goal 75: better message on the heredoc block, top repeated failure, 63 calls, $6.47. (message now names Write-to-scratchpad then run; hook runs skill-library copy)
5. [x] Goal 74: build the four script candidates: Write then gh comment, edit-test-lint loop, Agent fan-out loop, grep then sed. (post_issue.py, quick_check.py built; fan-out and grep-sed not scriptable)
6. [x] Stuck check and learn-repeated-failures (unused_ideas 19, skill_ideas). (tools/stuck_check.py: 18 fires in 14 d, about $1.91)
7. [x] Minify our own tools' output (unused_ideas 18). RESULT: LIVE plant.py -56% on one run; DEAD nightly.py 28 tokens; maestro nothing to cut (remaining_c.md).
8. [x] omitClaudeMd on lean-worker (unused_ideas 15): needs one start measure. RESULT: DEAD: at most $0.73 in 14 days (58 spawns, 1,470 requests), and it would hide the Never list from helpers. By bound, no spawn run.
9. [x] Rest of unused_ideas and skill_ideas marked untested: 175k nudge (now done by the 180k question), ListAgents, role lines, off-transcript spend, cluster bootstrap, version tag, burn gauge, hook ledger re-run, RAM gate against timeouts. PARTLY: 175k nudge, ListAgents, role lines, off-transcript spend, cluster bootstrap closed; version tag, burn gauge, hook ledger re-run, RAM gate left (remaining_a.md). RESULT: CLOSED: version regroup done, confounded; burn gauge DEAD, the status line already shows the real meter; RAM gate moved to row 19, old rows hold no reading (remaining_c.md).
10. [x] Item 28: hook ledger trims still marked TRIM; recheck the suspect 16,438 figure. PARTLY: 16,438 was inflated (now 635); AFTER COMPACTION 13,470 TRIM and TOPIC SWITCH DROP? await Max. RESULT: DONE on Max's yes: TOPIC SWITCH already off; AFTER COMPACTION -26%.
11. [x] Item 26: were the 3 numbers-auditor DIFFERS real defects? DONE: yes, small real ones (counts, wording), none in trading.
12. [x] Item 65: harvest cause of the 6,772 s night; item 27 follow-up (-S -B on the guard, now possible after the import fix). HARVEST HALF DONE: pause not the cause, data cannot name one; -S -B follow-up not done. RESULT: CLOSED: harvest cause not nameable from the data; guard flags DEAD, -S 46 ms, -B nothing, no tokens, not applied.
13. [x] Backlog C items: 227M against 244M usage gap, pre.py uv_spawn failure, carta-investors block, Glob and Grep root timeouts (31 of 548 scoped Grep), Sleep REVIEW dead pointers, pulse OPEN count hiding open notes, 280 refill drafts, 10,000-skill plan text. PARTLY: gap 227M/244M not run (80 s), uv_spawn, carta, Sleep pointers, pulse and Grep timeouts answered; 280 refill drafts and skill plan text untouched (remaining_a.md). RESULT: CLOSED: 227M/244M DEAD, no note records the window, cause not established; refill drafts and skill plan belong to the primordial-soup plan, not this job.
14. [ ] Research still unread: remaining doc pages and issue comments (research2_official_b.md lists them); 90 videos (captions blocked, retry gently); 35 books. RESULT: PARTLY: docs done; 11 videos pulled, 6 digested, blocked again, retry with pipeline/pick_caps.py; threads and 35 books not read, by decision (remaining_c.md).
15. [x] Item 45: Token Economizer (cx and RTK closed by number); test only if research says it is worth it. RESULT: DEAD: its 21-29% is mostly tool pruning already done here; its stuck check is worth about $1.91 in 14 days. Not installed.
16. [ ] Item 64: reminder silencing in a long session: watch for a failure signal after it. RESULT: STILL OPEN, recheck 11-15 with pipeline/rows_scan.py: one long session since, no signal either way.
17. [x] Board and axis ledger: every row LIVE or DEAD with a number; update for this list. RESULT: DONE: ledger rows updated; quit test still NO, because of rows 10 and 19-26.
18. [x] Final handoff note for this session, which is past the 180k it warns about. RESULT: DONE: 2026-11-01_1700_5a7400e9.md.

## RAM (paused)
19. [x] Explain the live-build timeouts: core_signing_chain and screener_jumps rerun (queue3.sh). RESULT: DONE: not the trim; both arms hit the 900 s limit on slow tasks (remaining_c.md).
20. [x] Lean-worker against general-purpose as spawned helpers on real jobs (queue3.sh, bench_spawn.jsonl). RESULT: DONE, n=1: lean-worker 4 of 5, general-purpose 5 of 5; -24.8% on the 4 shared passes.
21. [ ] agent_summary proxied test, both arms (b23_summaries.py). RESULT: PRIORITY: modelled $280-347 in 14 days (remaining_c.md).
22. [x] regress.py first real run and baseline. RESULT: done 11-02 11:06: ok, baseline saved, 4 of 4 tasks passed, $0.3953, start 6,432 tokens.
23. [ ] Item 6: replicate benchmark winners, n>=3, with null pairs.
24. [ ] Items 3, 4, 7: unrun config variants; harder tasks until the cheapest passes 50-90%, then the confidence set. RESULT: ADDED: plan in a separate small session, then build from the doc.
25. [x] Item 30: compaction decision-flip test. RESULT: DONE: summary 19 of 20 differ, full context 16 of 20, $3.28; not separable from noise.
26. [ ] ./check_all.bat, about 3 h, owed since the CLAUDE.md cuts.

## Closing, in this order, after everything above
27. [ ] numbers-auditor on the final report.
28. [ ] One #41 post with shas (item 19, 21, 51).
29. [ ] Quit test row by row on the axis ledger.
30. [ ] Then, and only then, read brain/handoffs/packet_2026-11-01_946c83a1/README.md.

## MAX
31. [x] Say when heavy work may resume (MT5 healthy; terminal64 at 1 MB and port 22346 down at 16:32). RESULT: Max: proceed to every row.
32. [x] Run one real /handoff from a tab, then check the new chat appears in /resume. RESULT: moot. Max, 11-02: "delete it if its not reliable". Skill moved to brain/_archive/skill_handoff_2026-11-02. What happened in 47a653fe: on "handoff" the desktop session called clear_session on itself, and its reply saying the note would not be sent was wiped by that clear. No send step exists there.
33. [x] 7 tests of the removed cold gate fail on the live mod: confirm he had the gate removed (a comment in tools.tsx says so, edit at 13:55, not by this session). If yes they get retired and Fresh from note with brain/cold_note.py is unreachable and retired too. RESULT: DONE on Max's word: gate, button, tests retired; 115 pass 0 fail; cold_note.py archived.
34. [ ] Press the mod buttons never proven live (Next and Prev prompt, Skills, cap, last-cut pane), and /effort check.
35. [ ] Old handoff items only he can do: Atlas Chrome E2E, ZETA folder, Artifact denies, close idle sessions, rate kept skills, C:\SLOPtrading question. RESULT: C:\SLOPtrading is empty, nothing refers to it; Max said delete; the safety check leaves the removal to him.
36. [ ] Optional deletes: 3 duplicate Planvibes zips (175 MB); guard edit allowing rm in scratchpads.

## DATE
37. [ ] 2026-11-07 `python tools/limit_fit.py`.
38. [ ] 2026-11-15 the 16-day usage compare.

## Max's savings list, 2026-11-02 (`2026-11-02_long-session-best.md`, sections A-S). Sections A-P are findings: their actions are below or already live.
39. [x] Cloud branch claude/gifted-tesla-zv3br7 on main: its "LIVE" rows (D199-D201, thin settings) were not on this PC. RESULT: merged, 0abfed02. Merge again when the cloud run ends.
40. [x] D201: handoff_watch hook off the PC. RESULT: removed with tools/apply_lean_2026-11-02.py --apply, backup kept. type_guard already gone.
41. [x] D200: the 🛑 line in the global CLAUDE.md. RESULT: added, snapshot run.
42. [x] Section Q: on main, Sonnet medium, low and helper all 9/9; low $1.56 against $1.82 (-14.5%), cheaper on 6 of 9, with 2 tasks giving most of the gap. One trial each. Haiku high 9/9 at $0.81 (-55.6%), 2,019 s. Not applied: replicate first, sonnet-low added to queue4's arms. Same task, same arm: exec_stale_halt sonnet-medium $0.19 in the cloud, $0.10 on the PC, so the gap may be inside noise.
43. [x] R1: Sonnet-low first, step up on failure. Price it from section Q's pass rates. RESULT: evidence/row43_price.txt, 9 tasks, one trial, rerun at medium on failure. Sonnet-low first saves at most 14.5% and loses once failures pass 14.5%; 0/9 only rules out rates above 28.3%. Haiku-high first saves at most 55.6%, break-even 55.6%, at 2.7x wall time. The "about 5x" in section R is not supported: best here is 2.25x. Testing it stays in row 58.
44. [x] R2: 5 min cache for the main chat. RESULT: 🛑 dropped: no switch exists, and section D's simulation says 12-19% dearer against this row's -21.8% guess.
45. [ ] R3: one-shot arm (files and test in the prompt, no tools). Bench arm, after queue4.
46. [ ] R4: name the touched files in the request. Bench arm, after queue4; killed under -10% or any lost task.
47. [ ] R5 and cloud ask 4: trimmed system sections and agent listing, brain/library/texts/lean-study/mod_lab. Rerun the trim row, port if no task is lost. After queue4.
48. [x] R6: hook text trims. RESULT: done: row 10 (after_compact -26%, topic switch off); GENOME prints only on drift.
49. [x] R7: decision-flip test. RESULT: done as row 25: not separable from noise.
50. [x] R8 and cloud ask 14: does a handoff lose quality (first-5-calls), replies, long sessions, fan-out size, web search. From this PC's transcripts, after queue4. RESULT: tools/work_ledger.py, evidence/row50_openings.txt, 14 days, observational. No sign a note speeds the start: edit within 5 calls 4/23 with a note, 9/69 without (p 0.73); look calls of the first 5 were 4.21 pasted, 3.56 read by tool, 2.58 none; median $ to first edit 0.79, 1.04, 0.88. Task mix not controlled. 41 of 148 sessions passed 180k and $1,525 of $2,222 (68.6%) was spent past it. 1,052 output tokens a reply, tool input and thinking included. 117 web calls in 19 sessions; the web's own cost not separated. Fan-out: the ledger's helpers table.
51. [x] S1: tool deferral, 10,257 or not. RESULT: it depends where the session runs. Terminal on CLI 2.1.316, which carries the mod: 8,634 to 18,235 first-request tokens. Desktop Code tab on 2.1.309: 32,978 to 44,059, mostly its own larger prompt (28.7k characters against 5.5k) and, on three of the four, its skill listing. Other CLI versions: 45,263 to 62,752, skill listing up to 37.9k characters. 16 transcripts, not a controlled test; which CLI runs those last sessions not checked.
52. [x] S2-S4: RESULT: S2 settled: the cue is 180k, Max chose it. S3 left as found: the file sets differ, both stated. S4 settled: 2.9 B stays CLAIMED, no file behind it.
53. [x] Section D "cold-return gate built, never clicked live". RESULT: stale: gate retired in row 33.
54. [x] Cloud ask 3: "dozens of situations that need less effort". RESULT: 30 situations, brain/ideas/2026-11-02_low-effort-situations.md (263eea95).
55. [x] Cloud ask 11: CLAUDE.md files against none on real tasks. RESULT: 9/9 both; none $1.44 against $1.59 (-9.1%), but 603 s against 519 s (+16%); one trial, rules themselves not tested. Keep the files: under D202 a check is not cut to save money, and the time is memory held on this PC.
56. [x] Keep-warm pings. RESULT: 🛑 dropped: simulated at 2-5%, less than a handoff, which is already the habit.
57. [ ] lean-main as main agent (section I): about 4k less a reply, no web, plan mode or Monitor. Max decides.

## EVO plan, 2026-11-02 (Max: plans/MAX_EVO_APPLY_2026-11-02.md; approved plan in this order: Run 2, 1, 4, 3)
HOLD 11-02: Max: "we will wait to run queue4 for now until we can shut down the 20 instances of claude". Do not restart queue4, rows 23-24, 26, or Runs 1, 2, 4 until he says. It is restartable: bench.py skips what its log holds.
58. [ ] Run 2: settings as genomes: queue4's results, `mcs.py`, then crosses with R1, R3, R4, R5. Cap $25 list. Then stop the token study, apart from rows 16, 37, 38. Includes rows 23, 24, 43, 45, 46, 47.
59. [ ] Run 1, GT514: after queue4 and row 26. Spec checked: plans/evo_run1_spec.json. Only Max can queue it, at his terminal (`_person_only`): `cd C:\Autotrade\tv-forge` then `python -m forge request ..\plans\evo_run1_spec.json`. Claude then runs `python -m forge run` when the window and 600 MB allow. Cost is Kraken Pro's 0.80% taker tier as read 11-02; Max may confirm the page.
60. [ ] Run 4, GT515: after Run 1.
66. [ ] Max, 11-02: "you should get some updated git repos from the desktop to use soon". None on the Desktop, submodules level with GitHub; he has not said which repos.
67. [ ] Permanent setup: NOT locked, Max: "we are not ready to lock in a final plan just yet". brain/savings/2026-11-02_permanent-setup.md stays a draft; nothing in its "drops" list is dropped.
68. [ ] Max: set Archive inactive sessions to 1 day (Claude's change was refused). Then archive Run 3 and the "closing the app" chat.
69. [ ] Prove the plugin saving: first_request.py on the first session started after 66cdcfb7. RESULT: NOT PROVEN, 11-02: the only session since, 2acf25f1, is a /clear inside a process started before the commit; it still lists the plugins (skill_listing 20,254 chars, 44,206 tokens). Rerun on the first newly opened session.
70. [ ] Decide the 381 SLOP ideas mined by Run 3 (db3cf5f5): listed only, not judged. Build GT516-GT525: cards only so far. RESULT: GT516-GT525 done 11-02: brain/library/2026-11-02_gt516-525-results.md, numbers audited, fixes made. All 226 other HOLD ideas also checked, brain/library/hold-checks/RESULTS.md. Judging the mined list, now 1,304 ideas: deferred on Max's word to Run 3, "get rid of this judgment phase, we do that later". Not started.
71. [ ] Cloud session session_012R3CnbXZM5z249kRYqAKVa cannot be messaged from here; its work is finished and on main. Its open items all need this PC: rows 47, 50, 62, 63.
65. [x] Unused plugins, on Max's "remove everything that can go" (D201). RESULT: off for this repo in .claude/settings.json: plugin-dev, math-proof, math-olympiad, session-report, skill-creator, claude-md-management. No skill call from them in the 14-day and 7-day counts. Agent use not excluded for math-proof beyond the top-60 list. Undo: delete their false lines.
62. [ ] From the cloud list, tv-guard: speed-up (2.6 h wall a week) and silent on allow (about 154k tokens a week). Protected: only on Max's OK naming tv-guard; decisions must stay identical.
63. [x] From the cloud list, statusline caching: 48 min CPU a week, 0 tokens. PC only, so this session can do it, after the hold. RESULT: done on Max's "resume the light rows". ~/.claude/statusline.py reads .git/HEAD itself and parses only new transcript bytes; median run 0.232 s to 0.164 s (-29%), one transcript, 15 runs each. Undo: statusline.py.bak-cache-2026-11-02. One visible change: calls/reply now really covers 20 replies; the old 400 KB window often held 6-12. Output otherwise identical on 5 folders.
64. [ ] From the cloud list, Max: `/usage` then `f` in a local session.
61. [x] Run 3: decide the idea backlog. RESULT: done in its own session, a9e0d1aa: 356 ideas decided (brain/ideas/2026-11-02_idea-decisions.md), top 10 are GT516-GT525. Audit 0 inconsistencies; soup STOP untouched. Cost estimated, not measured.

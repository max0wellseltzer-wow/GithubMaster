# Test memory of the first-whole-preset map (indra form; saved on Max's yes, 2026-11-24)

How to read it: L0 and L1 are always enough to answer "what do we know now". L2 holds each round and each
change of a grade, one row each. Update a line in place and move the old value into `was`; never append a
second value for the same fact. Raw rows: `workshop/bench/usage.txt`. Full tables and readings: ticket 17.

## L0 bindu
contest decided Nov 24 2026 on clean copies (82 runs, 36 arms, sonnet, wide task, cloud): winning pieces = lean-long's; race-short (5-minute cache) cheapest where nobody pauses, lean-long where a person does; all wide-task rows before 08:30 that day are void

## L1 sutra
[void] every wide-task row with sheet label b3d04fd9397b or a0e042b033ff = lead only, never a result; because the copy held the hidden test and the pages describing the task (found Nov 24 after Max asked "is the contest valid?"); was treated as valid until Nov 24 08:30
[rule-key] a copy never holds the sheet's folder nor what the sheet lists under `hide`; because of [void]
[rule-win] RECEIPT only when every run without costs more than every run with; >=3 runs a side; because one arm has cost 2.0-2.6x apart on the same task
[rule-round] rows from another machine or another sheet label = another round, never pooled; because cloud != PC, and the wide task's ask changed Nov 24
[rule-base] a sheet's copy is the repo at the commit in base.txt beside it (headroom-task, read-task, e7-prompts and the 6 long-task sheets that run on GithubMaster: 13fd8793, Dec 2; recall-exam and sheets-githubmaster: the commits they were written for, f8118f76 and 65fb0461, since on master 2 and 9 of their keys no longer find one answer; long-exam, long-exam-5m and resume-exam run on autotrade3 and the reader-task sheets make no copy, so they are not pinned, and a paid --exam run of a sheet with no pin says so on stderr; compact-exam is a memory exam whose build turn always passes, so --refs and --keep have nothing to prove there), never in the sheet, so its label and rounds stay the same; moved only after --refs passes on every sheet there at the new commit; a base that cannot be read falls back to the files as they stand, with a warning; because a change to a task's own file (usageGHM.py) broke the reference patches of 4 sheets (Max Dec 2: "copy a version that is runnable right now then run it"; a new round from a changed label: "unacceptable")
[rule-floor] each piece has its own quality floor, written before it is tested; Max Nov 24 because one rule for all was refused
[rule-model] main screening on fable, long tasks; side tests any model; Max Nov 24
[model-read] sonnet-5-5 never calls Read or Edit (shell reads, scripted edits); opus calls Read 4-15 a run (src: usage.txt rows Nov 24)
[reads] reads.fence COSTS, reads.once COSTS, reads.outline no receipt yet; opus, wide task, 3 runs a side, Nov 24; caution: lean-deep's own 3 runs spread widest (1.34-1.73)
[deep-vs-bare] lean-deep 1.34-1.73 vs bare 1.69-1.98 on opus: no receipt yet (ranges touch); cache read 1.39M vs 1.95M
[helper] lead $0.060 + helper ~$0.022 vs $0.206 reading 29 installers itself, same 29 answers; sonnet lead, haiku helper, 1 run each, Nov 24; helper cost is outside the lead's row
[r1-top] race-all 0.275, race-early 0.287, race-short 0.288, race-sutra 0.312, race-recipes 0.328, lean-long 0.337; bare 0.477
[r1-bottom] race-rtk 0.575, race-helper 0.536 (started no helper), race-resume 0.494, race-longrun 0.493, race-indra 0.485
[r1-pattern] the 10 entries under $0.41 all cut the tool list and none compacted; all 12 others compacted once (window 100,000); 1 round
[not-shown] nothing about long work is measured yet: the tasks run 2-6 min and compact at most once
[hybrids] 8 cross-* presets built Nov 24 before round 1 was read; run in the contest after round 1 (ticket 17's table: 1 to 3 runs each, against bare on the wide task from -32% to +9%); cross-prefix-rtk, cross-cards-helper, cross-long-helper carry a parent that lost round 1; was: not run
[heirs] 6 heir-* presets built Nov 24 after round 1 was read, each following a named lead; run in the contest (ticket 17's table): heir-all-trimmed -37% 5/5, heir-start-small -28% 5/5, heir-all-early -30% 3/3, heir-long-dry -26% 3/3, heir-all-short -42% but 4/5 right (out by rule 3), heir-sutra-recipes -4% 1 run; was: not run
[field] 38 contestants = bare, lean-long, lean-deep, lean-lang + 20 race-* + 8 cross-* + 6 heir-*; full table in the perm handoffs note of Nov 24 08:45
[winner] race-short median 0.267 (5/5 right, 0.235-0.289) vs bare 0.447 (0.417-0.474) = -40%, RECEIPT; lean-long 0.299 (0.275-0.322) = -33%, RECEIPT; ranges of the two touch, 22-23 of 25 pairings favour race-short; cause known: 5-minute cache write 1.25x vs 1-hour 2x
[winner-use] nobody pauses -> race-short; a person in the session -> lean-long; because a pause over 5 min rebuilds the cache (ticket 15: 1.261x on Max's 400 transcripts)
[out] heir-all-short lowest median 0.259 but 4/5 right: out by rule 3; cause of the wrong run not known
[why] bare compacted 5 of 5; no entry under $0.36 compacted; heir-start-small (2 pieces) alone = -28%
[levers] saves: tool search + no git text -0.069, 5-minute cache -0.062, tools.lean -0.054, output caps -0.042 (82 runs; pairs share credit); 22 levers not told apart from zero
[applied] Nov 27: lean-short = lean-long + 5-minute cache, for work nobody pauses; selftest keeps it lean-long's twin; race-indra, race-resume, race-helper, race-rtk deleted by rule 6; cloud start stays lean-talk (a person is in it); see ticket 17 end
[headroom] wide-resume on haiku, sheet 783ddb2e9482: bare right 6 of 10 (in the band 3-7 of 10), $0.06-0.12 a run; wide-four on haiku 1 of 5; --keep passes on both sheets; hidden test's name in 0 of 25 transcripts; Nov 27; was: no task with headroom (3 tries passed by haiku)
[void-2] wide-resume rows on label fd814c2aa64f (haiku, 0 of 30 right) and the 9 wide-four rows from scratch copy x-preset = void for right/wrong; because a copy made from a worktree had no tracked files, so 3 selftests failed whatever the session did; costs stand as leads
[hazard-resume] 1 of 10 resume runs searched ~/.claude/projects for session 1's brief instead of the handoff (graded WRONG); not fixed; check each resume transcript for `.claude/projects`
[applied] contest results in use: cloud start = lean-long/lean-talk; lean-short = the winner as a named preset (another session, on master); each contest preset's `for` states its clean-contest result (Nov 27); 4 losers retired on master (race-helper, race-indra, race-resume, race-rtk)
[playbook] ticket 23: 80% is a routing result, not a trimming one; one model + lean setup floors at -40%; sonnet+lean-long vs opus bare = -80% on the wide task (1 clean opus run: lead)
[next] ticket 23 build steps 2-7 (route.model first, floor = the headroom task); long work unproven for all but lean-long; still open 2026-12-04: no route.model piece (find loadout -ipath '*route*' gives only route.allowance, route.card, model-router; grep route.model only hits tickets/cards/TESTS, git log has no route.model commit)
[other-session] session 012R3Cndw8 re-runs the read-saver arms on the fixed bench (opus, 5 runs an arm), branch claude/bold-mccarthy-bjymxy, a draft PR against this branch; do not re-run them here (src: its message Nov 24 08:34)
[caveat-r2] round 2 runs on a repo with 14 more presets than round 1 (same sheet label a0e042b033ff); the grade was re-proven on it with the reference solution before the round
index: rounds grades machines

## L2 bhashya

### [rounds] date|round|sheet label|machine|model|task|arms x runs|right|result
2026-11-27|headroom check|783ddb2e9482 (resume), c8fc1f123a30 (wide)|cloud|haiku|wide-resume, wide-four|bare x10, bare x5|6/10, 1/5|see [headroom], [hazard-resume]
2026-11-24|clean contest|c8fc1f123a30|cloud|sonnet|wide|36 arms, 82 runs (5 each for 8 arms)|81/82|see [winner], [out], [why], [levers]; no transcript holds the hidden test's name
2026-11-23|PC rounds (before this map's cloud work)|several|PC|sonnet|long task, resume|see ticket 15|all|lean-long median 0.213 vs bare 0.399; tools.lean carries most; 5 runs an arm
2026-11-24|pilots|b3d04fd9397b|cloud|sonnet, opus|wide|bare x1 each|2/2|sonnet 0.43 with 0 Read; opus 1.98 with 11 Read
2026-11-24|opus batch|b3d04fd9397b|cloud|opus|wide|bare, lean-deep, lean-deep~reads.once, ~reads.outline, ~reads.fence x3|15/15|see [reads], [deep-vs-bare]
2026-11-24|round 1, first start|b3d04fd9397b|cloud|sonnet|wide|bare, lean-long x1|1/2|bare WRONG by an ambiguous ask; stopped; closed set
2026-11-24|round 1|a0e042b033ff|cloud|sonnet|wide|22 arms x1|22/22|see [r1-top], [r1-bottom], [r1-pattern]
2026-11-24|helper test (not a bench row)|none|cloud|sonnet + haiku|29 installers question|2 leads x1|answers agree 29/29|see [helper]

### [grades] date|grade|change|reason
2026-11-27|bench exam copy from a worktree|its files are committed in the copy (same fix landed on master 2026-11-25)|with nothing tracked, index.hash and compact.probe selftests failed and every run was graded WRONG
2026-11-27|wide-four.reference.patch; wide-resume-exam.toml|patch refreshed for today's code; the resume sheet names it (`reference`), label fd814c2aa64f -> 783ddb2e9482|the old patch no longer applied; --keep had no reference for the resume sheet
2026-11-27|presetGHM.py --selftest (lean-short equals lean-long)|lean-short given lean-long's steps|master's selftests failed after lean-long changed, so every wide-task grade failed
2026-11-24|bench exam copy; both wide sheets (`hide`)|the answer key and the pages about the task are left out of every copy|7 of 43 sessions had opened the hidden test
2026-11-24|hidden_test_wide.py, hidden_test_rent_csv.py|7 fixes: only the named check runs, rent order, uneven run counts, seed refusals, Windows cleanup and sort order, selftests|a review found false passes and Windows traps (commit dc3a97c)
2026-11-24|wide-exam.toml, wide-resume-exam.toml (the ask)|a name with a `+` is a piece of its own|the contest's preset race-map made `graphify.base+map` ambiguous; a fair reading was graded WRONG (commit 114e610)

[compact-exam] rounds 3-7, sonnet, 5 runs an arm, 1 compaction a run, all 20/20 RIGHT: cx-plain median 2.111 (2.104-2.119), cx-keep 2.128 (2.111-2.154) = TIE with plain, cx-memory 2.178 (2.169-2.186) = costs more than plain in every run, no saving; cx-ceiling round 3 void (cache.handoff hold, 20 turns graded WRONG), ceiling without it 2.327 (2.317-2.376, 4 runs); graded 2026-12-04, see speed-waves.md row 42
### [machines] what differs
cloud (Linux container): rtk and graphify installed by the environment's setup script; no user settings, no plugins; a session's copy is gone at its end
PC (Windows, C:/GithubMaster): Max's user settings and plugins; the long tasks (C:/Autotrade.3) run only here

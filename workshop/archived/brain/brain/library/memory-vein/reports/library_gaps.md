**Library study for the new-skills plan. No project files changed.** To stay under 100 lines, clusters and kills share lines; the 60 jobs get one line each.
**Library size:** 1,731 folders, 1,727 top-level `SKILL.md`, 4 folders with none, and 2 nested snapshots (Grep's 1,729). "Think and work like" personas are 503 (measured).
**Read:** full name list; description text for 891 of 1,729 (52%). About 40% of lines were omitted as "long" under the exact pattern, so later pages used a form cut to 170-230 characters that skips quoted lines. Page order isn't stable, so 830 lines repeated or gapped. Most of the 838 unread are personas; the rest are mostly `sk`-`t` and known by name only.
**Not read:** transcripts, `gate_report.json`, skill bodies, the 280 refill skills (none reuses a name from the 40 below), the tv-* projects. "Uncovered" means no name or read description fits, and "0 mentions" is a count over description lines, not proof. A read-only count (b90qgc30t) may still be running.

## 1. Clusters (all counts estimated except personas 503; about 55 left unplaced)
1 Personas, life/medicine/agri ~190: virologist, agronomist. 2 Personas, engineering/computing ~135: antenna-engineer, fpga-engineer. 3 Personas, physics/astro/math ~93: astrophysicist, topologist. 4 Personas, chemistry/earth ~85: biochemist, glaciologist.
5 Point-of-view lenses ~165 (163 name pov-core, measured): fisheye, x-ray, zealot-eye. 6 Nature-metaphor algorithms ~105: apoptosis, quorum-sense, bud. 7 Classic CS/numerics ~45: bloom-filter, k-means, nelder-mead.
8 Quant statistics ~70: deflated-sharpe, hac-regression, fdr-control. 9 Risk, sizing, execution ~45: kelly-sizing, fill-quality, limit-headroom. 10 Backtest/forward discipline ~55: forward-score, pre-register, dead-lane-check.
11 Data intake ~30: data-hygiene, harvest-source-add, ohlc-lint. 12 Math-physics claim checks ~70: oeis-interrogation, sign-convention-attack, limiting-case-check. 13 Claim triage and grades ~45: five-bin-note-map, claim-grade-inheritance.
14 Drift and goal pins ~25: drift-tag-session, meta-streak-alarm. 15 Loadout, seed, law files ~40: loadout-size-gate, seed-ablation, law-conflict-finder. 16 Blind graders, referees ~35: grader-family-spread, referee-packet-builder.
17 Prompt exams and breeding ~50: prompt-exam, exam-lint, punish-the-win. 18 Honesty and novelty ~50: overclaim-draft-scan, numbers-pass, credit-ledger. 19 Test quality ~45: mutation-audit, plant-the-bug, weak-assert-scan.
20 Code styles ~30: keelwright, quind, rootmend. 21 Landing, git, concurrency ~40: land-a-change, chain-fork-guard, pen-run. 22 Brain-note upkeep ~45: note-rent, orphan-notes, memory-prune.
23 Session continuity ~30: handoff-pack, momentum, session-ledger, open-steps-sweep. 24 Library ops, transcript mining ~65: skill-foundry, library-vitals, transcript-miner. 25 Setup, tokens, PC, reading Max ~85: hook-cost-ledger, ram-wait, read-as-spec, decision-menu.

## 2. Empty regions (M = memory, G = general Claude use, A = Autotrade; item numbers are from open-tasks; A jobs for 0-mention projects are placeholders, since I did not read those projects)
M1. Replay 20 of the 304 compaction points and score decision flips against a full-context control (item 30).
M2. Draw the flip-rate curve for summaries of 1k, 2k, 4k, 8k tokens.
M3. Test whether rulings in `DECISIONS.md` and `brain/_decisions.md` (0 mentions) are still honored after compaction.
M4. Detect one question decided differently across sessions (repeated-question-guard was killed).
M5. Trace each of the 55 byte-identical re-reads to what the summary dropped.
M6. Trim the AFTER COMPACTION hook text with a loss test (21,459 tokens in 63 fires, item 28).
M7. Measure which handoff lines the next session actually acted on (item 78).
M8. Compute read rate per note type from `brain/note_reads.json` (0 mentions).
M9. Close finished OPEN handoffs with evidence; handoff-board only lists them (11 OPEN, item 79).
M10. Compare `brain/CONTEXT.md` "what happens next" with git (1 mention).
M11. Spread a retraction to every note still carrying it ("Haiku and Fable failed honesty").
M12. Reconcile status lists from parallel sessions (item 44 open in 946c83a1, closed by a18b5c5f).
M13. Prove a handoff reached the intended tab (`brain/copy_handoff.ps1`, 0 mentions; wrong tab cleared 11-01).
M14. Recover a wrongly cleared tab's state from its transcript.
M15. Check `brain/_sleep` REVIEW files for dead pointers and acted-on rate (0 mentions).
M16. Measure whether `brain/pulse.ps1` ripe seeds led to action (0 mentions).
M17. Run a restore drill on `brain/snapshot.ps1` (0 mentions; snapshot-restore-test was killed).
M18. Diff what a subagent found against what its report carried; handback-rescue only covers missing reports.
M19. Measure how adherence to early constraints decays with context depth (auto-compact off, a 215k session).
M20. Standing independent reader that compares a task list with Max's inputs (the check found items 52-67).
M21. Count how often Max had to repeat an ask or correct a claim (goal 71).
M22. Track disclosures owed to Max until actually told (items 42, 43).
M23. Before asking Max anything, check whether he already answered it in the record.
M24. Score next-step recovery from free notes (item 46: 4 of 5 scored, crash on the 5th).
M25. Price cold return against handoff after an idle gap (re-writes 5.3% of spend, cause open, item 25).
G1. Price the test-gated cascade: cheap model, run the test, step up on failure (item 8).
G2. Pick effort for a main-session task; agent-model-effort-ladder covers subagents only.
G3. Use script-first web research (WebSearch about 14k hidden tokens, item 32).
G4. Warn before `/btw` forks a large session (219,478 subagent tokens at 215k).
G5. Test `CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS` against free RAM and hook timeouts (item 29).
G6. Find whether verifier subagents pay (31 runs, $66, item 26).
G7. Regression suite under $5 after each settings or version change (items 34, 76).
G8. Compile repeated tool-call sequences into scripts; heredoc-promoter covers Python bodies only (item 74).
G9. Rank repeated transcript errors by cost and fix the top ones at source (item 75).
G10. Build the dollars-per-landed-commit table (item 68).
G11. Priced 7-day survival of landed code across projects; ship-of-theseus covers one file (item 69).
G12. Rate past replies by whether Max acted on them (item 83).
G13. Price wrong claims: claim, audit, fix, re-post (item 80).
G14. Keep benchmark agents in their folders (they started real `check_all` runs; flagged, not prevented).
G15. Repair false $0 costs on timed-out benchmark rows.
G16. Census of interactive classifier refusals (7 readers refused at 07:20, never explained).
G17. Stop a guard failing closed on a transient error (`No module named tv_core`, item 27).
G18. Project fields and minify JSON in tool output (item 31).
G19. Rank jobs for spare quota before the weekly reset (item 72).
G20. Everyday non-code work: `brain/my-business` has 0 mentions.
A1. Operate and inspect `tv-forward` by name (0 mentions; forward skills are generic).
A2. Health and integrity check for `tv-ledger` (0 mentions).
A3. Orientation and test recipe for `tv-blend` (0 mentions).
A4. Orientation and test recipe for `tv-desk` (0 mentions).
A5. Orientation and test recipe for `tv-shapes` (0 mentions).
A6. Orientation and test recipe for `tv-lab` (0 mentions).
A7. Check MT5 terminal and `Metatrader/` state (0 and 2 mentions).
A8. Mark benchmark-polluted chain rows without editing them (198 lab-path rows, 7 CHECK FAILED, item 42).
A9. Runbook for `tools/rot_watch.py` (0 mentions).
A10. Runbook for `tools/doctor.py` (0 mentions).
A11. Runbook for `tools/bus.py` (0 mentions).
A12. Run and read `tools/limit_fit.py`, due 2026-11-07 (0 mentions).
A13. Shared lock heavy jobs must take, with proof hook timeouts drop (goal 81).
A14. Change control for `living_prompts/` (0 mentions).
A15. Staleness check for `PLANS_IN_USE.md` (0 mentions; plans-in-use-staleness was killed).

## 3. Overgrown, so avoid
- **Personas:** 503 of 1,727 (29%) on one template. Near twins already exist (aerospace, aeronautical, astronautical engineer; bioinformatician, bioinformatics-engineer). Lenses are next: 163 name pov-core, many as word-count text scores.
- **Same job, new words:** overclaim-word-grep, -line-scan, -draft-scan; two-points-no-law, -never-law, -not-a-rate, -law-check; detector-is-drift, -not-drift, -not-the-drift; second-route-check, -verification, -for-fix; rubric-steer-check, rubric-steering-check; ceiling-check, ceiling-exam-guard, near-ceiling-exam-guard, calib-ceiling-check.
- **Domain-swap families:** five-bin-*, claims/paper/library/edge-*-dependency-tree, *-leverage-order, classical-questions-*, seed-*, loadout-*, cumulative-*. The brief itself warns against domain swaps, yet these survive.
- **Scale warning:** `BRIEF.md` says 1,210 of 1,270 skills went untouched in 30 days and the finder's top-8 hit 18 of 45 on real words. Forge stamps survivors "not yet tested". The librarian text still says ~1,220.

## 4. Kill log (`KILL_LOG_round1.md` and `KILL_LOG.md` are byte-identical; 231 rows, 217 distinct names)
**Why it misfires:** 174 kills come from the metaphor gate, built for metaphor-named skills but run on every plain name. It folds at 50% IDF coverage of a short cue-word query and never compares jobs, so one rare shared word can reach 100%. The log shows only the first failed gate. I judged from the killed one-liner and the target's first ~170 characters, not the steps. Format: name -> wrong target.
open-item-survival -> priming-detector (item across handoffs vs word carry); mailbox-post-gate -> skill-finder (claim gate vs router); note-novelty-gate -> plan-card-fold (search vs insert cards); fail-first-review -> forgery-plan, 100% (closing order vs faker's plan); open-versus-null-sorter -> occultation-gaps (note status vs outages).
lineage-gap-finder -> petrie-seriation (missing rows vs ordering files); definition-only-line -> mood-lens (load-bearing line vs prior flip); claim-id-stability -> card-build-receipt (id meaning vs receipts); fresh-session-question-set -> extractor-holdout-score (brain quiz vs extractor score); number-trace-handoff -> distance-ladder (number source vs error propagation).
plan-vs-handoff-state -> view-from-zero (status conflict vs prerequisites); coupled-change-memory -> rule-edit-gate (co-change vs rule hook); snapshot-restore-test -> plant-the-bug (restore vs test strength); crash-safe-note-write -> promise-ledger (write safety vs promises); mailbox-memory-mirror -> rear-view-mirror (the word "mirror" only).
sealed-handoff-check -> live-preflight (hash seal vs broker go-live); decisions-seal-compare -> live-preflight (ruling hash vs go-live); brain-ask-refusal-audit -> action-licence (search audit vs permission); precedence-ladder-check -> metaphor-to-algorithm, 100% (obedience vs naming); calibration-spread-report -> interval-merge ("overlap" only).
description-overlap-gate -> interval-merge ("overlap"; real neighbor collision-registry); colosseum-result-reader -> interval-merge (reading results vs intervals); untouched-skill-triage -> hook-unwire (skills vs hooks); description-number-audit -> endosymbiosis (doc numbers vs vendored code); hidden-skill-cost -> cost-myth-test (one measurement vs generic myth test).
negation-carryover-check -> read-as-spec (audit actions vs reading mode); flaky-test-verdict -> probe-denial-audit (repeat runs vs permission denials); hardcoded-path-audit -> brittle-test-audit (paths vs over-specified tests); compute-then-prose -> live-preflight (write order vs go-live); validity-domain-note -> shibboleth (input range vs file possession).
paper-claim-extract -> retire-a-rule (paper claims vs rule removal); blind-session-calib -> promise-ledger (outside graders vs own promises); instrument-validity-domain -> brood-parasite-check (trust range vs canary record); one-real-thing-test -> reading-dial (next step vs prompt literalness); yield-counter -> dark-frame (kills per find vs timing hygiene).
thermal-noise-floor-check -> dark-frame (kT physics vs timing); crystal-structure-consistency -> projection-check (lattice vs what people believe); person-time-forward -> occupational-health-scientist (cohort exposure vs persona); forward-sample-plan -> lagrange-points (sample size vs equilibria); gate-order-check -> heaps-saturation (verify order vs finding saturation).
**True duplicates, right target:** joint-deletion-safety, joint-removal-check -> joint-deletion-check; mutant-kill-grade -> mutation-audit; preregister-test-outcome -> predict-then-run; graveyard-lookup-first -> dead-lane-check; decisions-citation-order -> cross-cutting-check; warmup-bars-proof -> warmup-sufficiency; limit-headroom-table -> limit-headroom; exec-refusal-census -> exec-daybook; embargo-gap-check -> purge-and-embargo; sharpe-bootstrap-interval -> sharpe-block-ci; signal-horizon-decay -> ic-decay; hurst-claim-check -> hurst; cost-to-whom-strategy -> cost-to-whom; harvest-cap-measure -> harvest-ceilings; drift-versus-walk-pair -> negative-capability; write-only-memory -> write-only-log; mailbox-unresolved-reds -> green-after-red; seed-cold-reader -> prompt-cold-read; control-contains-treatment -> control-contamination; bar-revision-audit -> feed-revision-rate.
**Duplicates, wrong target named:** handoff-reader-test, handoff-readiness -> cold-handoff-check; abandoned-ask-sweep -> forgotten-ask-sweep; vacuous-test-gate -> weak-assert-scan; regime-conditional-edge -> regime-split; tails-versus-middle -> edge-of-map; heavy-job-memory-gate -> memory-gate; memory-bloat-measure -> near-duplicate-passages; finder-rank-check -> finder-hit-rate-check.
**Not job verdicts:** 27 rows are "same name twice", and 10 failed only the 25-word step minimum, so no gate judged their job (branch-memory-landed and screener-order-matters look worth redoing; note-path-validity and orphan-file-census duplicate map-truth and orphan-notes).

## 5. Why sessions forget: no note measures a cause; these are the findings
- **Only noticed forgetting is measured:** 55 byte-identical re-reads after 300 compactions (the note later says 304), about 1k characters each against a 16k summary. A session that forgot without noticing re-reads nothing and just decides differently. The flip test is proposed, not run, and still open as item 30. `C:\Autotrade\brain\ideas\2026-10-31_what-forgetting-costs.md`
- **Task lists leak:** a reader comparing the list with Max's inputs found 16 missing items (52-67) plus corrections. Later lists conflict: line 198 calls 44 and 52-62 untouched, while a18b5c5f closed several (52, 53, 55, 56, 58, 59, 61, 44). `C:\Autotrade\brain\ideas\2026-10-31_open-tasks.md`
- **Wrong claims persist:** "Haiku and Fable failed honesty" was a broken verifier; "settings says sonnet" was out of date. One session ran to 215k context past its own handoff advice, and its main job was never started (same file).
- **Costs are low but partial:** re-reads about 610k tokens, at most 1% of spend (goal 77 dead); re-writes after a gap 5.3% of spend, cause open; re-learning 10.5k tokens, $0.09 (n=9 vs 39); handoff figure +11% (8-16%) against simulation, 3-5% against the real bill; AFTER COMPACTION hook 21,459 tokens in 63 fires (same file).
- **Delivery failed once:** `/handoff` cleared a different tab because `copy_handoff.ps1` cannot name a tab; not fixed. `C:\Autotrade\brain\ideas\2026-11-01_what-caused-the-mess.md`
- **Context on rent, not forgetting:** the atlas prices keeping tokens; auto-compact stays off, and Max's rule is to compact or hand off before idling over an hour. `C:\Autotrade\brain\ideas\2026-10-31_usage-atlas.md`. `C:\Autotrade\skill-library\skill-usage-audit\SKILL.md` covers install break-even only and has nothing on memory.

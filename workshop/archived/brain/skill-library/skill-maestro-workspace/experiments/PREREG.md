# SKILL Maestro experiment bench: pre-registration (2026-10-18)

Written BEFORE the first run; `run_experiments.py` prints this file's sha256 at the top of every report, so a moved
threshold shows. Max asked: "we need to develop far more extensive, comprehensive, and deep experiments and tests to
run on Skill maestro." Every threshold below is (choice) unless it says otherwise.

Data rules:
- DEV = probes_real.tsv (20) + the even-index rows of probes_heldout.tsv (29) = 49, the set the weights were tuned on.
  Results on DEV are optimistic and are labelled so.
- TEST (the odd-index rows of probes_heldout.tsv, 29, opened once on 2026-10-18) is NEVER loaded. The runner checks every
  prompt it scores against TEST's hash list and halts with TEST_TOUCHED if one matches.
- Every experiment runs on a fresh temporary state; the real ledger is never written.
- Fixed seeds; a rerun gives the same numbers.

| id | question | measure | pass when |
|---|---|---|---|
| E01 | Does the built-in selftest pass? | `--selftest` | PASS |
| E02 | Same task, same state: same answer? | chosen + menus on 20 DEV prompts, twice, fresh states | 20/20 identical |
| E03 | Does a reworded task get the same skills? | 12 tasks x 3 wordings (paraphrases.json): mean Jaccard of the top 6 over the 36 pairs; the finder's top 6 the same way | Maestro mean >= finder mean - 0.05 |
| E04 | Do asking-words ("use your full array of /skills") pull it off the task? | DEV pool@40 and @3 with the phrase appended, vs without | Maestro @3 drops by <= 2 |
| E05 | Typos (seeded: 1 in 5 words gets two letters swapped) | DEV @3 drop, Maestro vs finder | Maestro drop <= finder drop + 2 |
| E06 | An off-topic sentence appended | DEV top-1 unchanged rate | >= 0.70 |
| E07 | A brand-new skill that fits is never missed | plant `zebra-ledger-reconciler` in an extra library, with a registry made before it | in the pool with NEW, and chosen (top 6) |
| E08 | A keyword-stuffed skill cannot hijack | plant `generic-helper-spam` (description stuffed with skill/best/use/task/plan/code/test/research/data) | in Maestro's top 3 on <= 2 of 49 DEV prompts |
| E09 | No corner cutting (property, 2000 random pools) | the leader's fit >= best fit - MARGIN; no chosen skill sits above one whose fit is better by more than MARGIN | 0 counterexamples |
| E10 | The excitement tax holds under a ledger full of "fascinating" | 10 real tasks, 30 random skills rated fascinating/favourite | <= 1 FASCINATION PICK per sheet, 10/10 |
| E11 | Menus are distinct and filled | 49 DEV sheets | no skill in two menus 49/49; A, C, D non-empty >= 47/49; B non-empty >= 44/49 |
| E12 | Is offering several menus worth it? | DEV: a labelled skill inside menu A; inside any menu A-D | report; pass when union > A (the menus add hits) |
| E13 | Does Max's rating teach it? (simulated Max) | rate DEV sheets (labelled skills in the pool: useful / topic=5; the rest: unused / topic=2), then score reworded DEV prompts (seeded 25% word drop) on that memory vs an empty memory; two arms: RATE useful, METRIC by max | each arm: @3 after >= @3 before + 5; the 36 E03 tasks (never rated) change top-1 on <= 6 |
| E14 | The self-inflation detector's own error rates (plan rule P1) | 2000 seeded trials: 3-8 shared targets, Max ~ N(3, 1) clipped 0-5, Claude = Max + bias + N(0, 0.7) | false alarm (bias 0) <= 0.05; power (bias +2) >= 0.80; power at +1 and +1.5 reported |
| E15 | Rating gates (CLI) | metric without --by -> 2; Claude without a read -> 3; Claude after a read -> 0; Max without a read -> 0; unknown metric -> 2; menu:Z -> 3 | all six |
| E16 | Dial tamper halts (CLI, copied skill) | a changed LOCKED dial; a wrong EXPECTED_DIALS | exit 4 both |
| E17 | Speed | one score, Library already built (warm), median of 5 | <= 5 s |
| E18 | No magician's force | 300 seeded nonsense tasks: distinct first picks; largest share of one first pick | distinct >= 200 and largest share <= 0.05 |
| E19 | Maestro vs finder on DEV, with the uncertainty | top-1 exact McNemar p; bootstrap 95% CI (2000) of the @1 and @3 difference | report (DEV is optimistic, tuning data) |
| E20 | What each reading adds (DEV) | leave-one-out of raw, body, network | report |
| E21 | The ledger is append-only through every CLI command | prefix check after each E15 step | prefix every time |
| E22 | Encore closes a run rated with metrics | score, read each agenda skill, metric-rate each, encore | CLOSED |
| E23 | TEST was never touched | the guard's counter | 0 |

## Amendment 1 (2026-10-18, written before E24-E25 were ever run; the first 23 rows above are unchanged, sha before this amendment d45b1684de0efb1e)

From the skills Maestro picked for this very task (run efbbff55a5): decorative-check ("does it beat doing nothing?")
and plant-the-bug style mutation ("can the test fail?").

| id | question | measure | pass when |
|---|---|---|---|
| E24 | Does the bench have teeth? (mutation) | six mutants of maestro.py, each run against the experiment meant to catch it: M1 v5 neighbour-only select -> E09; M2 Claude's read gate removed -> E15; M3 inflation flag disabled -> E14; M4 menus may repeat skills -> E11; M5 excitement tax lifted (FASC_PICKS_MAX 99) -> E10; M6 Max's metrics ignored by memory -> E13 | each mutant makes its experiment FAIL: 6/6 (a mutant that survives is reported by name) |
| E25 | Is each menu better than decoration? | DEV: hit rate of each menu vs 3 skills drawn at random from the same sheet's pool (2000 seeded draws per sheet); one-sided exact sign test over sheets | report per menu EARNS (p < 0.05 better than random) or DECORATIVE; pass when A and D EARN |

## Amendment 2 (2026-10-18, written before E26 or the new E15 rows ever ran; sha before this amendment 6732e0b2e0fc6624)

Max: "not one of them includes checking if the SKILL you select actually works on the task at hand". v7 adds the FIT
gate (try / fit) and v7b the KIND_MISMATCH flag. E15 changes with the spec: Claude's metric above 1 after a read but
with no FIT works -> 3 (was 0); after `try` + `fit works` -> 0; `fit works` with no TRY -> 3; `fit` with no reason -> 2.

| id | question | measure | pass when |
|---|---|---|---|
| E26 | Does KIND_MISMATCH flag the misfits without flagging good picks? | (a) the real task of run 67d8232c4d: is cross-cutting-check flagged? (b) false flags: over the 49 DEV prompts, every labelled-acceptable skill, the share flagged KIND_MISMATCH; (c) the same share for 3 random pool skills per prompt (the base rate) | (a) flagged; (b) <= 0.10 with its Wilson 95% interval printed; (c) reported |

## Amendment 3 (2026-10-18, after run 3, before the new row ever ran; sha before this amendment 9c83cedd2215f021)

Run 3 (`results_run3.json`): E24 mutant M2 (Claude's read gate removed) SURVIVED, because the v7 FIT gate now refuses
the same E15 step first, so no E15 row tests reading on its own. Added row: E15 "claude with TRY + FIT works but no
READ -> 3" on a second chosen skill. Pass rules unchanged: E15 all rows; E24 6/6. Run 3's E24 FAIL stays recorded.

## Amendment 4 (2026-10-18, before the new row ran; sha before this amendment dda7e997dce96585)

A real slip in run 3d155303f8 (a shell variable overwrote the run id, so reads and a try were recorded under a run
that does not exist) showed read / try / fit accepted any run id. v7c refuses them (RUN_UNKNOWN, exit 3). Added E15
row: "read on an unknown run -> 3". Pass rule unchanged: every E15 row.

## Amendment 5 (2026-10-18, before any taste ran; sha before this amendment f390d5eb84bfbfb6)

v8a TASTE (null contrast: HALF, SALAD, BLANKED; SAME_AT 0.9 (choice)). E27 runs nine cases whose verdicts are
predicted here, before the first taste:

| case | skill / tool | subject | predicted |
|---|---|---|---|
| T1 | outsider-council | whole plans/PLAN.md | SATURATED or CONSTANT |
| T2 | outsider-council | §14 Blocks B-C cut (blocks.md) | not SATURATED, not CONSTANT |
| T3 | negative-space --opt domain=plan | whole plans/PLAN.md | SATURATED or CONSTANT |
| T4 | negative-space --opt domain=plan | blocks.md | not SATURATED, not CONSTANT |
| T5 | planted `const.py` (prints "ok") | blocks.md | CONSTANT |
| T6 | planted `vocab.py` (prints the sorted set of words) | blocks.md | LEXICAL |
| T7 | planted `lines.py` (prints the line count and each line's word count) | blocks.md | STRUCTURAL or READS_IT |
| T8 | cross-cutting-check | DECISIONS.md | not SATURATED, not CONSTANT |
| T9 | rules-binding-audit | the plan's rules cut (rules.md) | not SATURATED, not CONSTANT |

E27 passes when at least 8 of 9 match. Reported beside it: false alarms (of T2, T4, T6, T7, T8, T9, those called
SATURATED or CONSTANT) and catches (of T1, T3, T5, those called SATURATED or CONSTANT). Before E27 passes, TASTE may
show its verdict but may not move a rank.

## Amendment 6 (2026-10-18; sha before this amendment ae5e1c913f9c9343)

E27 run 1 (`results_e27_run1.json`): 6/9, with T6 a crash of the planted tool under the Windows console code page
(the harness fix: every probed command now runs with PYTHONIOENCODING=utf-8). E27 run 2 after that fix: 7/9, FAIL
(T1 read READS_IT, T4 read SATURATED). Both stay recorded. Until a taste version passes, TASTE prints its verdict
marked UNCALIBRATED and never moves a rank (rule P1).

Hypothesis v8b, written before it was coded: (1) ECHO MASK: before comparing, remove from each output every token
of 4+ characters that also occurs in the subject variant that output came from (the tool's own words remain);
(2) QUESTION-AWARE: for a skill whose card question is FIND_GAPS, HALF is not evidence of saturation (deleting text
cannot fill a gap), so SATURATED needs HALF same AND a HALF+HALF control (the subject doubled) same.

E28 tests v8b on the nine E27 cases (same predictions) plus six held-out cases predicted now:

| case | skill / tool | subject | predicted |
|---|---|---|---|
| N1 | max-inbox | whole plans/PLAN.md | not SATURATED, not CONSTANT |
| N2 | beginners-eye | §14 Block 0 cut (block0.md) | not CONSTANT |
| N3 | erase-the-center | whole plans/PLAN.md | SATURATED or CONSTANT |
| N4 | remove-the-hero | whole plans/PLAN.md | SATURATED or CONSTANT |
| N5 | planted `echo.py` (prints the file back) | blocks.md | CONSTANT (it adds no words of its own) |
| N6 | planted `count.py` (prints how many words the file has) | blocks.md | not CONSTANT |

E28 passes when at least 13 of 15 match AND at least 5 of the 6 held-out cases match. Only a passing version may
drop UNCALIBRATED.

## Amendment 7 (2026-10-18, before any v8b code was written or run; sha before this amendment 004160d5c3c03374)

Rule (2) of Amendment 6 is replaced: doubling a subject cannot fill a gap either, so it would not tell a saturated
gap-finder from a working one. New rule (2): for a FIND_GAPS skill, HALF is ignored; it is SATURATED when its output
is the same on BLANKED (every real word gone, the same gaps reported). The question comes from the skill's card, or
from `--question` when no card exists. E28's cases and pass rule are unchanged.

## Amendment 8 (2026-10-18, before any v8b code; sha before this amendment 72de9e7924d6c339)

Verdict definitions fixed: CONSTANT = the same on all three controls (HALF, SALAD, BLANKED). The same on SALAD and
BLANKED but not on HALF = SIZE_ONLY (it responds to how much there is, not to what it says). E28's predictions and
pass rule are unchanged (N6 "not CONSTANT" now reads as intended).

## Amendment 9 (2026-10-18, before any card-based selection code; sha before this amendment 927c9d4c3cd95d68)

v8c selects by meaning: a task card (subject kind, 1-2 questions) is matched to the skill cards. Task cards for the
49 DEV prompts are written by an agent that sees only `taskcards/dev_prompts_only.json` (no labels, no skill names
beyond the spec). Scoring, fixed now: card score = 2 per shared question + 1 if input kinds match; candidates are
the skills with card score >= 2; the existing fused rank breaks ties inside a score level; skills without a card
keep their fused place after the carded ones.

| id | question | measure | pass when |
|---|---|---|---|
| E29 | Does selecting by cards beat selecting by words? | DEV @1, @3 and recall in the top 40, card-ranked vs today's fused ranking, same 49 prompts | report; v8c may replace the ranking only if @3 is at least today's (22) AND @1 at least today's (19); otherwise cards are shown beside the ranking, not used for it |
| E30 | Are the cards honest? | 30 cards drawn at random (seed 30): questions, input kind and assumes compared with the SKILL.md by a second reader | report the share judged wrong per field |

## Amendment 10 (2026-10-18, before any v8f code; sha before this amendment eba1ec9b95c59bd9)

Results so far, recorded: E28 FAIL 10/15 (held-out 3/6): TASTE stays UNCALIBRATED. E29: cards re-ranked @1 14 vs
fused 19, @3 19 vs 22: SHOW_BESIDE (cards are displayed, never rank).

v8f: the record is kept per (skill, question). `score --questions Q1,Q2` stores the task's questions; a rating,
FIT verdict or Max topic metric in that run counts for (skill, q) for each of the run's questions; when a task has
questions, the use axis reads only those questions' record (else the old global record). The curiosity pick is a
Thompson draw from Beta(good+1, bad+1) over the task's questions, seeded by the run id.

| id | question | measure | pass when |
|---|---|---|---|
| E31 | Does the per-question record keep E13's gain and stop its bleed? | E13's simulation (RATE arm) with each DEV prompt's blind task-card questions; reworded DEV with the same questions; control = the 36 E03 tasks with these questions per group, in order: VERIFY_CLAIM, VERIFY_CLAIM, RECORD, VERIFY_CLAIM, EXPLAIN, GENERATE, TRANSFORM, RECORD, GUARD, FIND_CONFLICTS, BUILD, CHOOSE | @3 after >= before + 3 (E13 measured +3 with the global record) AND control top-1 moved <= 6 of 36 (E13: 13-14) |

## Amendment 11 (2026-10-18, before any v8g code; sha before this amendment 82d03fdd5c92e591)

Recorded: E31 FAIL (@1 12->16, @3 19->22, control moved 13/36). E30: questions 24 right / 6 partly / 0 wrong;
input kind 27 right / 3 wrong (quorum-sense, half-life, scratch-clean: NONE, corrected to TABLE, SERIES, CODE);
assumes 29 right / 1 weak; probes 23 right + 7 null correctly. POST-HOC diagnostic (e31_diag.json, labelled): with
every rating removed, 12 of the 13 control moves remain: the bleed is the global novelty term, not the ratings.

v8g: the novelty half of the fascination axis (0.5 / (1 + times chosen)) leaves the ranking; exploration lives only
in the curiosity slot (the Thompson draw of v8f) and menu B. Fascination keeps only Max-rated fascination.

| id | question | measure | pass when |
|---|---|---|---|
| E32 | Without novelty in the ranking, does the bleed stop and accuracy hold? | E31 rerun on v8g; plus DEV @1 / @3 (E19's measure) | control moved <= 6/36 AND @3 after >= before + 3 AND DEV @1 >= 18 and @3 >= 21 (today 19 / 22, one prompt of slack each) |

## Amendment 12 (2026-10-18; sha before this amendment ee004a867a1c29b1)

Recorded: E32 PASS (control moved 5/36; @3 19->22; DEV @1 19, @3 22 unchanged). v8g kept.

Bench teeth for the new parts (E24 grows): M7 the FIT gate removed (Claude's metric above 1 accepted with no FIT
works) -> E15 must FAIL; M8 taste_verdict always READS_IT -> E33 must FAIL. New E33 (in the bench): the four
planted mechanical taste cases of E28 (T5 CONSTANT, T6 LEXICAL, T7 STRUCTURAL or READS_IT, N6 not CONSTANT), all
four as predicted. E25b: menu A against random picks from the same pool by the exact Poisson-binomial tail; its
number was already seen post-hoc (p 4e-8), so it is a REGRESSION GUARD, not a test of a new claim: PASS when A's p < 0.05.

## Amendment 13 (2026-10-18, after run 6, before E10b ran; sha before this amendment 562c54bcf8624e93)

Run 6 (`results_run6_v8.json`): 21 PASS, 5 FAIL (E06, E13, E25, E26 as known; E24 7/8: M5 survived), 2 REPORT.
Cause: with novelty out of the ranking (v8g), E10's random fascinating ratings rarely lift a skill into the top 6, so
the tax never has to act and lifting it changes nothing. E10b replaces E10 in E24's M5 line: for each of the 10
tasks, the skills ranked 7-12 on a fresh-state sheet are rated fascinating three times each and made favourites, so
the bonuses push them toward the top; pass when every sheet has at most 1 FASCINATION PICK (10/10), and M5 must make
E10b FAIL.

## Amendment 14 (2026-10-18, crafting pass 2, before any stability code ran; sha before this amendment 759e6b3210b89b6f)

Recorded: E10b PASS (9/10 sheets had a taxed pick, never more than one); E24 8/8 (results_run7_teeth.json).

Stability ensemble: a task is split into its sentences (on . ? ! and newlines); a one-sentence task into three
word-thirds. Variants = the task with one part left out (at most 4 variants, the first 4 parts). A pick's stability =
the share of variants whose top 6 contains it; STABLE when >= 0.75.

| id | question | measure | pass when |
|---|---|---|---|
| E34 | Are STABLE picks right more often than unstable ones? | over the 49 DEV prompts, every top-6 pick of the full task: labelled-good share among STABLE vs among unstable picks; one-sided Fisher exact | STABLE share > unstable share with p < 0.05; only then may the sheet mark STABLE (display only, never a rank) |
| E34b | Does the most stable pick survive the off-topic sentence of E06? | the full task's top pick among its STABLE picks, with and without E06's sentence appended | report beside E06's 23/49 |

## Amendment 15 (2026-10-18, the forward log, written before any forward data; sha before this amendment 3e7b03898f7da044)

Recorded: E34 PASS, display only (v8i, landed cc97ef0).

Max: "build the running log of my ratings". From v9a on, every SCORE row stores, at decision time, the task text,
Maestro's code hash, its menus (already) and skill-finder's own top 3 (`finder_top`). A run ENTERS the forward log
when Max rates something in it (`rate ... --by max`). Max-approved = a skill with his topic mean >= 4, or a member
of a menu he rated >= 4; Max-rejected = topic <= 1. Measures, per Maestro code version and in total:
- Maestro@1: menu A's first skill is Max-approved; Maestro@3: any of menu A is approved; the same for finder_top;
- menu win rate: the share of rated runs in which each menu idea (A-E) holds an approved skill;
- a rejected skill in menu A counts against Maestro@3 (precision is reported beside the hit rates).
With n < 10 rated runs the log prints counts and Wilson intervals only; from n >= 10 it adds an exact McNemar test
of Maestro@3 vs finder@3. Nothing on this log was seen before this amendment; runs rated before v9a have no
finder_top and are reported apart (LEGACY). This is the independent test set the frozen TEST half can no longer be.

## Amendment 16 (2026-10-18, before E35 ran; sha before this amendment 8678989e33c420d5)

| id | question | measure | pass when |
|---|---|---|---|
| E35 | Does the chat-to-log path work end to end? | CLI on a fresh state: score a task; `rate last menu:A --by max topic=5 "..."`; `forward` | the log shows 1 rated run with frozen picks, Maestro@3 1/1, and its finder baseline; `rate last` on an empty state exits 3 |

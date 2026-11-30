# skill-maestro v19 (2026-10-24 afternoon, session max-b0): the sixteen results, fed back

the user, 15:05: "have we fully utilized the 16 step results to improve /skill maestro?" and 15:10: "you need to use the 16
steps and the subsequent results to improve and enhance and possibly even redesign /skill-maestro". This file is the
audit and what it changed. Everything numbered here comes from a command run this afternoon; the harness files are in
`evals/harness/` (README there), the v18 steps in `HISTORY_v18.md` and `C:/Autotrade/MAESTRO_16_STEPS_2026-10-24.md`.

The same afternoon a peer session (4dfa077b, the user's rulings on the grill questions) landed the MEANING reading
(meaning.py, embeddings of each skill's purpose, dial M46 weight 3.0), think_first = no, 1-22 picks everywhere,
Anthropic's skills as candidates (builtins.json) and community ratings (community.py): held-out top-3 14 -> 23/58, the
largest ranking move in the project's history, from the user's "pick from meaning and purpose, not words". The lanes were
split by message (that session: maestro.py, concert.py, meaning.py, modes.py, personal.py, community.py, SKILL.md,
dials; this one: hindsight.py, rerank.py, cards/tested.jsonl, evals/harness/, this file; maestro.py changes handed over
as a patch). Nothing below overwrote the other lane.

## 1. The audit: which results had changed the Maestro's behaviour, and which had only been written down

| # | result (HISTORY_v18) | fed back before this afternoon? | now |
|---|---|---|---|
| 1 | survey landed (tested.jsonl, `survey`) | yes: `tested` line on the sheet; asks reading (M43) | - |
| 2 | skills-land unblocked (abfss:// false EMAIL) | yes (tooling) | - |
| 3 | autocatalysis fixed | yes: card verdict works + retest | - |
| 4 | fix list: pov-core trap, cp1252, 21 bugs | **no**: 24 fixed skills still read `partial` on every sheet (only the 14 pov-core cards had a retest) | 25 cards re-stamped: selftest run today, last line quoted in `retest`, verdict works, `survey_verdict` keeps the survey's word; verdicts now works 652 / partial 87 / untestable 53 |
| 5 | 27 descriptions rewritten; findable's "no negative trigger" on 739/741 | the rewrite: measured noise, kept; the check: **no**, it still fires on everything | patch (c): fires only when a survey look-alike outranks the skill for its own first sentence, and names it |
| 6 | `eval --misses`: 13 pool misses named | **no**: named, not read | read: the keys split into CONTEXT-DRIVEN and purpose skills (section 3); `evals/harness/eval_split.py` |
| 7 | M45 overlap edges: off | yes (dial) | - |
| 8 | side effects on the sheet | yes | - |
| 9 | M44 Thompson slots: off; +8 distinct skills in pools | yes (dial); diversity never measured for real | `hindsight reach` measures real diversity (section 3) |
| 10 | listing warns about untrusted clone skills | yes | - |
| 11 | Maestro off in Autotrade's settings.local.json | the user's flip | still his |
| 12 | walk-forward key (81) | yes: a file; the rule "compare on BOTH keys" is prose | the split shows 48 of its 81 keys are context-driven: it measures a different problem than the 58 (section 3) |
| 13 | speed: FULL 5.8 s | yes | new finding: `eval` from the system python runs the venv once per probe (12 s each, >10 min per key); run evals under the venv python |
| 14 | pressure test 3/3; `=`-in-why trap | the trap: fixed; the harness: **in a scratchpad** | preserved in `evals/harness/pressure/` with receipts |
| 15 | trigger test 0/5 vs 0/5; harness lessons | lessons in memory; harness: **in a scratchpad** | preserved in `evals/harness/trigger/`; and the question it begged ("does the whisper change anything?") is now measured: section 3 |
| 16 | close-out | yes | - |
| R | six root fixes (infer_tags ...) | yes in score(); **never in eval()**: evaluate() set no concepts, so every eval number measured a ranking without the concept reading (weight 2.0) that every real sheet runs | patch (a): evaluate() infers concepts as score() does; `eval --no-infer` for the paired compare |

Answer to the question: no. Seven of the sixteen results (4, 5, 6, 9, 14, 15, R) had been recorded and not fed back.
Six are fed back now; the two that live in maestro.py (5, R) are a verified patch awaiting the other lane's landing
(`evals/harness/patch_v19/`: the diff, PATCH_NOTE.md, and `make_patch.py` to regenerate it against the live file).

## 2. What changed in this lane

- `maestro.py hindsight reach [--since DATE]` (hindsight.py, cache row shape v4, one full rescan of 583 transcripts):
  the whisper hook's picks are read from the transcripts' attachment records (hookEvent UserPromptSubmit) and set
  beside what the session then reached for. FOLLOWED (any pick / first pick), RECALL over every skill used, the picks
  whispered most and never used, the skills used most and never whispered, DIVERSITY (distinct skills used over the
  library; the share the ten most-used take), CONTEXT-DRIVEN skills, the hook's seconds (all / the last ten).
- `maestro.py rerank train --split D --dev-heldout [--test FILE ...]`: the 58 hand labels join the training side as a
  dev set and judge nothing; extra answer keys are unseen sets; the features now include every weighted extra reading
  (meaning, asks, mode, personal, ...) with a constant feature set (the first run crashed on a varying one).
- `cards/tested.jsonl`: 25 retests (above). `evals/harness/`: the pressure, trigger, measure, retest, restamp and
  split scripts with their receipts (README). Selftests: hindsight 23/23, rerank 6/6.

## 3. What the results say (the numbers)

**The whisper, measured for the first time** (since the hook's install on 2026-10-22; 83 whispered prompts, 32 of
them labelled):

| | |
|---|---|
| a whispered pick was then reached for | 11/32 (34%) |
| the FIRST whispered pick | 3/32 (9%) |
| recall: skills reached for after whispered prompts that had been whispered | 11/84 (13%) |
| whispered most, never then used | promise-ledger 15, spore-handoff 9, transcript-grep 8, restriction-matrix 7, card-truth-check 7 |
| used most, never whispered first | mailbox-post 5, autotrade-start 5, doc-truth 3, exec-daybook 3, scratch-clean 3 |

Those are the words-only whisper's numbers (the meaning whisper is hours old); `reach --since` by week is the running
number for the user's ruling "perfect, diverse use of all the skills".

**Diversity**: 194 of 793 skills ever reached for (24%) across 445 uses; since 10-22: 64 of 793 (8%) across 117 uses,
the ten most-used taking 38%. The library is used from a corner.

**Two prediction problems in one number.** A CONTEXT-DRIVEN skill is one reached for 3+ times after prompts that share
at most one word with its description in 60%+ of its uses: skill-health 17/22 blind, code-cage 9/13, staged-secret-scan
8/12, open-steps-sweep 6/10, lace-cycle, skills-index, decision-renumber, effort-relief, land-a-change, peer-handoff ...
(23 in all). The session's phase picks these (closing, landing, auditing), not the prompt's words. Split of this
afternoon's evals (working copy code 1ffce9dc59fc, meaning on):

| key | context-driven keys: n, top-3, pool@40 | purpose keys: n, top-3, pool@40 |
|---|---|---|
| held-out 58 | 13: 6 (46%), 10 (76%) | 45: 17 (37%), 34 (75%) |
| walk-forward 81 | 48: 14 (29%), 27 (56%) | 33: 7 (21%), 15 (45%) |

48 of the 81 "real prompt" keys are context-driven: the walk-forward key largely measures "what will this session do
next", a question for a phase reading (the peer's modes.py may be it) and for session context (M41), not for any
reading of the prompt's words or meaning. The 58 is mostly a purpose key. The two should be read as two numbers.

**Labels: the reranker with a dev set.** Trained on 108 prompts (50 hindsight labels before 2026-10-16 + the 58),
judged on 94 real prompts after 10-16 (never trained on), under the venv python so the meaning reading was in the
features: top-3 28 -> 30, top-1 18 -> 19, McNemar p 0.73, "RISES within noise: may be written". Not written. The
strongest features: r_personal +2.42, r_raw +1.71, pos +1.60, r_network +1.54. 108 labels are still too few; the
answer is more labels, and `hindsight probes --since` grows the test side by itself as sessions pass.

**Stale survey verdicts.** A fixed skill kept its `partial` on every sheet it was picked for (24 skills, three weeks of
sheets if left). Rule from now: a fix to a surveyed skill ends with a `retest` line in its card
(`evals/harness/restamp_fixed.py` is the shape).

## 4. Open, and whose
- Apply patch (a)+(c) after the other lane lands; then `eval --misses` vs `eval --no-infer --misses` on both keys
  under the venv python (the inferred concept reading's own effect has never been measured).
- `eval --all` (both keys, paired compare) and a SPLIT line in `eval --misses` (context-driven vs purpose) belong in
  maestro.py: the other lane's call.
- The whisper's FOLLOWED by week is the running number; read it after a week of the meaning whisper.
- The 1-22 picks per whisper (today's hook shows 14 for a long prompt) will move the follow-rate's denominator: judge
  by the first pick and by recall as well, never by "any pick" alone.
- The two inverse checks and one meaning check failing in the working copy are the other lane's in-progress state.

## 5. Lane takeover, 2026-10-24 evening (session b0f113f4): the peer's unlanded work, measured and landed

The meaning-reading peer (4dfa077b) ended with its work live in `~/.claude/skills/skill-maestro` but not in the repo:
maestro.py (+179/-25), meaning.py v2 (self-updating vector file per root, resident helper `meaning.py serve`),
modes.py (38 modes, M49), personal.py (your own Maestro from your ratings, M48), ASK FIRST (M50), self-pick (M47),
evals/scenarios.py. No EVAL row backed its "measured" claim. This lane took it over at the user's word ("patch maestro.py"):
- Patch (a)+(c) of `evals/harness/patch_v19/` applied: eval infers concepts per probe as every sheet does (`--no-infer`
  is the paired check); the findable Not-for hint names the outranking neighbour; introspect zeroes concept too.
- Fixed: inverse selftest (9/11 -> 11/11) by zeroing the meaning/personal/mode weights during its 3-skill test
  (`_words_only`); meaning.py wrote a ~55 KB vector file into the shared state folder for every temp root (25 strays
  + 3 dead locks): `rank` now persists only for a real root, `meaning.py prune` removed the 26. Selftest 110/110.
- Dials M47-M50 added to the panel (EXPECTED_DIALS 48); SKILL.md, cards, README, leitner marker brought current.

Numbers (code 75f4e0321b85, venv python, every run an EVAL row in the ledger, `trend --compare` = McNemar):

| run | key | maestro@1 | @3 | pool@40 |
|---|---|---|---|---|
| eval, concept inferred (as sheets run) | held-out 58 | 11 | 21 | 46 |
| eval --no-infer | held-out 58 | 15 | 26 | 46 |
| eval --before 2026-10-16, inferred | walk-forward 81 | 6 | 9 | 36 |
| eval --before 2026-10-16 --no-infer | walk-forward 81 | 9 | 14 | 34 |

COMPARE held-out 21 vs 26: only-first 1, only-second 6, p 0.125; walk-forward 9 vs 14: only-first 0, only-second 5,
p 0.0625. Both NOT DISTINGUISHABLE, both point the same way: the inferred concept reading costs top-3 hits on both
keys. By the rule "keep only if neither key falls" it should go to weight 0 (M19) or think_first; left for the next
lane because its weight also shapes every live sheet and the change deserves its own paired run (open, below).

Ablation (`ablate --only meaning,personal,mode`), d@1 / d@3 / dpool:

| part | held-out 58 | walk-forward 81 (no memory cut) | verdict |
|---|---|---|---|
| meaning reading off (M46) | -6 / -6 / -1 | 0 / -4 / +4 | EARNS on both |
| personal reading off (M48) | -1 / -4 / 0 | -5 / -7 / -10 (leaks: sees prompts after 10-16) | EARNS |
| mode reading on (M49) | +5 / -2 / -2 | -3 / -1 / -3 | COSTS: stays 0.0 |

`personal eval --before 2026-10-16` (honest cut, 77 examples learned before, tested after): base @1 8, @3 17, pool 48;
personal @1 7, @3 20, pool 46. Mixed (+3 at @3, -1 at @1): M48 stays 1.0 on the held-out ablation, re-judge with more
ratings. `evals/scenarios.py` on a fresh 30-skill library with no index and an empty state folder: 2/6 (C any picks,
D the Anthropic pptx skill); A, B, C2, E FAIL: a never-indexed new skill ("tide-table-reader", "dataviz",
"scheduled-run-forensics") loses to Anthropic skills on a cold library. That is the open gap for the user's "test on
indexed and non-indexed skills": the cold path needs the skill's own description read, not only the vector file.

Open: M19 paired run (concept weight 0 vs 2.0 on both keys); cold-library scenarios A/B/C2/E; the 48 context-driven
walk-forward keys (phase reading); a week of meaning-whisper FOLLOWED data; more reranker labels (108).

### M19 paired run (2026-10-25, the user: "do the M19 paired run"; code 75f4e0321b85, concept inferred in both arms)

| M19 weight_concept | held-out 58: @1 / @3 / pool | walk-forward 81 (--before 2026-10-16): @1 / @3 / pool |
|---|---|---|
| 2.0 (was live) | 10 / 21 / 46 | 6 / 10 / 35 |
| 0.0 | 15 / 23 / 46 | 8 / 14 / 34 |

COMPARE held-out 21 vs 23: only-first 2, only-second 4, McNemar p 0.6875; walk-forward 10 vs 14: only-first 1,
only-second 5, p 0.2188. Neither distinguishable, both rise at top-1 and top-3, and the direction matches the
2026-10-24 eval --no-infer pair (26 and 14 against 21 and 9). Rule "keep only if neither key falls": the concept
reading at weight 2.0 was costing hits on both keys, so M19 is now 0.0 (the inferred concepts still appear on the
sheet as a reading; they no longer move the fused rank). Pool fell by one on walk-forward (35 -> 34): noise-sized.
Open: re-run when the held-out key has more than 58 prompts; the concept reading may earn its weight back on
prompts that name an operation rather than a subject.

### Cold-library fix (2026-10-25, the user: "fix the cold-library scenarios next")

Cause: `evals/scenarios.py` passes a state folder, so `meaning.rank` ran `sync` with the inline cap of 8, and on a
library with no vector yet the 8 skills embedded were the alphabetically first names: all `anthropic-skills:*`
(the temp library has 63 texts: 32 skills on disk plus 31 builtins). That partial meaning reading then out-voted
the words reading 3:1 in `purpose_rank`, and the wanted skill (words rank 1; full-store meaning rank 1, cosine
0.644 for tide-table-reader) had no vector at all. No bonus was involved: ablating cards, tools, pins and fame was
not needed once the per-skill components were printed (meaning top 10 on the partial store: morning, built-in-browser,
artifact-capabilities, import-memory ...; words top 1: tide-table-reader).

Fix (meaning.py only): `sync` embeds a library with no vector yet and at most COLD_FULL (80) skills whole on its
first query (measured 36.9 s for 63 texts on this PC, once); a changed skill keeps its old vector until its new one
is embedded (stale beats absent); `rank` returns no reading while the store covers under MIN_COVERAGE (half) of the
library, so the words carry the prompt until the background build fills it (LAST["coverage"] says how far it is).
Three new checks in `meaning.py --selftest` (10 -> 13; the Maestro's SELFTEST stays 110/110 as it counts that
selftest once). No dial changed.

Scenarios (venv python) before -> after: A FAIL (built-in-browser, import-memory) -> PASS (tide-table-reader, polars)
44.8 s; B FAIL (morning, built-in-browser) -> PASS (tide-table-reader, pen-run) 3.2 s; C PASS -> PASS; C2 FAIL
(artifact-diagramming, xlsx) -> FAIL (drawdown-stats, monte-carlo-paths); D PASS -> PASS; E FAIL (loop, morning) ->
PASS (scheduled-run-forensics, schedule). C2 is not the cold-library cause: on the full store the meaning reading
ranks drawdown-stats 0.746, monte-carlo-paths 0.717, dataviz 0.695, and the words tie drawdown-stats and
monte-carlo-paths at 6.669 with dataviz at 3.503 (both describe equity curves); a two-pick prompt misses it on the
model's own judgement. Left as is (no special-casing).

Keys before -> after: held-out 58 @1 15 / @3 23 / pool 46 -> 15 / 23 / 46 (COMPARE 22 vs 23 only-first 0,
only-second 1, p 1.0 NOT DISTINGUISHABLE; the first post-fix run gave @3 22, the second 23: probe 6 "repo sync next
right?" flips between consecutive runs of the same code and the live store was 781/781 current, so this code path
never ran there). Walk-forward 81 (--before 2026-10-16) @1 8 / @3 14 / pool 34 -> 8 / 14 / 34 (COMPARE IDENTICAL).
Open: the held-out key is not repeatable to one probe (probe 6); worth a look before the next paired dial run.

## 6. C2 dataviz fix, 2026-10-25 midday (session b0f113f4, subagent): the deliverable reading, dial M51

Scenario C2 of evals/scenarios.py ("draw a chart of the equity curve" on a fresh 30-skill library, meaning on) picked
drawdown-stats and monte-carlo-paths, never dataviz. Measured on that library: meaning ranked drawdown-stats 0.7462,
monte-carlo-paths 0.7166, dataviz 0.6947; words (TF-IDF) drawdown-stats 6.669, monte-carlo-paths 6.669, dataviz 3.503;
fused (3:1, RRF k 60) drawdown-stats 65.574, monte-carlo-paths 64.516, dataviz 63.004. Both readers weigh the SUBJECT
noun (equity curve) over the DELIVERABLE the making verb asks for (a chart): two risk-number skills that draw nothing
outranked the chart skill, whose description (builtins.json) is all about charts.

The fix (maestro.py): `deliverable_of(task)` returns the output kind when a making verb (MAKE_VERBS: draw, plot,
make, build, render, ...) stands within four words before a kind from the closed DELIVERABLES list (chart, graph,
plot, dashboard, deck, slides, spreadsheet, pdf, image, ...); `deliverable_reading` keeps the fused order and returns
the skills whose name or description names that kind. `purpose_rank(..., desc=)` and `Library.fused` add it as one
more reciprocal-rank vote with weight_deliverable (M51, 1.0). "compute the max drawdown of the equity curve" names no
deliverable, so nothing moves. concert.py's two whisper paths now pass `desc` (the no-index path at line 363 was the
reason C2 still failed after the maestro.py change). Two selftest checks; SELFTEST PASS 112/112 (was 110).

After, same library: dataviz 79.397 fit 1.0 (via meaning, words, deliverable), anthropic-skills:xlsx 67.899,
drawdown-stats 65.574, monte-carlo-paths 64.516. With the dial at 0.0 the rows are the ones before, to the digit.
artifact-diagramming gets no vote: its builtins description has no "chart" word (open: a richer kind list for it).

Keys, paired on an isolated copy of the folder and state (weight_phase 0.0 so only M51 differs; ledger rows kept in
the scratchpad c2_patch/eval_rows_m51_iso.jsonl, not the live ledger): held-out 58 @1 15 / @3 23 / pool 46 at 1.0 and
at 0.0 (COMPARE 23/58 vs 23/58, only-first 0, only-second 0, McNemar p 1.0: IDENTICAL); walk-forward 81 --before
2026-10-16 @1 8 / @3 14 / pool 34 both ways (COMPARE 14/81 vs 14/81 IDENTICAL). No key probe asks for a deliverable, so
the dial costs nothing on either key; its evidence is scenario C2 and the fresh-library rows above. Kept at 1.0 by the
rule "keep only if neither key falls".

## 7. The phase reading, 2026-10-25 afternoon (session b0f113f4, agent): dial M52, landed with section 6's M51 as one tree

Two agents edited the live skill folder at once: the C2 agent's M51 (section 6, theirs) and this agent's M52 (this
section). Neither reverted the other; where both touched one function (`purpose_rank` gained `desc=` for M51 and
`phase=` for M52; concert.py's whisper paths pass both) both behaviours stand. One commit carries both,
EXPECTED_DIALS 50. Their key numbers, from section 6 and the M51 dial row: held-out 58 @1 15 / @3 23 / pool 46 at
M51 1.0 and at 0.0 (COMPARE IDENTICAL, p 1.0), walk-forward 81 @1 8 / @3 14 / pool 34 both ways (IDENTICAL), scenario
C2 FAIL -> PASS; selftest 112/112 before this agent's edits.

### M52 weight_phase (this agent): the session's phase, from the 48 context-driven walk-forward keys

Section 3 found 48 of the 81 walk-forward keys context-driven: the answer followed from what the session had just
been doing, not from the prompt's words. `phase.py` (new, next to personal.py; `python phase.py` = 13/13 PASS) reads
this machine's own hindsight rows into a transition table (which skill a session used after the ones it had just used)
and applies it to the last 3 used turns of the running session (RECENT 3, the older turns at STICKY 0.5): the hook
hands maestro.py the running transcript_path (`HOOK["transcript"]`), the eval gives each probe the context it had live
(`phase_prepare`, cut at `--before` so the walk-forward key stays honest), and a bare prompt with no session has no
phase vote. The reading is one more fused vote (`Library.phase_reading`, `purpose_rank(phase=)`); the task's words
play no part. Introspect's ablation ladder has the row, `TUNE_KEYS` and inverse.py know the weight.

Three arms, both keys, code 5d25fcfcd46a, no .py edit between arms (scratchpad phase_pair.sh and phase_pair_1.sh,
venv python, every run an EVAL row; McNemar from the per-probe top-3 miss lists, which reproduces the ledger's own
`trend --compare` lines where they exist):

| M52 weight_phase | held-out 58: @1 / @3 / pool | walk-forward 81 (--before 2026-10-16): @1 / @3 / pool |
|---|---|---|
| 0.0 (off) | 15 / 23 / 46 | 8 / 14 / 34 |
| 1.0 | 14 / 23 / 48 | 10 / 17 / 44 |
| 2.0 | 13 / 22 / 48 | 10 / 20 / 49 |

- held-out 0.0 vs 1.0: 23 vs 23, only-first 1 (probe 6 "repo sync next right?", the probe section 5 found flipping
  between identical runs), only-second 1, p 1.0. 0.0 vs 2.0: 23 vs 22, only-first 2, only-second 1, p 1.0.
- walk-forward 0.0 vs 1.0: 14 vs 17, only-first 0, only-second 3, p 0.25. 0.0 vs 2.0: 14 vs 20, only-first 1,
  only-second 7, p 0.0703 (`trend --compare`: NOT DISTINGUISHABLE). 1.0 vs 2.0: 17 vs 20, only-first 1, only-second 4,
  p 0.375.

Rule "keep only if neither key falls" (top-3): 2.0 cost a held-out hit (23 -> 22), so it does not land; 1.0 holds the
held-out key (23, one probe swapped, the flipping one) and lifts walk-forward +3 at top-3 and +10 in the pool, so
M52 lands at **1.0**. The 0.0 arm equals the pre-M51 code (75f4e0321b85: 23 and 14, COMPARE p 1.0 IDENTICAL on both
keys), so M51 alone moves neither key on these probes, as section 6 says. The held-out side of this reading is bounded
by what the held-out probes carry: a hand-labelled prompt has no session of its own, so the phase vote reaches it only
through the transcripts that still hold it. Open: the walk-forward lead at 2.0 (+6 at top-3, p 0.07) is worth
re-judging when the held-out key is larger than 58 prompts and repeatable to one probe.

Also in this commit, found while two selftests hung for 40 minutes: the resident meaning helper (started by a
selftest) re-embedded a selftest's temp library on every query (~25 s each; clients time out at 5 s and re-send:
2700 s of CPU in a livelock). meaning.py now keeps a non-persisted store in memory per root (`_MEM`), so a temp root
is embedded once per helper life; `meaning_server.json` was set aside as `meaning_server.stale_8264.json` so the next
caller started a fresh helper (the old one idles out). Meaning selftest 13/13.

Merged tree, after every edit: `python maestro.py --selftest` SELFTEST PASS 113/113 (112 + the phase module);
scenarios (venv) A PASS 184.2 s, B PASS, C PASS, C2 PASS (dataviz, anthropic-skills:xlsx), D PASS, E PASS: 6/6;
both keys once more at M51 1.0 / M52 1.0: code 13bb19db6ac9: held-out 58 @1 14 / @3 23 / pool 48 (`trend --compare` vs the 1.0 arm 5d25fcfcd46a: only-first 0, only-second 0, McNemar p 1.0 IDENTICAL); walk-forward 81 (--before 2026-10-16) @1 10 / @3 17 / pool 44 (IDENTICAL to the 1.0 arm). Against the landed baseline (d9380c4: held-out @3 23, walk-forward @3 14) neither key falls, so the tree lands. The "held-out @3 26" of the 2026-10-24 `eval --no-infer` row (line 127, code 75f4e0321b85, M19 at 2.0) predates the landed M19 decision (section 5, 2aa355e: 26 -> 23 belongs to M19, not to M51 or M52); eval now reports inferred false on its own.

## 8. artifact-diagramming deliverable fix, 2026-10-25 afternoon (session b0f113f4, agent): the diagram kinds

the user: "fix artifact-diagramming next, land it when done". Diagnosis on an isolated copy of the live folder and state
(scratchpad diag_iso, nothing written to the live ledger; per-skill meaning rank, words rank, deliverable vote, fused):
"draw a diagram of the data flow" was already right (real library of 800 skills: artifact-diagramming 1st 78.669,
meaning#2, deliverable#1 of 2 voters; "diagram" was a DELIVERABLES stem and "diagramming" starts with it). The gap was
the other diagram-kind nouns, which `deliverable_of` read as no deliverable at all: "draw a schematic of how the
whisper hook talks to the meaning helper" fused#8 50.321 (top birds-eye 67.28), "make a flowchart of the landing
ritual" unranked (meaning#46), "make me a wireframe of the settings page" nothing. The chart prompt was correct
before and after: dataviz 6th of 800 on the real library (meaning#11, words#8, deliverable#6 of 15), 1st on the
scenarios' fresh 30-skill library 79.397; artifact-diagramming casts no chart vote (its description names no chart).

The fix (maestro.py, no new dial, EXPECTED_DIALS 50): DELIVERABLES gains flowchart(s), schematic(s), wireframe(s),
mockup(s), picture(s); `deliverable_of` folds "flow chart" to flowchart; `DELIVERABLE_KIN` names kinds of one family by
stem only (diagram <-> flowchart, schematic; wireframe <-> mockup), and `deliverable_reading` lets a skill vote when its
words start with any stem of the family. No skill is named in code. "sketch" stays out ("sketch out a plan" is not a
drawing). wireframe and mockup have no voter in this library (no description names them): honest, nothing invented.

After, real library: schematic/whisper artifact-diagramming fused#2 66.714 (deliverable#1; birds-eye 67.28 keeps 1st),
flowchart/landing gains the vote but stays #17 44.695 (the subject, land-a-change 74.114, is the right 1st),
"draw a schematic of the data flow" 1st 78.097 (was 61.7, 2nd), "draw a picture of the mechanism" 1st 81.967 (was
65.574, 2nd); chart and diagram prompts unchanged. Fresh library: schematic/whisper 1st 81.967 (was 2nd 65.574),
flowchart/landing 4th 61.848 (was 11th 45.455), picture 1st 81.967, C2 chart dataviz 1st 79.397 unchanged.

Selftest 115/115 (113 + deliverable_of on the kinds, deliverable_reading by kin stem; fixture description of the
diagramming skill now names a picture, not a chart, so the chart expectation is ["dataviz"] alone). Scenarios (venv)
8/8 PASS: F "draw a diagram of the data flow" -> artifact-diagramming, dataviz; G the schematic/whisper prompt ->
artifact-diagramming, plugin-authoring; both also PASS on d736cc8's code (the flip shows on the real library and in
G's score 65.574 -> 81.967), A-E unchanged. Paired key run on the isolated copy, dials as in file (M51 1.0, M52 1.0),
NEW arm 8380ba499ead then OLD arm 06e63a76f269 (d736cc8), 132 s on a warm meaning cache: held-out 58 @1 14 / @3 23 /
pool 48 both arms, COMPARE 23/58 vs 23/58 only-first 0, only-second 0, McNemar p 1.0 IDENTICAL; walk-forward 81
(--before 2026-10-16) @1 10 / @3 17 / pool 44 both arms, COMPARE 17/81 vs 17/81 IDENTICAL. Neither key moved: kept.

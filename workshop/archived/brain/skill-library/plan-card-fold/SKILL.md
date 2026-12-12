---
name: plan-card-fold
description: Fold a draft section of new GTnnn build cards (ideas, rescued cloud plans, gap lists) into C:\Autotrade\plans\PLAN.md in one pass that card_audit accepts - newest main, card ids and § numbers reserved with peer sessions and free on origin/main, every cite path-line true today, the section appended additions-only, each phase-3 card added to the §0 phase row AND the §14 Block C Order line, a phase-8 card to its row, literal "red tests:" and "done when" fields, then card_audit, cardcheck, the plan check and a mailbox note. fold_check.py (read-only) lists what the fold still needs before you splice and proves it after. Use this whenever you are about to append build cards or a new § to PLAN.md, write a splice*.py or append*.py for the plan, renumber or reserve GT ids, when card_audit says BLOCK_C, FIELD or PHASE_TAG after a fold, or when Max says "make sure PLAN.md is updated with" something. Chains plan-conventions memory, card-truth-check, additions-only-splice and card-build-receipt.
---

# plan-card-fold

On 2026-10-20 (session max-24) eleven cards GT198-GT208 went into PLAN.md as §30.7-§30.9. The fold needed four
edits besides the append: three §0 phase rows and the §14 Block C order line, done by a throwaway `splice789.py`
(transcript L1177); ids were reserved with two peer sessions first, and peers were told to pull after the land at
e2a7bcf (L1287). On 10-22 a rescued card failed card_audit because its field was "- tests (...)" not "- red tests"
and had no "done when" (L6040). Each fold rebuilt the same list by hand. This skill is that list plus a checker.

## Procedure

1. Read memory `plan-conventions.md` (card format, phases, Block C order) and the plan preface.
2. `git fetch`; draft on the newest origin/main, not a stale clone. Reserve GT ids and § numbers with every live
   session (peer-handoff; a #41 or SendMessage note naming the range) before writing them.
3. Write the draft section in a scratch file. Cards: `### GTnnn: title`, `- repo: ... · class · cost · depends: ...
   · phase N`, `- files:`/`- change:`/`- outcome:`, `- red tests:`, `- plants:`, `- done when:`.
4. `python fold_check.py DRAFT.md C:/Autotrade/plans/PLAN.md --repo C:/Autotrade` - fix every ID_TAKEN,
   SECTION_TAKEN, NO_RED, TESTS_NOT_RED, INVERSION; note each NEED_PHASE_ROW / NEED_BLOCK_C edit.
5. `python ../card-truth-check/cardcheck.py GTnnn --plan DRAFT.md` for the cites (path:line true today).
6. Append with additions-only-splice; the row edits are the only in-place changes, so write them as [OLD, NEW]
   pairs in a JSON file and pass `--edits FILE`; report the listed edits as the only non-additions. (Proved on the
   real fold: `e2a7bcf^` -> `e2a7bcf` reads `ADDITIONS_ONLY (+210 lines)` with five listed row edits.)
7. `fold_check.py DRAFT.md PLAN.md --folded` must print FOLD READY; then `python plans/card_audit.py`
   (INCONSISTENCIES 0) and the plan proofs (suggested, never required: proof-gates-suggest-only).
8. Land (land-a-change), then post on #41 / tell peers the § and phase rows changed and to pull before their next
   PLAN.md edit. When a card is later built, card-build-receipt keeps its evidence.

## The tool

```
python fold_check.py DRAFT.md PLAN.md [--repo C:/Autotrade] [--ref origin/main] [--json]
python fold_check.py DRAFT.md PLAN.md --folded     # PLAN.md already holds the draft
python fold_check.py --selftest                    # 13 checks, temp files only
```

Read-only, stdlib. The regexes mirror `plans/card_audit.py` at root 4421b80 (it is not imported). `--repo` reads
`<ref>:plans/PLAN.md` with `git show` (no fetch). Exit 0 FOLD READY (PHASE6_ROW / ID_MENTIONED are info), 1 needs.

## Receipt (real run 2026-10-24, read-only)

The real draft `scratchpad\sec30_789.md` against the plan as it was before its fold (`git show e2a7bcf^:plans/PLAN.md`):

```
  NEED_PHASE_ROW GT208: add to §0 phase 8 row
FOLD NEEDS 13 - cards 11, sections 3; NEED_BLOCK_C 6, NEED_PHASE_ROW 7, PHASE6_ROW 4
```

That is exactly splice789.py's edits (phase-3 row and Block C for GT198-GT203, phase-8 row for GT208, GT204-GT207 in
the phase-6 row). Against today's plan with `--folded --repo C:/Autotrade`: `FOLD READY - cards 11, sections 3;
nothing to do`; without `--folded`: `ID_TAKEN 11, SECTION_TAKEN 3`.

## Uses and limits

- It checks the plan's indexes, not meaning; card-truth-check checks cites against code, cold-reader-round meaning.
- "done when" is a convention: card_audit fills it from §0's defaults, so NO_DONE_WHEN is a fix-it, not an audit fail.
- Phase 6 order is computed (card_audit --waves); PHASE6_ROW only asks that the section be named in the prose row.
- If card_audit's LANDED set or regexes change, update the copies at the top of fold_check.py.

## Scars

- 2026-10-20 L1177: a hand splice script for three row edits plus the append; nothing checked the result but card_audit.
- 2026-10-20 L1303: claimed GT117's rule was lost; GT118 had taken it over. Grep later cards first (card-truth-check).
- 2026-10-22 L6040: "- tests (...)" field and no "done when" failed the audit after the rescue fold.

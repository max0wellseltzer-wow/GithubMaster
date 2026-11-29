# promise-ledger, iteration 1: the OLD tool against the gold set (2026-10-16)

Tool: `skill-snapshot/promise_ledger.py` (the version before this pass). Transcript: session 085faced, frozen at its
first 28,136 lines (`frozen.jsonl`, a byte prefix of the live file, so line numbers match it; deleted after the run
to save 121 MB - recreate with `head -n 28136 <session>.jsonl > frozen.jsonl` before rerunning any script here). Old run: 7,987 events,
8 compactions, 475 promises, 236 skipped as "no object", graded 239 = KEPT 150 / NO EVIDENCE 73 / RELEASED 16.

## Gold set (`../gold.jsonl`)

- 40 promises drawn with seed 20261016 from the old tool's graded rows, stratified 16 KEPT / 16 NO EVIDENCE /
  8 RELEASED (`make_sample.py`). Split, seeded and stratified the same way: 25 train / 15 holdout.
- Each was hand-labelled from streamed line-range reads (`reader.py`), with the verdict column hidden (`blind.jsonl`;
  the verdicts were sealed in `sealed_old_verdicts.jsonl` and joined only by `score.py` after all 40 labels were
  written to `labels.txt`).
- Gold labels: KEPT 33, RELEASED 3, UNCLEAR 4 (two standing policies, one behaviour pledge, one mis-extracted clause),
  NOT-KEPT 0. In this session nearly every sampled promise was in fact kept, so this set CANNOT measure false KEPTs on
  truly-open promises. The coincidence null below covers that gap.

## Accuracy (gold UNCLEAR excluded; an UNCHECKABLE on a definite label counts wrong)

| split | correct | accuracy |
|---|---|---|
| train | 8/22 | 0.36 |
| holdout | 5/14 | 0.36 |
| all | 13/36 | 0.36 |

## Per verdict

| verdict | predicted | correct | precision | gold n | recall |
|---|---|---|---|---|---|
| KEPT | 16 | 13 | 0.81 | 33 | 0.39 |
| NO EVIDENCE (= NOT-KEPT) | 16 | 0 | 0.00 | 0 | - |
| RELEASED | 8 | 0 | 0.00 | 3 | 0.00 |
| UNCHECKABLE | 0 | 0 | - | 4 | 0.00 |

Confusion: KEPT->KEPT 13, KEPT->NO EVIDENCE 13, KEPT->RELEASED 7, RELEASED->KEPT 1, RELEASED->NO EVIDENCE 2,
UNCLEAR->KEPT 2, UNCLEAR->NO EVIDENCE 1, UNCLEAR->RELEASED 1.

Pointer quality: of the 13 right KEPT verdicts, 5 point at a coincidental far-away line (g16, g17, g20, g24, g38), so
verdict-and-pointer right is 8/16 KEPT.

## Coincidence null (`null_test.py old`)

Every promise is given the object of another, randomly chosen promise (seed 7) and graded again at its own position.
Any KEPT is then a coincidence. Old: **KEPT on 85/223 = 0.38** of swapped promises, and RELEASED on 25.

## Error causes found

1. RELEASED fired on Max's long pastes (`<pasted_content>` walls contain "don't / instead / stop" and every common
   token): all 7 KEPT->RELEASED errors cite a paste or a long brief hundreds of lines later.
2. NO EVIDENCE for work done at once under other words: "I'll build `harness/evaluate.py` ..." then a Write of that
   file shares only one rare token; whole-message matching across the transcript needed 2.
3. The clause cut at em-dash and "(" threw away the specifics ("P12 first", "errata, UNVERIFIED files").
4. Far coincidental KEPTs (no window), and policies ("From now on I'll ...", "I'll only ...") graded as acts.
5. Peer-session messages and idle notices were treated as Max (a conditional's "next Max message" was a bot notice).

Full per-item table: `score_old.txt`. Old ledger JSON: `old_ledger.json`.

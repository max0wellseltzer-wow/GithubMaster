# promise-ledger, iteration 2: the NEW tool, old versus new (2026-10-16)

Same frozen transcript, same 40-item gold set (`../gold.jsonl`), same scorer (`../score.py`). Tuning used the 25
train items only (`../tune_variants.py` prints train rows only). The 15 holdout items were scored once, after the
parameters were fixed (turns 5, same-turn calls 5, clause cut on because/so/rather-than only).

New run: 475 promises -> KEPT 191 / NO EVIDENCE 70 / RELEASED 6 / UNCHECKABLE 208.

## Accuracy (gold UNCLEAR excluded; UNCHECKABLE on a definite label counts wrong)

| split | old | new |
|---|---|---|
| train (n=22) | 8/22 = 0.36 | 18/22 = 0.82 |
| holdout (n=14) | 5/14 = 0.36 | **12/14 = 0.86** |
| all (n=36) | 13/36 = 0.36 | 30/36 = 0.83 |

Holdout accuracy improved, so the new version is kept.

## Per verdict, all 40 (old -> new)

| verdict | precision old | precision new | recall old | recall new |
|---|---|---|---|---|
| KEPT | 13/16 = 0.81 | 29/29 = 1.00 | 13/33 = 0.39 | 29/33 = 0.88 |
| NO EVIDENCE | 0/16 = 0.00 | 0/6 = 0.00 | - (no gold NOT-KEPT) | - |
| RELEASED | 0/8 = 0.00 | 1/1 = 1.00 | 0/3 | 1/3 |
| UNCHECKABLE (correct = gold UNCLEAR) | - (0 issued) | 4/4 = 1.00 | 0/4 | 4/4 |

KEPT pointer quality: new 26/29 point at the act or its first step (wrong: g16, g20, g38); old 8/16.

## Coincidence null (`../null_test.py`): the false-KEPT rate the gold set cannot show

| | KEPT on swapped objects | RELEASED on swapped objects |
|---|---|---|
| old | 85/223 = 0.38 | 25 |
| new | 52/236 = 0.22 (same turn 31, two words 15, file name 6) | 4 |

So a new KEPT is still not proof: about 1 in 5 promises would be "kept" by a random object, mostly through the
same-turn one-word rule. Variants measured on train + null: same-turn calls 1 -> train 16/22, null 0.13; 3 -> 17/22,
0.19; 5 -> 18/22, 0.22; 8 -> 19/22, 0.24; unlimited -> 19/22, 0.33. 5 was chosen as the balance. An object-blind
"I'll X:" + next tool call rule was tried and dropped (no train gain, 51 null KEPTs).

## Remaining errors (6)

- g00 deferred "pick the strongest file ... cross-reference" (kept at L977 with different words) -> NO EVIDENCE.
- g18 "push the key takeaways to the siblings" (kept by SendMessage, no shared word) -> NO EVIDENCE.
- g33 "take the 8 doc-only ones ... myself" (kept 6+ tool calls later, other words) -> NO EVIDENCE.
- g29 holdout "rerun it when things quiet down" (watchers relaunched later) -> NO EVIDENCE.
- g22 holdout, g23: conditions that never came (a probe killed by a restart; "Name the ONE goal ... I'll pin it")
  -> NO EVIDENCE instead of RELEASED. Neither phrasing is a recognised conditional.

## What changed in the matcher

1. Evidence window bounded to the promise's task: until Max's 5th message after it (a compaction counts as one).
2. Matching unit is ONE tool_use input, ONE sentence of later text, or ONE tool-result line (was a whole event).
3. Same-turn rule: an immediate promise (not deferred, no when/once/after) is kept by one of its next 5 tool calls in
   the same turn that shares one rare word of the full object.
4. File-name identity: a rare file name or backticked name from the promise appearing in a later tool call = KEPT.
5. RELEASED needs a stop word and the object in ONE sentence of a short Max message (pastes stripped), in the window;
   peer-session messages, idle notices and skill loads are no longer Max.
6. UNCHECKABLE is now a reported verdict: standing policies ("From now on I'll", "I'll only / be / keep"), embedded
   clauses ("what I'll build"), and objects with < 2 rare tokens and no name. Before, these were silently skipped or
   graded.
7. Clause cut keeps em-dash and parenthesis specifics; stemmer folds a final e (reference ~ referencing); "say
   \"go,\"** and I'll" now parses as a conditional.

Selftest 11/11 (9 old checks + MAIN FIX + UNCHECKABLE); `../old_on_plant.py` shows both new checks FAIL on the old tool.
Full per-item table: `score_new.txt`. New ledger JSON: `new_ledger.json`.

---
name: phonotactic-check
description: Does a new name "sound like" the vocabulary it joins? Train a character bigram model with word boundaries (smoothed toward a character unigram so never-seen letters are improbable) on a vocabulary of names - CSV column names, tickers, config keys, skill names, test ids - and score each new token's mean bits per transition against the LEAVE-ONE-OUT norm of the vocabulary itself; FOREIGN when its robust z passes 3, KNOWN when already present, else NATIVE, with the nearest vocabulary word by edit distance and a "possible typo of X" hint at distance 1-2. Use this whenever a new CSV, feed or config arrives with column or key names that should match a known schema, before a new skill or test name is added, when Max asks "is this column name a typo?", or a join silently drops a misspelled field. Pairs with schema-contract, data-intake, edit-distance and data-hygiene.
---

# phonotactic-check

OUT THERE extra (linguistics).

## The pitch [IMAGINED]

Every language has sound rules (phonotactics). An English speaker knows "blick" could be a word and "bnick" could not, without a dictionary. A vocabulary of names has the same hidden rules, so a mistyped or foreign name stands out before anyone looks it up.

## The mechanism [REAL]

The model is a bigram over `^name$` with Dirichlet smoothing toward a character unigram over an assumed 40-symbol alphabet. The norm is a leave-one-out surprisal per vocabulary word (its counts are removed exactly, then restored), and the robust z uses the median and MAD. The nearest neighbour comes from Levenshtein distance. A real run on 2026-10-16 trained on the 587 live skill names (leave-one-out norm 3.72 bits per transition, MAD 0.37):

- `xqj-zzkv` scored 10.0 bits, z 17.2, **FOREIGN**.
- `bootstrap-cl` and `walk-froward-split` sounded native but got **"possible typo of bootstrap-ci / walk-forward-split"**.
- The four new names tested from this build (kruskal-count, egregore-mailbox, knuth-plass-split, petrie-seriation) were all NATIVE.

The first version used plain add-k smoothing, and its own selftest caught a keyboard mash scoring only z 1.96 (NATIVE). The unigram backoff fixed that before this version shipped.

Closest live skills and why they differ: edit-distance measures string distance to known words, but a name far from every word still passes it. data-intake and schema-contract check declared schemas. None models what a plausible new name looks like. metaphor.py: BUILD.

## Procedure

1. Vocabulary: a known file's header (`--header-of known.csv`) or a word list.
2. New tokens: `--tokens-of new.csv`, a list, or arguments.
3. FOREIGN tokens or typo hints mean you check the field mapping before joining (exit 1 if any FOREIGN).

## Tool

```
python phonotactic.py VOCAB.txt TOKEN ... [--z 3] [--k 2]
python phonotactic.py --header-of known.csv --tokens-of new.csv
python phonotactic.py --selftest
```
Output: `FOREIGN  xqj-zzkv  10.026 bits z 17.19  nearest x-ray (edit 6)` and `NATIVE  walk-froward-split ... possible typo of walk-forward-split`.

Selftest: 8 checks (a plausible column NATIVE, a mash FOREIGN, KNOWN, a transposition typo hint, a bits gap, edit distance, exact leave-one-out removal, CSV header). **Planted 1, caught 1.** Raising the FOREIGN threshold x10 failed the mash check.

Pairs with schema-contract, data-intake, edit-distance and data-hygiene.

## Provenance

`skill-foundry dry run 2026-10-16: phonotactic-check: PASSES ALL GATES`. Finder top hit: isotonic-calibration, norm 0.20.

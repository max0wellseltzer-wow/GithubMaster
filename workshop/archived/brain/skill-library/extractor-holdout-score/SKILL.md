---
name: extractor-holdout-score
description: Score any text extractor (a regex, a parser, an LLM reader) against an answer key - right / wrong / none per set with Wilson 95% intervals, a dev set plus a holdout that must be disjoint (refuses a shared id or identical text), miss triage (the expected answer is written in the text but was not extracted, vs absent, vs answer-key suspect), a per-case before/after diff that flags every regression, and a pre-registration whose sha256 is locked before the first score. Use this whenever a reader of documents is compared with another reader, a rule change to an extractor is judged ("did the new regex help?"), someone is about to write a score.py / misses.py / build_set.py for a one-off eval, a holdout is carved from data already looked at, or a result must not move after the bar was set. Pairs with extractor-coverage, test-expectation-oracle and pre-register.
---

# extractor-holdout-score

From session max-24 (2026-10-20 .. 10-21, transcript L1541-2198). Testing TypeSafe against tv-harvest's reverse-split
regex took four hand scripts in scratchpad\ts_eval (build_set.py, score.py, misses.py, why_abandon.py) and a
PREREG.md. Each rule change to the regex then needed dev AND holdout re-scored by hand, and a before/after list read by
eye to see which case flipped (before.txt / after.txt). The parts that are not about stock splits are this tool:
the tally, the intervals, the disjoint holdout, the "was the answer even in the text?" triage, the per-case diff, and
a lock on the pre-registration so the bar cannot move after the first look.

## The tool

`holdout_score.py`, pure stdlib, `--selftest` 15/15.

```
python holdout_score.py prereg PREREG.md                    # writes PREREG.md.lock.json (sha256 + UTC time)
python holdout_score.py score --dev dev.jsonl --holdout ho.jsonl --call ext.py:extract --prereg PREREG.md --out A.json
python holdout_score.py score --dev dev.jsonl --cmd "python my_reader.py" --no-prereg     # exploratory, says so
python holdout_score.py diff A.json B.json                  # every changed case; exit 1 on any regression
python holdout_score.py --selftest
```

- Cases: JSONL with `id`, `text` or `path` (relative to the cases file), `expected` (a string, or null when the right
  answer is "no answer"), optional `forms` (the strings that count as "the answer is written here", for triage).
- Extractor: `--call module:function` (module may be a .py path) returns a string or None; or `--cmd`, text on
  stdin, stripped stdout is the answer. A crash on one case is recorded as none with the error, not a stop.
- Matching is whitespace-collapsed and case-folded string equality.
- Triage of every non-right case: `in-text-not-extracted`, `in-text-but-wrong-answer`, `absent-from-text`,
  `key-suspect` (the expected answer is absent but the extracted one is present - read it by hand, the key may be
  wrong; PREREG.md for ts_eval said Yahoo can be wrong), `answered-when-none-expected`.
- Diff: right -> anything is REGRESSION; none -> wrong is also a REGRESSION (a wrong answer is worse than none);
  -> right is FIXED; other moves CHANGED; ids added or dropped are listed.
- Exit codes: 0 ok, 1 regression (diff), 2 REFUSED (holdout overlaps dev, no prereg lock, PREREG edited after its
  lock, bad case line).

## Real run (2026-10-24, read-only)

ts_eval's 40-case set and 40-case holdout converted by scratchpad\holdout_real\adapt.py (which reuses tv-harvest's
`ratio_in` exactly as score.py arm A did, with bytecode writes off), PREREG.md copied and locked:

```
holdout  right 37  wrong 0  none 3  of 40  right rate 0.925 (Wilson 95% 0.801-0.974)
```
Dev was right 35, wrong 1, none 4; the one wrong case triaged as key-suspect.

## Uses and limits
- Domain-free: the adapter that turns your data into cases and your extractor into a function is yours (see adapt.py
  as the example). Keep it next to the cases file.
- Triage is a substring search over `forms`; a ratio written as words ("one-for-twenty") counts only if listed.
- `prereg` locks a file; it does not judge what the file says. The pass bar is still read by a human or by
  pre-register.
- Re-score dev and holdout after every rule change and `diff` both (plant-the-bug L2073 lesson); a FIXED on dev
  with a REGRESSION on holdout is overfitting.
- Not for lines an extractor never looked at in one document (extractor-coverage), and not for where a test's
  expected number came from (test-expectation-oracle).

## Scars
- 2026-10-21 (L1541-2198): before.txt / after.txt compared by eye after a regex change; a per-case diff was the
  missing step.
- 2026-10-21: the holdout was built with build_set.py's SKIP list from set.json; nothing checked it was disjoint.
  This tool refuses on a shared id or an identical text.
- 2026-10-24: foundry dry run passed yaml-safe, metaphor, finder (top hit time-loop-self-consistency 0.30 vs 0.6),
  collision; stopped only at source-labels (no claim lines in a pitch).

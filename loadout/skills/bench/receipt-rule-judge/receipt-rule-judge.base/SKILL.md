---
name: receipt-rule-judge
description: Applies the receipt rule to usage.txt (RECEIPT only if every bare run costs more than every arm run, 3 a side). Use before calling an arm cheaper or better, or when a verdict looks like a tie dressed as a win.
---

# Receipt rule judge

The rule from wayfinder TESTS.md (rule-win): an arm is a RECEIPT against bare only when every bare run costs more
than every run of the arm, with at least three runs a side, on the same sheet, question and model. An arm that is
cheaper on average but overlaps bare on any run is not a receipt. A cheaper arm with any WRONG run is a loss.

## Cost

No model is used. The script reads `usage.txt` through armsGHM and prints one line per arm and question.

## Steps

1. Run the judge for every arm, or for one arm:
   ```bash
   python3 -B {{GHM}}/loadout/skills/bench/receipt-rule-judge/receipt_judge.py
   python3 -B {{GHM}}/loadout/skills/bench/receipt-rule-judge/receipt_judge.py --arm <arm> --sheet <part of sheet name>
   ```
2. Read each verdict:
   - RECEIPT: cheaper on every run, every arm run RIGHT.
   - NOT ALL RIGHT: cheaper on every run, but an arm run was WRONG. A loss.
   - NO RECEIPT: the costs overlap. Not a saving.
   - TOO FEW: under three runs a side. Run more.
3. Check the self-test once: `python3 -B {{GHM}}/loadout/skills/bench/receipt-rule-judge/receipt_judge.py --selftest`.
4. Report the verdicts with the run counts and cost ranges copied from the output.

## Report

```
ARM:      <arm> vs bare: <verdict> on <n> questions (<sheet>, <model>)
RECEIPTS: <count>, NOT ALL RIGHT: <count>, NO RECEIPT: <count>, TOO FEW: <count>
SOURCE:   workshop/bench/usage.txt; WAYFINDER rule-win in TESTS.md
```

## Rules

- Rows from another machine or another sheet label are another round. The judge keeps them apart: keep it that way.
- The rule is strict on purpose. A cheaper-on-average arm with overlapping runs is NO RECEIPT, not a win.

## When

Apply the bench's receipt rule to usage.txt for each arm against bare - RECEIPT only when every bare run costs more than every run of the arm, with at least three runs a side. Use before calling an arm cheaper or better, or when a verdict looks like a tie dressed as a win. Reads only; no session starts.

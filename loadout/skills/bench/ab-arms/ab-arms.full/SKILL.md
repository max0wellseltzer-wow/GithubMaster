---
name: ab-arms-full
description: Runs a frozen question sheet under bare and presets, five runs each, for a receipt that a saving is real. Use before recommending a preset, after ab-arms-quick, or before claiming a percent saving. Costs real money; asks first.
---

# Ab arms (full)

The receipt form: the same frozen sheet under `bare` and two or more presets, each question sat several times, with
the model the work really uses. Every run's measures go to `usage.txt`. The verdict comes from `receipt-rule-judge`.

## Cost (say this, then ask)

- Sonnet runs on a real edit cost much more than haiku recall: GithubMaster measured bare at $0.42-0.47 a run on the
  wide-four task with sonnet (workshop/vaults/wayfinder/first-whole-preset/23-the-80-playbook.md), and $0.225 for a
  lean-long edit (FINDINGS.md).
- Estimate: arms x questions x runs x cost per run. Show the total before you ask.
- Ask: "Run <n> arms x <q> questions x 5 runs on <model>? About $<total>." Wait for yes.

## Steps

1. Run the free check first: `memory-exam-keep` on the same sheet. A sheet whose grades fail the check gives no receipt.
2. Run the arms, five runs a side (the bench counts runs per question):
   ```bash
   python3 -B {{GHM}}/workshop/bench/benchGHM.py --exam <repo> --questions <sheet.toml> --model <model> --arm bare --arm <preset1> --arm <preset2>
   ```
   Run it again to add runs; each call appends rows to `usage.txt`.
3. Judge the receipts:
   ```bash
   python3 -B {{GHM}}/loadout/skills/bench/receipt-rule-judge/receipt_judge.py --arm <preset>
   ```
4. Compare with the sign test if the bench gave a pair: `benchGHM.py --paired <arm> bare`.
5. Read the cost columns beside each verdict. A cheap WRONG arm is a loss.

## Report

```
SHEET:    <sheet>, model <model>, <n> runs a side
ARMS:     <arm>: RECEIPT | NOT ALL RIGHT | NO RECEIPT | TOO FEW; cost <mean> vs bare <mean>
SIGN:     <WIN | LOSS | TIE> (from --paired), if run
NEXT:     adopt <preset> | keep bare | more runs
```

## Rules

- A receipt needs every bare run to cost more than every arm run, with at least three runs a side, on the same question and model.
- Never compare runs from different sheet labels or machines: they are different rounds.

## When

Run a frozen question sheet under bare and several presets with the model that matters, five runs each, to get a receipt that a saving is real. Use before recommending a preset, after ab-arms-quick gave a lead, or before a claim of a percent saving. Costs real money; asks first.

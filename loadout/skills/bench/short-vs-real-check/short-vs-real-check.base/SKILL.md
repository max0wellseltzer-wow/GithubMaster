---
name: short-vs-real-check
description: Confirms a saving seen on short recall questions also holds on a real edit task graded by a hidden test. Use when a cut wins on short questions, or asked 'is that saving real work'. Costs real money; asks first.
---

# Short vs real check

A cut that wins on short questions can lose on real work. GithubMaster measured this: a whole-prompt replacement
was the cheapest recall arm and cost 68% more on a real edit, because the session flailed
(workshop/research/2026-11-25_stack-experiments/FINDINGS.md, lesson 2). So a short-question saving is checked on a real edit.

## Cost (say this, then ask)

- Real edit runs use the stronger model and cost much more than recall: bare on wide-four with sonnet was $0.42-0.47 a run
  (23-the-80-playbook.md); lean-long on the rent-csv edit was $0.225 (FINDINGS.md).
- Use 3 to 5 runs a side: 3 against 3 gives about 11% false wins (23-the-80-playbook.md, build order).
- Ask: "Run bare and <arm> on the real edit sheet, <n> runs each, sonnet? About $<estimate>." Wait for yes.

## Steps

1. Take the saving from `short-vs-real` evidence: the arm, and its measured saving on short questions (from `benchGHM.py --odds` or `--rent`).
2. Pick the real edit sheet: `workshop/vaults/wayfinder/first-whole-preset/read-task/wide-exam.toml` (its hidden test grades the edit).
   Run the keep check first: `memory-exam-keep` on it.
3. Run both arms on the sheet:
   ```bash
   python3 -B {{GHM}}/workshop/bench/benchGHM.py --exam <repo> --questions <wide-exam.toml> --model sonnet --arm bare --arm <arm>
   ```
   Add runs with the same command until each side has 3 to 5 runs.
4. Judge: `python3 -B {{GHM}}/loadout/skills/bench/receipt-rule-judge/receipt_judge.py --arm <arm> --sheet wide`.
5. The saving holds only if the arm is RECEIPT on the real sheet. If it is NOT ALL RIGHT, or NO RECEIPT, or the
   cost went up, the short-question saving does not transfer: report it as such.

## Report

```
SHORT:    <arm> saves <x>% on short questions (<source>)
REAL:     <arm> on <sheet>, sonnet, <n> runs a side: RECEIPT | NOT ALL RIGHT | NO RECEIPT | TOO FEW; cost <a> vs <b>
VERDICT:  holds | does not transfer (<why>)
```

## Rules

- A saving on recall questions is never adopted for real edit work without this check.
- Use the hidden test as the grade. Do not grade it by reading the diff.

## When

Confirm a saving found on short recall questions also holds on a real edit task, with the hidden test as grader, before the saving is trusted. Use when a cut wins on short questions, before adopting it for real work, or when someone asks whether a saving is real work. Starts real sessions; costs real money; asks first.

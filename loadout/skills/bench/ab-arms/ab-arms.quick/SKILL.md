---
name: ab-arms-quick
description: Compares bare with one preset on a frozen sheet using the cheap model, to see if it deserves a full test. Use when a preset or piece needs a first look, or before ab-arms-full. Real sessions, cents a question; asks first.
---

# Ab arms (quick)

Puts the same frozen questions to two arms: `bare` (no preset) and one preset, each question in a fresh session,
hooks on. Each answer's measures go to `usage.txt`. The quick form uses haiku and few runs: a first look only.

## Cost (say this, then ask)

- Each question under each arm is one session. On haiku a recall question costs about a cent or less: GithubMaster's
  measure was $0.00293 per run on lean-long (workshop/research/2026-11-25_stack-experiments/FINDINGS.md).
- Estimate: arms x questions x runs x cost. Show the number before you ask.
- Ask: "Run bare and <preset> on <sheet>, haiku, <n> runs each? About $<estimate>." Wait for yes.

## Steps

1. Pick the repo to test (a copy is used by the bench; the repo is not changed) and the sheet. Use a question
   sheet with a `[[q]]` block per question (read-exam.toml or a sheet under workshop/vaults/wayfinder/).
2. Check the sheet's build questions have their reference patches first, so the grades can be trusted:
   `memory-exam-keep` does this with no tokens.
3. Run the two arms:
   ```bash
   python3 -B {{GHM}}/workshop/bench/benchGHM.py --exam <repo> --questions <sheet.toml> --model haiku --arm bare --arm <preset>
   ```
   The preset name is a file under loadout/presets/use/ (for example lean-long).
4. Read the table: right answers per arm, and cost. Then run `receipt-rule-judge` for the receipt rule.
5. Quick results are leads. Run `ab-arms-full` before trusting a saving.

## Report

```
ARMS:     bare vs <preset> on <sheet>, haiku, <n> runs each
RIGHT:    bare <r>/<n>, <preset> <r>/<n>
COST:     bare $<mean>, <preset> $<mean>
VERDICT:  lead | not worth a full test (<why>)
```

## Rules

- Quick is a lead, not a receipt: fewer than three runs a side cannot give a receipt.
- A cheaper arm that gets any question WRONG is a loss (armsGHM's rule).

## When

Compare bare against one preset on a frozen question sheet with the cheap model, to see in minutes whether a preset is worth a full test. Use when a new preset or piece needs a first look, or before ab-arms-full. Starts real sessions; costs cents per question on haiku; asks first.

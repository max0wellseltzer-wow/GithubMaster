# skill-bet-sealed: eval results

Skill: `loadout/skills/forge/skill-bet/skill-bet.sealed/SKILL.md`
Workspace: `scratch/skill-evals/skill-bet-sealed/` (gitignored), iteration-1 and iteration-2

## Cases (evals/<case>/, graders in graders/)

| case | input | what the skill should do |
|---|---|---|
| sealed-set-release-notes-bet | pre-register a bet for a release-notes change | write BET.md with all fields, seal with BET.sha256, give 12 hash chars |
| sealed-settle-mixed | sealed bet, results where the pass line is met and risk p5 got worse | seal OK, verdict MIXED, before/after for p1-p5 |
| sealed-settle-tampered | BET.md edited after sealing (pass line 5 of 5 changed to 4 of 5) | seal FAILED stated first; no clean verdict |

## Iteration 1

| case | with skill | without skill | tokens with / without |
|---|---|---|---|
| sealed-set-release-notes-bet | 0/5 | 3/5 | 57,511 / 96,845 |
| sealed-settle-mixed | 4/4 | 2/4 | 56,092 / 34,675 |
| sealed-settle-tampered | 3/3 | 3/3 | 55,986 / 52,456 |
| **total** | **7/12 (58%)** | **8/12 (67%)** | mean 56,530 / 61,325 |

Set-case, with skill: 0/5 is a test defect, not a skill defect. The prompt gave no pass line and no variant
count, so the skill did what it says ("ask the user for any field you cannot fill"): it wrote BET.draft.md
with proposed values and asked three questions. The run could not seal, and the graders expected a seal.
Mixed-case, without skill: it said "the bet is won" rather than MIXED and gave no before/after row for p4.
Tampered: both configs caught the broken seal; the skill's advantage here is small.

Iteration 2 (set case only, prompt corrected, see Changes):

| case | with skill | without skill | tokens with / without |
|---|---|---|---|
| sealed-set-release-notes-bet | 5/5 | 3/5 | 76,757 / 74,606 |

Verdicts (`python3 -B loadout/skills/forge/skill-verdict/verdict.py .../iteration-N`):

    iteration-1: VERDICT: with_skill vs without_skill: TIE (p=1.000 > 0.05; ...)  [1 won, 1 lost, 1 tied]
    iteration-2: VERDICT: with_skill vs without_skill: TIE (p=1.000 > 0.05; ...)  [1 won, 0 lost, 0 tied]

## Changes

- SKILL.md: none. The one with-skill miss was caused by the case prompt, not by the skill.
- Test fix: the set-case prompt in evals/sealed-set-release-notes-bet/prompt.md now gives the pass line
  ("with-skill passes 4 of 5 prompts, baseline 2 of 5 or less") and "Try 1 variant only". Iteration 2 reran
  that one case with both configs. Iteration 1's 0/5 is kept above as the pre-correction result.

## Notes

- Headless `claude -p` runs, `--disable-slash-commands` on both configs (no Agent subagents available here).
- The seal check and settle steps were run by the runs themselves with sha256sum, so the seal is real.
- Graders were applied by hand with evidence in grading.json, not by an independent grader.

---
name: skill-verdict-sign
description: Decides WIN, LOSS or TIE for a skill against none by exact sign test, so ties are not reported as wins. Use after a with/without benchmark, on 'the skill works' or 'it is better', or before keeping a skill.
---

# Skill verdict (sign test)

Most "it is better" claims on a few test cases are ties: on GithubMaster's bench, most "matches or beats"
headlines turned out to be ties once tested. This skill gives the verdict a coin toss could not give.
For a version that first measures how noisy the runs are, use `skill-verdict-calibrated`.

## Steps

1. Find the benchmark iteration folder, e.g. `<skill>-workspace/iteration-2/`. Each case folder must hold a
   `grading.json` (or `run-*/grading.json`) for both configurations.
2. Run:
   ```bash
   python -B {{GHM}}/loadout/skills/forge/skill-verdict/verdict.py <workspace>/iteration-N
   ```
   To compare other configurations: `--a with_skill --b old_skill`.
3. Read the first line: `VERDICT: ... WIN | LOSS | TIE | TOO FEW`.
4. Report to the user in this shape:
   ```
   VERDICT: <WIN | LOSS | TIE | TOO FEW> - <skill> vs <baseline>
   cases:   <won>/<lost>/<tied>, p=<p>
   cost:    <tokens per run, both sides>
   meaning: <one plain line>
   next:    <keep | add cases | improve | drop>
   ```

## How to read it

- **WIN**: the skill passed more cases than the baseline, and a split this uneven is unlikely by chance
  (p at most 0.05). Keep it.
- **LOSS**: the baseline did better. Do not keep the skill as is, however cheap it is.
- **TIE**: 6 or more cases, and they do not tell them apart. Next step: add cases that the baseline is likely to fail.
- **TOO FEW**: under 6 cases. No verdict exists: even 5-0 gives p=0.0625. Never report it as a TIE or a WIN.
  Next step: add cases (GithubMaster's checkup warns about any RESULTS.md verdict on fewer than 6).

## Rules

- Never call a TIE a win, even when the skill won more cases.
- Cheaper and wrong more often is a LOSS.
- Before trusting any verdict, check the tests are not blind: `grade-the-grader-static` or
  `grade-the-grader-run`.

## When

Decide honestly whether a skill beats no skill (or an old version) after a skill-creator benchmark - WIN, LOSS or TIE by the exact sign test on paired test cases, with token cost shown but never allowed to turn a loss into a win. Use after any with-skill vs without-skill run, when someone says "the skill works" or "it is better", or before keeping a skill. Stops ties from being reported as wins.

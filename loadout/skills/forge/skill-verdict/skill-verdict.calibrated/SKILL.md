---
name: skill-verdict-calibrated
description: "Careful verdict on whether a skill helps: measures test noise first, then sign test, winner only if every run is right. Use for a widely installed skill, close versions, or a surprising quick verdict. Twice the cost."
---

# Skill verdict (calibrated)

A test bench can call a win when nothing changed. GithubMaster measured this (wayfinder ticket 21-e0): with
3 runs a side, about 10% of "wins" between two identical setups were false; with 5 a side, about 0.8%.
This version measures your bench's noise before it trusts a verdict.

## Steps

1. **Noise run.** For every test case, run the baseline (no skill) a second time, into a configuration named
   `without_skill_2`, exactly as the first. Grade it with the same graders.
2. **Noise verdict.** Judge baseline against baseline:
   ```bash
   python -B {{GHM}}/loadout/skills/forge/skill-verdict/verdict.py <workspace>/iteration-N --a without_skill --b without_skill_2
   ```
   - If it says WIN or LOSS: the bench is too noisy. Stop here: do not run steps 3 or 4, and do not print a WIN
     or LOSS anywhere, not even marked "not trusted". Next step: more runs per case (3 or more, in
     `run-1/`, `run-2/`...) or stricter graders (`grade-the-grader-static`). Do not judge the skill yet.
   - Note how many cases parted the two baselines. That count is the noise.
3. **Real verdict** (only when the bench is OK).
   ```bash
   python -B {{GHM}}/loadout/skills/forge/skill-verdict/verdict.py <workspace>/iteration-N --a with_skill --b without_skill
   ```
4. **All-right rule** (from GithubMaster's `armsGHM.py`): the skill only counts as the winner if every one of
   its runs passed every assertion. Check each with-skill `grading.json`: any failed expectation means
   "WIN, but not all right" - name the failing case.
5. Report:
   ```
   NOISE:   baseline vs baseline parted <n> of <N> cases -> bench <OK | TOO NOISY>
   VERDICT: <WIN | LOSS | TIE>, p=<p>   (<won>/<lost>/<tied>)
   ALL RIGHT: yes | no (<cases that failed>)
   COST:    <tokens per run, both sides>
   next:    <keep | more runs | stricter graders | improve | drop>
   ```
   If the bench is TOO NOISY, the report is only these two lines, and the VERDICT line reads
   `VERDICT: none - bench too noisy to judge the skill`:
   ```
   NOISE:   baseline vs baseline parted <n> of <N> cases -> TOO NOISY
   VERDICT: none - bench too noisy to judge the skill
   next:    more runs | stricter graders
   ```

## Rules

- A WIN is only trusted when the noise run parted fewer cases than the real run won.
- A cheaper skill that fails more often is a LOSS.
- Never pool runs from different versions of the skill or different test sets: compare like with like.

## When

The careful verdict on whether a skill really helps - first runs the baseline against itself to measure how noisy the test runs are (a false-win check), then judges skill vs baseline by sign test, and only counts a skill as the winner if every one of its runs was right. Use for a skill that will be used a lot or installed widely, when two versions are close, or when a past quick verdict surprised you. Costs about twice the runs of skill-verdict-sign.

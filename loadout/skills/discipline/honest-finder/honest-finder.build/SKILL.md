---
name: honest-finder-build
description: Builds a 'find the best X' search that counts tries, compares with a matched null and returns a hypothesis. Use when asked for a best-setting, most-useful-feature or biggest-effect finder.
---

# Honest finder (build)

A search that keeps the best of many tries looks good by luck alone. The honest finder counts its tries (k),
and checks the winner against shuffled data. Its winner is only a hypothesis to test on new data.

## Steps

1. Write down the one value the finder ranks (for example a score or an effect size), and the list of single
   changes it will try. Count the list: that number is k.
2. Make a null: the same search run on data that cannot contain the effect, such as shuffled labels or shuffled
   rows. Run it at least 200 times. Keep the best value of each run.
3. Run the finder. Save its scores as JSON in this form:
   `{"winner": "<name>", "scores": {"<change>": <value>, ...}, "null": [<best of run 1>, <best of run 2>, ...]}`
4. Judge it:
   `python3 -B {{GHM}}/loadout/skills/discipline/honest-finder/finder_null.py <scores.json>`
5. Report the output lines (k, best, null threshold, p-value, verdict). If the verdict is `NOT BEATEN`, the
   winner is noise: say so.
6. Even when beaten, label the winner HYPOTHESIS. The next step is a new test on data the search did not see.

## Rules

- Never return only the winner. Always return k and the verdict together.
- A finder never changes a setting by itself. It prints a candidate.
- Use the number of tries in the threshold (0.05 divided by k). Do not use 0.05 alone.
- If there is no null, the result has no verdict: say "no null, not judged".

## When

Build a "find the best X" search - a sensitivity or ablation finder that reports how many single changes it tried (k), compares the best against a matched null, and returns the winner as a hypothesis to test, never as a setting to adopt. Use when asked for a best-setting, most-useful-feature or biggest-effect finder. Use honest-finder-review to check an existing one.

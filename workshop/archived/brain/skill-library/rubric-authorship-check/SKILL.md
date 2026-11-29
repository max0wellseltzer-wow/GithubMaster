---
name: rubric-authorship-check
description: Check who wrote a grading rubric and whether its wording could steer verdicts toward the author. Use this whenever a rubric is reused from the session under test.
---

# rubric-authorship-check

1. Locate the rubric and its date with `find . -type f -iname "*rubric*" -printf "%p %TY-%Tm-%Td\n"`. Then run `git log` on that path for the author.
2. Flag criteria with soft words using `grep -rniE "reasonable|mostly|appropriate" --include="*rubric*" .`.
3. Rewrite flagged criteria as yes or no questions in a separate copy, never in place.
4. Have a grader score a few moments with both versions and report any verdict that changes.

Parents: human-computer-interaction-researcher (wording effects on respondents) x tribe-view (in-group wording) x BLIND CALIBRATION

Status: Method only: not yet tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.

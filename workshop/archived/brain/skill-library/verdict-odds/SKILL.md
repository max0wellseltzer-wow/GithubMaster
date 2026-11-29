---
name: verdict-odds
description: Ask a judge for a probability for each verdict and score with Brier, so confidence is tested too. Use where a reviewer's sure and unsure answers should be treated differently.
---

# verdict-odds

1. Require probabilities adding to 1 on the last line.
2. Score with `brier-book` logic.
3. Route high confidence on, and send the unsure cases to a stronger model. Test that routing on an exam.

Parents: Superforecasting x Colosseum verdicts

Status: Method only: not yet tested on this project.

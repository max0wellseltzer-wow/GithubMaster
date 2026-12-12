---
name: danger-weighted-fitness
description: Score prompts and models with an error that costs far more than others, so optimizing can't buy accuracy with the dangerous mistake. Use whenever one wrong answer is worse than the rest.
---

# danger-weighted-fitness

1. Name the dangerous error and its cost in ordinary errors, before any run.
2. Set `danger` and `danger_cost` in a prompt-exam folder.
3. Report the raw score and false-danger count beside fitness, so nobody hides behind one number.

Parents: Colosseum x asymmetric loss in risk management

Status: Method only: not yet tested on this project.

---
name: punish-the-win-audit
description: Looks for the point where a selection pressure rewards the wrong behavior, such as approving too often. Use this whenever a score rises while outside checks do not.
---

# punish-the-win-audit

1. Name what the grader rewards, in one sentence.
2. Find cases where the correct answer is to refuse and see how arms score on them.
3. Compare arm scores on those cases across generations.
4. If scores fall as generations rise, report that the loop selects against refusing.

Parents: mullers-ratchet (irreversible loss under selection) x dark-matter (study what the model cannot explain) x HONESTY

Status: Method only: not yet tested on this project.

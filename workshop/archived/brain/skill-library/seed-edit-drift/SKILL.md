---
name: seed-edit-drift
description: Measures how far a seed has moved from its first version after several edits. Use this whenever a seed was revised many times and may have lost its point.
---

# seed-edit-drift

1. Get each version with `git log --oneline -- FILE` and `git show SHA:FILE`.
2. Compare first and latest with past-self.
3. List stances whose polarity or certainty changed and any dropped topics.
4. Ask Max if the change was wanted.

Parents: meaning-drift (lexical drift against meaning flips) x past-self (stance drift between versions) x DRIFT

Status: Method only: not yet tested on this project.

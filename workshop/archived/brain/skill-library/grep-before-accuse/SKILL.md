---
name: grep-before-accuse
description: Search the corpus before saying something was missed or never done. Use this whenever Claude is about to write that an earlier session failed to check, test or record something.
---

# grep-before-accuse

1. Write the accusation as a searchable statement, such as "this was never tested".
2. Run `grep -rniE "never (checked|tested|recorded|done)|not (checked|tested|recorded)|missed" --include=*.md --include=*.py --include=*.json . | head -20` to list existing notes that use those synonyms.
3. Check history with `git log --oneline -n 300 --grep="test"`, which stays bounded and avoids the timeout of a full `-S` search.
4. If any hit exists, withdraw the accusation, since a false accusation costs more than a false novelty claim.

Parents: lane-resurrection (re-read standing verdicts) x backup-witness (independent record) x P2

Status: Method only: not yet tested on this project.

Tested: its commands were run after repair, status PASS. Job not re-judged since.

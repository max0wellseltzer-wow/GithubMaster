---
name: grep-before-missing
description: Forces a corpus search before anyone writes that the brain or plans lack something. Use this whenever a session is about to say a note, rule, tool or decision does not exist.
---

# grep-before-missing

1. Write the thing believed missing as three different phrasings, including its standard name.
2. Grep brain/, plans/PLAN_TOC.md, PLANS_IN_USE.md and DECISIONS.md for each phrasing.
3. Run python brain/ask.py with the same query and record whether it refuses.
4. Only if all searches are empty, say missing and list the exact patterns tried.

Parents: extractor-coverage (find skipped lines by trigger words) x memory-prune (index lines that miss) x P2 grep the corpus first

Status: Method only: not yet tested on this project.

---
name: finder-hit-rate-check
description: Check whether the skill finder surfaces the intended skill using real wording rather than names. Use this whenever a new skill is added to the library.
---

# finder-hit-rate-check

1. Write three ways Max might ask for the job in plain words.
2. Run `python brain/ask.py` with each and see the ranked output.
3. Count whether the skill is in the top eight.
4. If not, report which words the description lacks, and do not rewrite descriptions unasked.

Parents: minimal-genome (needs served by skills) x library-vitals (library level counts) x STEERING

Status: Method only: not yet tested on this project.

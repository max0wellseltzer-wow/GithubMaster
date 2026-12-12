---
name: finder-exam
description: Score a search or routing tool (the skill finder, brain/ask.py, any retrieval) on real pairs of what was asked and what was then used, before and after a change. Use before changing how anything is found or ranked, or when a new ranking merely looks better on examples.
---

# finder-exam

On 2026-11-01 this rejected a rewrite that looked better: BM25 alone took top-8 from 6 to 4 of 22 on later sessions.

1. Mine pairs: Max's prompt, then the skill or file used next. **Keep pairs in the session scratchpad, never in the repo**, because
   they are his words. Commit totals only.
2. Score old and new on earlier sessions, choose, then score once on later ones. Keep sessions whole across the split.
3. Report with and without the most common target. Usage weighting looked like 14 to 24 of 45, and it was only `skill-maestro`.

Scripts to copy: `brain/library/skill-finder-exam/eval_finder.py`, `eval_finder2.py`. A pair is a proxy: the thing used next
was not always the best thing.

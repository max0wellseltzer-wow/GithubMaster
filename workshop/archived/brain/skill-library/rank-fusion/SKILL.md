---
name: rank-fusion
description: Combine two different search rankings by their ranks rather than their scores. Use when two imperfect finders each miss different things and their scores aren't comparable.
---

# rank-fusion

1. Score each item 1/(60 + rank) in each list and add.
2. Compare to each ranker alone on real pairs.
3. See `.claude/skills/librarian/find.py`. Not a clean test yet: those pairs had been seen.

Parents: Reciprocal rank fusion (from memory) x this session: top-8 went 14 to 18 of 45

Status: Method only: not yet tested on this project.

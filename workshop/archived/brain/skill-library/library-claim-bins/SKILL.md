---
name: library-claim-bins
description: Sorts the claims of a skill library into verified, known, failed, unverifiable and open bins with all counts. Use this whenever the library's quality is under review.
---

# library-claim-bins

1. Extract claims from SKILL.md files using only their own definitions.
2. Write CLAIMS.json for the chosen sample.
3. Run `pk.py bins CLAIMS.json`.
4. Report all five counts and the missing-pieces list, beside the sample size.

Parents: foreign-skill-compare (grade covered, partial, missing) x skill-graph (what leans on what) x TRIAGE

Status: Method using protocol-kit's commands; not yet tested on this project.

---
name: grade-inheritance-chain
description: Walks a chain of notes that cite each other and assigns each the grade of its weakest input. Use this whenever a brain note builds on other notes and Max wants its honest grade.
---

# grade-inheritance-chain

1. Pick a note in brain/ideas and list the notes it cites, recursively, by grep for filenames.
2. Record each note's own grade S0 to S3, OPEN or NULL in a CLAIMS.json with deps.
3. Run pk.py grade and read the effective grades.
4. Report every note whose stated grade is stronger than its inherited one.

Parents: source-labels (origin tag per claim) x epiphany-log (before and after verdicts) x GRADES inherit weakest input

Status: Method using protocol-kit's commands; not yet tested on this project.

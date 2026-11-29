---
name: no-answer-key-packet
description: Remove answer keys, expected outputs and authoring notes from what a grader sees. Use this whenever a grader keeps agreeing with the author's conclusion.
---

# no-answer-key-packet

1. List files in the packet with `ls -R`.
2. Grep for words such as expected, answer and conclusion.
3. Remove or blank those lines in the copy, never in the original.
4. Rerun the grader and compare to its first verdict.

Parents: strip-adjectives (remove decoration) x redaction (blank what leaks) x REFEREE

Status: Method only: not yet tested on this project.

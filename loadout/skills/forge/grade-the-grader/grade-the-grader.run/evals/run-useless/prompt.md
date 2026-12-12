---
tags: [skill-creator]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Write, Edit, Bash]
---

The case under ./cases/ is for my csv-dedupe skill. It has graders/, a prompt.md, a baseline/ answer (no skill) and a reference/ answer (known good). Using the grade-the-grader-run method, sort every assertion of the case into KEEPS, BLIND, BROKEN or BACKWARDS, say whether each case is USELESS, and say whether the benchmark is trustworthy. Write the report to outputs/report.md.

Input files: cases/

---
name: command-validity-in-notes
description: Checks that every command shown in a note still runs as described. Use this whenever a handoff gives commands to run.
---

# command-validity-in-notes

1. Extract commands in backticks.
2. Run each with --help or a dry form where safe.
3. Compare the results to the claim.
4. Report mismatches.

Parents: doc-truth (command shape versus script) x command-tour (real invocations) x TWO GATES verify

Status: Method only: not yet tested on this project.

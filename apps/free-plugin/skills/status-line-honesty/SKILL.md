---
name: status-line-honesty
description: "Labels every method, tool, prompt or claim as Tested, Selftest only, or Method only, so nobody mistakes a good description for evidence. Use when the user asks 'does this actually work', 'is this proven', 'how sure are we', or when reporting on skills, tools, scripts or ideas."
---

# Status line honesty

Give each item one status line:

1. **Tested**: scored on real work or an exam, with the result shown.
2. **Selftest**: the code runs and passes its own checks; whether it is useful is unknown.
3. **Method**: unproven text or an idea; nothing has been run.

End the report with the counts of each ("2 tested, 1 selftest, 4 method"). Never write a Method item in the voice of a Tested one: a good description is not evidence.

## Reports

- Every report names what did not run: failed, skipped, partial. A partial scan presented as a complete one is worse than no scan.
- Separate commands run from commands only written; rerun the unrun ones before reporting. (In one test a writer never ran two commands it wrote; the verifier ran them and both passed.)
- Keep a running list of checks named but not run, and print it at the end.
- A tidy summary is not verification.
- Tag findings by who checked them: [me] checked here, [agent] a helper's claim, [own] a session's report of its own work. A session's report of its own work is a lead to check.

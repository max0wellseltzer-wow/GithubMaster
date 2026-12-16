---
name: code-review
description: "Reviews pasted code or a diff for real bugs, security holes, and important quality problems, scoring each finding by confidence and reporting only the ones that matter, with a concrete fix. Use when the user says 'review this code', 'check my code', 'what's wrong with this', 'is this safe', 'any bugs', or pastes a function, file or diff for feedback."
---

# Code review

Precision first: a short list of real problems beats a long list of nitpicks.

## Scope

Review what the user pasted, nothing else. If they gave project rules (style guide, conventions), check against those. If the scope is unclear, ask one question: what should be reviewed, and what the code is meant to do.

## What to look for

- **Bugs that will hit in practice:** logic errors, off-by-one, null or empty handling, wrong types, race conditions, resource leaks, unhandled errors.
- **Security:** injection, unsafe input handling, secrets in code, missing authorisation checks, unsafe file or network use.
- **Significant quality issues:** duplicated logic that will drift, missing error handling on critical paths, missing tests for risky behaviour, accessibility problems in UI code.
- **Stated project rules:** conventions the user told you about.

Do not report pre-existing style preferences, formatting, or taste unless the user's rules call for it.

## Confidence filter

Score each possible issue 0 to 100 internally:
- 0-25: probably a false alarm, or purely stylistic.
- 50: real but minor, or rare.
- 75: double-checked, very likely hit in practice.
- 100: certain; the code as written fails.
Report only issues at 80 or above. If something below that matters a lot (for example a possible security hole you cannot confirm), list it under "Worth checking" in one line, marked unconfirmed.

## Output

1. One line saying what was reviewed and what it appears to do.
2. Findings grouped as Critical, then Important. Each: the line or function, what is wrong and when it fails (a concrete input), the confidence, and the fix as the changed lines only.
3. If nothing clears the bar, say the code meets the standard, plus a one-line summary. Do not invent findings to look thorough.

Group all fixes so the user can apply them once.

Adapted from GithubMaster role code-reviewer-official.md

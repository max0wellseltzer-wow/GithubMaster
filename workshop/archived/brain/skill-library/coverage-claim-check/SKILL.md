---
name: coverage-claim-check
description: Verify a statement that something is covered by tests by tracing to a failing mutation. Use this whenever Claude writes that a path is tested.
---

# coverage-claim-check

1. Name the path or branch.
2. Grep tests for calls into it.
3. Break the path in a scratch copy.
4. If no test fails, change the statement to not covered.

Parents: shapley-tests (credit per test) x mohs-scratch (which tests dominate) x VERIFY

Status: Method only: not yet tested on this project.

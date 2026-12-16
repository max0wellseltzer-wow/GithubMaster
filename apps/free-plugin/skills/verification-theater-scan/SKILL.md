---
name: verification-theater-scan
description: "Finds checks that look rigorous but cannot fail, in a test script, verification script or write-up that says 'verified'. Use when the user pastes tests or a script and asks 'are these tests any good', 'does this really verify it', 'review my tests', or when a document says verified and shows a script."
---

# Verification theater scan

A check that cannot fail proves nothing.

1. Go through the pasted script or write-up and mark each assertion or check.
2. For each, ask: if the claim were false, would this fail? Change the claim slightly in your head (or run the changed version in the code sandbox if it is runnable) and see whether the check still passes.
3. List the assertions that would still pass: always-true conditions, asserts on a value the code just set, comparisons of a thing with itself, catch-all exception handlers, tests with no assertion, mocks that return the expected answer.
4. Report them as theater, and name every claim that depended on them as unverified.

Output:

```
CHECKS: n total, k can fail, t theater
THEATER: <check> - why it cannot fail
UNVERIFIED CLAIMS: <claim> - rested on the theater check above
FIX: the smallest change that makes each one able to fail
```

---
name: test-flake-quarantine
description: Finds order dependent tests in a trading project suite. Use this whenever a tests.json test passes alone and fails in the suite.
---

# test-flake-quarantine

1. Run each test alone in `tv-tests` or the project named.
2. Shuffle the suite order seeded.
3. Classify STABLE, VICTIM or other.
4. Quote only the narrowest failing test.

Parents: riffle-order (shuffle and classify) x blame-failure-by-branch (isolate failing refs) x VERIFY

Status: Method only: not yet tested on this project.

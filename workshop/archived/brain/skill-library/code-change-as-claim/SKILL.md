---
name: code-change-as-claim
description: State a code change as a claim with a grade, a cheapest falsifier and a second route before it is committed. Use this whenever Claude says a fix, refactor or speedup works.
---

# code-change-as-claim

1. Write the claim in one sentence, such as `function f no longer returns NaN on empty input`.
2. Name the cheapest test that would fail if it is false and run it.
3. Name a second route, such as a manual call or a different test, and run that too.
4. Commit only after both ran, and put the claim in the message.

Parents: land-a-change (the commit ritual) x rootmend (reproduce and narrow) x VERIFY

Status: Method only: not yet tested on this project.

---
name: second-route-for-fix
description: Confirm a fix by a route that shares no code with the original test. Use this whenever the only evidence of a fix is the test written alongside it.
---

# second-route-for-fix

1. Name the code the original test uses.
2. Choose a route that avoids it, such as a hand computation, a different library or the raw data.
3. Run both and print the values side by side.
4. Record the difference as the residual in the commit message.

Parents: test-expectation-oracle (independent expected value) x fugue-verifier (two checks compared) x VERIFY

Status: Method only: not yet tested on this project.

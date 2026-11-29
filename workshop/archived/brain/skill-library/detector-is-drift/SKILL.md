---
name: detector-is-drift
description: Checks that a memory tool built to catch drift has not itself become the session's main work. Use this whenever a session adds tooling around notes, indexes or ledgers.
---

# detector-is-drift

1. Read the session anchor from the handoff or pk.py ledger output.
2. Count turns spent on the tool versus the anchored object.
3. Run one real invocation of the tool on real brain files.
4. If the tool time exceeds the object time, report it and ask Max whether to continue.

Parents: command-tour (real invocations on real data) x legacy-view (artifacts and debts left behind) x DRIFT detector must not become the drift

Status: Method using protocol-kit's commands; not yet tested on this project.

---
name: unrun-decider-debt
description: Keep a list of deciders named in a session but never run, and show it at the end. Use this whenever a reply says a check would settle something.
---

# unrun-decider-debt

1. During the session, append each named decider to a scratch file with the claim it would settle.
2. Before the final reply, run the cheapest ones that cost under a minute.
3. Mark the rest as UNRUN debt with their cost.
4. Present debt in the reply as a short list, and downgrade dependent claims to S2.

Parents: leitner-recheck (claim paired with a command) x pen-run (one command, exit code recorded) x HONESTY

Status: Method only: not yet tested on this project.

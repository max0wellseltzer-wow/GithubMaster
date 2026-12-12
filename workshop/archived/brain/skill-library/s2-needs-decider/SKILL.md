---
name: s2-needs-decider
description: Checks that every S2 pattern about a market names a cheap decider and that the decider has been run. Use this whenever a note says a pattern is probably real.
---

# s2-needs-decider

1. List S2 claims in CLAIMS.json with decider and decider_cost.
2. Run `python ../protocol-kit/scripts/pk.py order CLAIMS.json` and read the cheapest decider first.
3. Run it and record the result next to the claim.
4. Mark unrun deciders as debt in the reply.

Parents: falsifier-view (what observation refutes) x sprt-sequential (stop when evidence is enough) x GRADES, HONESTY

Status: Method using protocol-kit's commands; not yet tested on this project.

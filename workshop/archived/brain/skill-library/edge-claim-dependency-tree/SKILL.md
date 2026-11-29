---
name: edge-claim-dependency-tree
description: Draws the dependency tree among the claims of a trading study. Use this whenever a headline edge depends on earlier measurements.
---

# edge-claim-dependency-tree

1. List claims and which claims each uses.
2. Mark foundations (data, costs, definitions).
3. Run `pk.py order CLAIMS.json`.
4. Verify foundations first; the headline stays last and inherits whatever fails.

Parents: playbook-from-results (ranked plays) x pure-mathematician (definitions to lemmas) x TRIAGE

Status: Method using protocol-kit's commands; not yet tested on this project.

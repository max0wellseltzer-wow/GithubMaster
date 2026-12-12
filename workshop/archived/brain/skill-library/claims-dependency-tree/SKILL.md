---
name: claims-dependency-tree
description: Build the dependency tree of a paper's claims and find which foundation claims everything rests on. Use this whenever a corpus file makes many linked claims.
---

# claims-dependency-tree

1. List the claims with ids and mark for each the earlier claims it cites or uses.
2. Write them into CLAIMS.json with a deps field.
3. Run `python ../protocol-kit/scripts/pk.py order CLAIMS.json` and `pk.py spof CLAIMS.json`.
4. Report the shared assumptions and which claim to test first.

Parents: upstream-view (trace what feeds each step) x kruskal-count (single-successor chains and merges) x TRIAGE dependency tree

Status: Method using protocol-kit's commands; not yet tested on this project.

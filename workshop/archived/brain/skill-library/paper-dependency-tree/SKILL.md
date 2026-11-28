---
name: paper-dependency-tree
description: Build a dependency tree of a paper's claims so foundations are tested first. Use this whenever a paper's headline result sits on earlier lemmas.
---

# paper-dependency-tree

1. List claims and mark which use which.
2. Write deps in CLAIMS.json.
3. Run `pk.py order CLAIMS.json`.
4. Test the first claim in the order, and if it fails, mark dependents as inheriting the failure.

Parents: keystone-find (load-bearing nodes) x metamorphose (stages with fixed identity) x TRIAGE

Status: Method using protocol-kit's commands; not yet tested on this project.

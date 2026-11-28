---
name: library-dependency-tree
description: Draws what depends on a skill so removing it is judged by its leaves. Use this whenever a skill is proposed for folding or removal.
---

# library-dependency-tree

1. Grep the skills folder for the skill's name to list dependents.
2. Snapshot the finder's answers on a probe set.
3. Print the tree and the leaf count.
4. If any skill depends on it, fold into a host and rerun the snapshot.

Parents: skill-retire (fold into a host, archive) x skill-move-parity (snapshot the answers before changes) x TRIAGE

Status: Method only: not yet tested on this project.

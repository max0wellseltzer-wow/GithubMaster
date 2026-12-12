---
name: speciation
description: Measure how reproductively isolated two branches or refs have become - commits ahead and behind since the merge-base, days diverged, files touched on both sides, an in-memory trial merge (git merge-tree --write-tree, else the legacy 3-arg form) with its conflict list, and an isolation trend sampled along each side's history - then give a verdict of INTERFERTILE (clean merge), HYBRID ZONE (a few conflicts) or ISOLATED (many conflicts, long divergence or no common ancestor). Use this whenever Max asks whether a branch can still be merged, how far a session branch, cloud branch or fork has drifted, whether to merge now or rebase, or which parked branches are already beyond saving. Pairs with chain-fork-guard, merge-cloud-branch, land-a-change, tree-status, linkage-map and diff-patch.
---

# speciation

Seed: Max, 10-13, *"Model these skills from both the flora and the fauna and all the kingdoms besides and inbetween … stretch the definitions of reproduce …"* (the kingdom-sweep lineage wave). The real concept is speciation through reproductive isolation. Under Mayr's biological species concept (1942), populations belong to one species while they can still interbreed. As they diverge they build up Dobzhansky-Muller incompatibilities, and in hybrid zones some crosses succeed while others fail. Two branches work the same way: they split at a merge-base, and they stay one codebase while they still merge cleanly. Conflicts are the incompatibilities.

## The tool (ships with this skill)

`speciation.py` - pure stdlib, imports the git plumbing from `ship-of-theseus/theseus.py`, selftest 13/13:

```
python speciation.py REPO REF_A REF_B [--samples 4] [--hybrid-max 3] [--isolated-days 365] [--legacy]
python speciation.py --selftest
from speciation import diverge, conflicts, classify
r = diverge(repo, "main", "wip/x")   # ahead, behind, days, both_files, conflicts, trend, verdict, why
```

The trial merge writes nothing: no ref, index or working-tree change. The modern form only creates loose tree objects, which git gc removes later. The trend compares the points sampled at fraction k/samples of each side's first-parent history. A rising conflict count means the branches are moving apart, and a flat count means the conflict is a single old clash.

## Uses and limits

- Use it to triage parked branches, to decide between merging now and rebasing, to see how far a cloud branch has drifted from main before running merge-cloud-branch, and to check that a long fork can still merge.
- Conflicts are counted per file and textually. A clean merge can still break the build (a semantic conflict), so INTERFERTILE means "git can merge it", not "it works". Run the tests after landing.
- The thresholds (`--hybrid-max`, `--isolated-days`) are judgement calls. Pass your own, and note that age alone makes a branch ISOLATED.
- Branches with no merge-base (unrelated histories) are ISOLATED by definition.
- Each sample costs one merge-tree spawn (about 0.35 s here). The legacy 3-arg parser is a fallback for git versions older than 2.38 and its output is less precise.

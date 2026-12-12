---
name: linkage-map
description: Mine git history for logical coupling - pairs of files that change in the same commits - and report support (co-change count), confidence P(B changes given A changes) in both directions, the top couplings and the coupling clusters (union-find over strong pairs), skipping merges and bulk commits. Use this whenever Max asks which files secretly depend on each other, what else usually has to change when he edits X, where the hidden coupling or change hotspots are, or wants a map of which modules move together before a refactor or split. Pairs with speciation, ship-of-theseus, tree-status, land-a-change, union-find and diff-patch.
---

# linkage-map

Seed: Max, 10-13, *"Model these skills from both the flora and the fauna and all the kingdoms besides and inbetween …"* (the kingdom-sweep wave that read git history as lineages). The real concept is genetic linkage: genes that sit close together on a chromosome are inherited together more often than chance allows, and recombination frequency gives you the map. The software version is logical (change) coupling. Gall, Hajek & Jazayeri (1998, ICSM) used it to find modules that change together in release history, and D'Ambros, Lanza & Robbes (2009, WCRE) linked change coupling to defects. Here support is n(A and B in one commit) and confidence(A->B) is n(A,B)/n(A).

## The tool (ships with this skill)

`linkage.py` - pure stdlib, imports the git plumbing from `ship-of-theseus/theseus.py`, selftest 11/11:

```
python linkage.py REPO [--since 2026-01-01] [--rev HEAD] [--max-files 30] [--min-support 2] [--min-conf 0.5]
                       [--top 10] [--path SUBDIR ...]
python linkage.py --selftest
from linkage import couplings, clusters
res = couplings(repo, max_files=30)          # pairs: (a, b, support, conf_a_to_b, conf_b_to_a), strongest first
clusters(res["pairs"], min_support=2, min_conf=0.5)
```

## Uses and limits

- Use it before a refactor (which files have to move together), when choosing a split into submodules, and to explain why touching one file "always" breaks another. A high-confidence pair with no import between the two files is the interesting case.
- The known limitation is commit granularity. The unit of co-change is the commit, so habits like squash merges, "WIP" mega-commits and one-file-per-commit sessions inflate or hide coupling. Bulk commits (more than `--max-files`) are skipped and counted, and merges are excluded.
- Renames are turned off (`--no-renames`), so a renamed file shows up as two files with split history.
- Confidence from a small n(A) is noisy (2/2 = 1.0). Read confidence together with support, and raise `--min-support` on big repos.
- Coupling is co-occurrence, not causation. Two files that are always edited by the same nightly job will look linked.

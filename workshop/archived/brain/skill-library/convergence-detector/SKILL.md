---
name: convergence-detector
description: Find functions in different skills that independently converged on the same code - normalise each function's AST (docstring, annotations and its own name dropped, arguments and locals renamed to positional placeholders, constants and outside names kept), hash for exact twins and shingle for near twins, report cross-skill pairs above a similarity threshold and group them into families, each a candidate for one shared module. Use this whenever Max asks where code is duplicated across skills, before a dedupe or merge pass, after a skill wave, or when two tools seem to carry the same helper. Pairs with exaptation-finder, skill-graph, collision-registry, skill-finder, mutation-audit and route-audit.
---

# convergence-detector

Born from Max's nature prompts. The seed is **convergent evolution**: birds, bats and insects each evolved wings, and the eye evolved more than 40 times, because the problem demands the design. In a skill library that means duplicated code under different names, where two tools each wrote their own `_lcg`, `_rmtree` or incomplete-beta continued fraction. matrix-lite and nelder-mead were split out after duplicates like these were found by hand. This tool finds them mechanically.

## The tool (ships with this skill)

`convergence.py` - pure stdlib + exaptation-finder's index, selftest 10/10 (synthetic library, about 3 s):

```
python convergence.py --threshold 0.7            # whole library: families, then near twins
python convergence.py --root DIR --threshold 0.6 --top 30 --min 4
from convergence import normalise, body_hash, fingerprint, convergent_pairs, families
```

- `normalise(fn)` produces the canonical text of a FunctionDef. Two functions that differ only in names, docstrings, annotations or formatting give the same string. A changed constant or operator gives a different string. `fingerprint(fn)` returns `(hash, shingles, size)` from a single normalisation, and skill-finder's salvage reuses it.
- `convergent_pairs(root, threshold, min_statements=4)` indexes private helpers too (convergence hides in `_helpers`). It skips `main`, `_selftest` and functions under 4 statements, and finds candidates through an inverted index on 4-gram shingles, so it never compares all pairs. It reports only pairs from different skills, with `sim` (Jaccard) and `exact` (same hash).
- `families(pairs, min_sim=0.9)` groups pairs with union-find into one shared-module candidate each, ranked by skills times statements.

Real run (2026-10-15, about 15 s): 29 cross-skill pairs at sim >= 0.6, 20 of them exact. The top five findings:

1. `_betacf` in heritability and mda-importance: 23 statements, sim 0.97. Their `betainc` / `_ibeta` wrappers are 0.72 alike. This is the biggest shared-module candidate.
2. `_rmtree`, an exact copy in 5 files across 4 skills (chain-fork-guard, decision-renumber x2, land-a-change, tree-status).
3. `_lcg`, an exact copy in two families of 4 skills (calibration-check / caustics / sandpile / phase-lock, and changepoint / erosion / matched-filter / resonance), plus hurst / kalman-filter at 0.93.
4. `_load`, exact between monte-carlo-paths and vol-targeting. Their `_check` / `_check_returns` are 0.73 alike.
5. `_und`, exact between cascade and keystone-find.

Checks against known history: the 10-15 Nelder-Mead dedupe holds, since garch-vol and hawkes now keep only thin wrappers and no Nelder-Mead pair appears. `sharpe-diff.sharpe` and `signal-fusion.sharpe` score 0.03, so they stay apart as the different definitions they are.

## Uses and limits

- Read each family before merging it. An exact twin of a 5-line seeded RNG may be cheaper to keep than a new import edge. A 23-statement numerical routine is worth one shared home. Before moving it, run `exaptation.py --impact` on the function to see the blast radius.
- Normalisation renames only names the function binds itself. Two copies that call differently named helpers will not match exactly; they show up as near twins.
- The threshold is a dial. 0.9 and above means the same code. 0.6 to 0.9 means the same idea with edits. Below 0.6 there is mostly shared boilerplate.
- Same-skill duplicates are ignored on purpose (a skill can choose to repeat itself). Use `--root` on a single skill folder's parent to look inside one.

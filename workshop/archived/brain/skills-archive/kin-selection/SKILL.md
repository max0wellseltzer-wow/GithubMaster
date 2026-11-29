---
name: kin-selection
description: Rank Python modules for improvement effort by Hamilton's rule rB > C - B = how many local modules depend on it directly or transitively (who benefits from a fix), r = Jaccard relatedness of the imports and called names two modules carry (a fix in one usually ports to its kin), C = non-comment lines / 100 - inclusive benefit W = B + sum of r*B over close kin (r >= 0.25), label INVEST when W > C, with the closest kin named. Read-only AST scan. Use this whenever Max asks which module to harden, test or refactor first, where a bug fix pays off most, which file everything leans on, or how to spend a limited review budget across a codebase or the skill library. Pairs with keystone-find, scorched-earth, topo-sort and blast-radius-mutation.
---

# kin-selection

Catalogue name: `kin-selection` (#163, from nature/candidates.json: "Hamilton's rule rB > C").

## The problem

CATALOG_JUDGED.md row 163 (2026-10-16) is UNBUILT: "prioritize effort with Hamilton's rule over code relatedness". Review and test effort is usually spent on whatever was touched last. The real run on 2026-10-16 over C:\Users\Max\.claude\skills (587 skill folders) shows how lopsided the dependency web is. `pov-core.pov_core` has **189 transitive dependents**, and every one of the dozens of pov lenses imports it. A bug fix there pays 189 times. Its close kin share the same patterns, so the fix ports to them too.

## Procedure

1. Run the tool on the project root. It walks *.py and skips __pycache__, .venv and .git.
2. Read the table top-down. The `net` column is W - C. INVEST rows are the cheapest effort with the widest benefit.
3. For a chosen module, `--focus NAME` shows its kin. Port the fix or test to kin with r >= 0.5.
4. Before refactoring a high-B module, run blast-radius-mutation or plant-the-bug on it. High B means a bug there spreads widely.

## Tool

```
python kin_selection.py ROOT [--top 20] [--focus MODULE] [--r-min 0.25] [--cost-per 100] [--json]
python kin_selection.py --selftest
```
Output row: `pov-core.pov_core  189  215.992  3.06  212.932  INVEST  code-kaleidoscope.constsync r=0.42, ...`

Selftest: 7 checks (3 transitive dependents of core, 1 for a, a and b are close kin, a big isolated module is DEFER, core ranks first, kin benefit, a syntax error does not crash). **Planted 1, caught 1.** Turning the transitive walk into direct-only failed the "3 transitive dependents" check.

## Limits

Import resolution is by name: a full dotted name or a matching last component. Two unrelated modules that share a last name (for example `scripts.check`) can be linked by mistake. Relatedness is lexical, not semantic. Dynamic imports are invisible.

Pairs with keystone-find, scorched-earth (rebuild order), topo-sort and blast-radius-mutation.

## Provenance

`skill-foundry dry run 2026-10-16: kin-selection: PASSES ALL GATES`. Finder top hit: rank-stats, norm 0.11.

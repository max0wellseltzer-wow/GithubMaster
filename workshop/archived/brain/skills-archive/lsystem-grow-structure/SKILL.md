---
name: lsystem-grow-structure
description: Grow a folder-scaffold PLAN from a tiny L-system rewrite rule (axiom plus productions over one-letter symbols, brackets for branches, a names map turning symbols into folder and file names) - expands N generations, prints every path with duplicate siblings numbered, refuses a runaway rule before expanding it (--max-nodes), and audits growth - symbol counts per generation from the string against the production-matrix prediction (MATCH or MISMATCH) and the growth rate per generation (spectral radius by power iteration, e.g. the golden ratio for A=AB, B=A). Creates nothing. Use this whenever Max wants a repeatable project or experiment skeleton grown from a rule, asks how fast a recursive structure (lanes x variants x horizons) will blow up, or wants to see the scaffold a rule implies before any folder exists. Pairs with topo-sort, seed-crystal-playbook and fermi-estimate.
---

# lsystem-grow-structure

Catalogue name: `lsystem-grow-structure` (#96; #92 in the 2026-10-13 doc, "a fern from an axiom").

## The problem

CATALOG_JUDGED.md row 96 (2026-10-16) is UNBUILT. In this workspace recursive structures grow by multiplication: lanes x variants x horizons x universes, and skill families x lenses. They are usually discovered only when the folder count explodes. A rewrite rule states the structure in one line. The production matrix predicts its size per generation before anything is built, and the plan prints the exact paths, so a reviewer sees the scaffold first.

## Procedure

1. Write the rule. One letter per symbol; `X=...` is a production; `[ ... ]` is a branch. Example: `--axiom P --rule "P=P[S][T]" --rule "S=S[M]"`.
2. Name the symbols: `--names "P=proj,S=src,T=tests,M=mod.py"`.
3. Run with `--gen N` and read the growth rate. A rate above 1 means exponential growth, so cap the generations. The audit must say MATCH; a MISMATCH means a bracket or rule bug.
4. Create the folders yourself from the printed plan, if you still want them.

## Tool

```
python lsystem_grow.py --axiom P --rule "P=P[S][T]" --rule "S=S[M]" --names "P=proj,S=src,T=tests,M=mod.py" --gen 2
python lsystem_grow.py --selftest
```
Output: the paths `proj`, `proj/src`, `proj/tests`, `proj/src_2`, `proj/src_2/mod.py`, `proj/tests_2`, then `gen 2: string [1, 1, 2, 2] matrix [1, 1, 2, 2]` (symbols M P S T) and `audit MATCH; growth rate per generation 1.01`.

Selftest: 9 checks (gen-1 tree, sibling suffixes, nested path, MATCH, Fibonacci growth of 1.618, 144 nodes at gen 10, runaway refused, unbalanced bracket refused, linear rule rate about 1). **Planted 1, caught 1.** Transposing the production matrix failed the MATCH audit.

## Limits

Symbols are single letters. A linear rule's growth rate converges slowly (Jordan block), so the tolerance is 0.01. It produces a plan only.

Pairs with topo-sort, seed-crystal-playbook (variant families) and fermi-estimate.

## Provenance

`skill-foundry dry run 2026-10-16: lsystem-grow-structure: PASSES ALL GATES`. Finder top hit: lagrange-points, norm 0.14.

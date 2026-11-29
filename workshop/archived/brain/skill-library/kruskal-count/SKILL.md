---
name: kruskal-count
description: Analyse any map where each item names ONE next item (supersedes to successor, renamed_from to new name, a skill's first Pairs-with, a redirect or fallback chain) as the card trick's deterministic walks - find the attractor CYCLES every walk falls into (a supersede loop is a bug), SINKS, DANGLING targets that are named but not defined, each basin's size and steps to reach it, the probability two random starts end in the same place (sum of squared basin shares) and the median steps until two walks meet. Reads A -> B lines, CSV, JSON or a skill library. Use this whenever Max asks where a chain of supersessions, renames or redirects ends, whether a rule chain loops, which skill the library's pairing graph funnels everyone into, or why following links always lands on the same page. Pairs with topo-sort, ouroboros, skill-graph and decision-renumber.
---

# kruskal-count

OUT THERE extra (card magic).

## The pitch [IMAGINED]

In the Kruskal count, a spectator secretly picks a starting card and follows a "count forward by the card's value" rule through the deck. The magician starts somewhere else and follows the same rule, and both land on the same final card with high probability, because deterministic walks coalesce. Any "points to exactly one next" structure in this workspace is such a deck.

## The mechanism [REAL]

A functional graph (out-degree at most 1). The tool walks it with memoised path-following and labels every node with its end (CYCLE, SINK or DANGLING) and its steps to get there. Coalescence probability is sum over ends of (basin / n)^2, and meeting steps come from sampled pairs. A real run on 2026-10-16 over C:\Users\Max\.claude\skills used each SKILL.md's first "Pairs with" name. It found **587 skills draining into 118 ends**:

- signal-nulls is the biggest sink, with 79 skills reaching it in up to 9 hops.
- **7+ two-skill CYCLES** were found, for example finish-everything -> literal-execution and drawdown-stats -> kelly-sizing.
- 1 DANGLING target: `research-integrity`, a plugin skill with no folder.
- P(two random skills end together) = 0.041.

This is the skill-routing shape that pollinator-routing and skill-graph do not compute.

Closest live skills and why they differ: topo-sort and ouroboros find cycles in a general dependency graph (many edges per node). Neither computes basins, tail lengths or coalescence of single-successor walks. skill-graph draws all links. metaphor.py: BUILD (no skill covers 50% of "functional graph attractor basins coalescence").

## Procedure

1. Build the map: `D72 -> D158` lines from DECISIONS supersessions, a renamed_from list, or `--skills ROOT`.
2. Run the tool. Fix every CYCLE among supersessions, since a rule cannot supersede itself. Resolve DANGLING targets.
3. For pairing graphs, a huge basin means one skill is everyone's first suggestion. Decide whether that is right.

## Tool

```
python kruskal_count.py MAP.txt [--top 15] [--json]
python kruskal_count.py --skills C:\Users\Max\.claude\skills
python kruskal_count.py --selftest
```
Output: `587 items; 118 ends; P(two random starts end together) = 0.041; median steps to meet 3.0`, then `basin 79  SINK signal-nulls  mean 3.46 max 9 (from options-iv)`.

Selftest: 8 checks (sink basin and steps, a supersede loop found as a CYCLE with its tail, DANGLING, the coalescence formula, a long chain coalesces to 1, chain walks meet, arrow/comma/bare parse, skills mode). **Planted 1, caught 1.** Using basin share to the power 1 instead of 2 failed the coalescence check.

Pairs with topo-sort, ouroboros, skill-graph and decision-renumber.

## Provenance

`skill-foundry dry run 2026-10-16: kruskal-count: PASSES ALL GATES`. Finder top hit: lagrange-points, norm 0.19.

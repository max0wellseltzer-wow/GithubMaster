---
name: minimal-genome
description: Compute the smallest set of skills that still serves every need asked of the library - needs default to each skill's own body pitch (as route-audit builds it) or a provided list, each need is served by its top-k skill-finder hits or a provided map, greedy set cover picks a small covering subset, and it lists the skills no need selects and the needs no skill serves, with cover size vs library size. Never deletes anything. Use this whenever Max asks how small the library could be, which skills are redundant or never picked, what a cull or merge wave should target, or whether a set of tasks is covered by the skills we have. Pairs with route-audit, skill-finder, skill-finder, skill-graph, collision-registry and convergence-detector.
---

# minimal-genome

Born from Max's nature prompts. The seed is the **minimal genome**: Mycoplasma genitalium lives on about 480 genes, and the synthetic cell JCVI-syn3.0 was pared to 473, the smallest set that still keeps it alive. Here the question is "what is the smallest library that still does everything we ask?" It is answered as a set cover. Every need must be served by at least one chosen skill, using as few skills as possible.

## The tool (ships with this skill)

`minimal_genome.py` - pure stdlib + skill-finder and route-audit, selftest 9/9 (synthetic library, about 1 s):

```
python minimal_genome.py --k 3                    # self-pitch needs over ~/.claude/skills (no args = selftest)
python minimal_genome.py --needs needs.txt --k 2  # one plain-language need per line
python minimal_genome.py --serves serves.json     # {need: [skills]} instead of searching
from minimal_genome import greedy_cover, minimal_genome, self_needs
```

- `greedy_cover({need: set(skills)})` repeatedly picks the skill that serves the most still-uncovered needs, breaking ties by name. This is the classic ln(n)+1 approximation of the NP-hard optimum. A need that nobody serves is reported, not looped on.
- `minimal_genome(root, needs=None, k=3, serves=None)` returns the cover in pick order with the gain of each pick, the unselected skills, the uncoverable needs, and the library and cover sizes.

Real run (2026-10-15, 254 skills, needs = each skill's own pitch):

- k = 3: **63 of 254 skills** serve all 253 pitches. The widest servers are restriction-matrix, self-attacking-referee and windows-port-audit (12 pitches each), then kingdom-sweep and speed-proof (10).
- k = 1: 210 skills.
- 19 skills are never in any pitch's top 3, not even their own: api-probe, data-hygiene, escape-proof, feed-harvest, feed-poller-add, forward-pipeline, guard-respect, promise-ledger, library-vitals, long-job, matrix-lite, measure-first, merge-cloud-branch, read-as-spec, second-source, session-ledger, test-a-condition, tree-status and weak-assert-scan. The router cannot reach them by their own words, so their descriptions need sharpening before anything else.

## Uses and limits

- A small cover does NOT mean the other skills are redundant. Self-pitches are one need each, and a broad, wordy skill wins many top-3 slots by vocabulary alone. Read "covered by X" as "X's description overlaps this need". Check with route-audit and convergence-detector before merging anything.
- The result depends on k and on the need list. For a real culling question, write the needs Max actually asks (`--needs`) and use k = 1 or 2.
- Greedy is not optimal. It can be up to about ln(n) times larger than the true minimum, but it is deterministic and explainable pick by pick.
- It reports only. Removing or merging skills is a separate, deliberate step (skill-finder keeps what is archived).

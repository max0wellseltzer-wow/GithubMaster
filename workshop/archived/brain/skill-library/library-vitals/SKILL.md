---
name: library-vitals
description: Use this whenever Max asks how the skill library is doing overall, wants a library health check or dashboard, or wants to see a merge or skill wave's effect - one call reports skill count, tool-backed share, FAIL/WARN (skill-health), routing top-1/top-3 (route-audit), births/deaths vs an optional previous snapshot (wave-yield), orphans and dangling refs (skill-graph), an autopoiesis share (how many maintenance jobs a library skill performs), and optionally a mutation kill rate, each with a plain verdict healthy / watch / act; maturity() grades each skill EXPERIMENTAL / TESTED / PROVEN / CUTTING-EDGE from evidence. Pairs with skill-health, route-audit, wave-yield and skill-graph.
---

# library-vitals

Each library tool answers one question. This puts their answers side by side, so "is the library OK?" takes one command, and every number comes with a verdict instead of a raw figure to interpret.

## The tool (ships with this skill)

`vitals.py` - pure stdlib + sibling imports (skill-health, route-audit, wave-yield, skill-graph; mutation-audit only on request), selftest 11/11:

```
python vitals.py live                                       # ~/.claude/skills; exit 1 if any sign says act
python vitals.py live --prev ~/.claude/skills_archive/2026-10-15_pre-merge
python vitals.py live --no-health                           # skip running every selftest (fast)
python vitals.py live --mutation skill-finder,route-audit   # also mutation-test these skills' tools (slow)
python vitals.py --selftest
```

The verdict bands are listed in the tool's docstring. Examples: tool-backed is healthy at 60% or more, route top-1 at 70% or more, orphans at 3% or fewer, dangling refs at 0, mutation kill rate at 80% or more.

## Counterweight (merged from counterweight)

With `--prev`, a **counterweight** sign reports births per prune since the previous snapshot. Up to 2 is healthy, up to 4 is watch, and above 4 means schedule a merge or prune pass. It encodes the lesson of the 10-14 nature waves: generation ran with no counterweight, and 15 duplicates piled up before the 10-15 merge caught them.

## Autopoiesis (merged from autopoiesis)

An **autopoiesis** sign measures how much of the library's own upkeep the library itself does. It is the share of maintenance jobs that have a skill folder present: health=skill-health, index=skills-index, routing=route-audit, graph=skill-graph, births=lineage-ledger, dedupe=convergence-detector, salvage=skill-finder (nucleosynthesis landed there as `--salvage`), merge evidence=wave-yield, and scaffolding=skill-foundry. The sign is healthy at 80% or more and watch at 50% or more. The note names the missing jobs. On 2026-10-15 the live library scored 89%, and the one missing job was dedupe, because convergence-detector had no SKILL.md yet.

## Maturity grades (merged from maturity-grade)

Seed: Max's "experimental and some cutting edge" crossed with "good to go on all projects". `maturity(root, only=None, mutation=None, ledger=None)` gives each skill one grade and lists the evidence behind it:

- **EXPERIMENTAL**: the skill has no selftest, or its selftest fails.
- **PROVEN**: the selftest has 6 or more PASS checks, the body pitch routes back to the skill in route-audit's top 3, SKILL.md records a real-data run ("first real run", "real-data run", "on the live library"...), a **recorded** mutation kill rate is 80% or more, and a **recorded** lineage birth is older than 3 days. Missing evidence never counts in a skill's favour: a SKILL.md describing its own real run is the skill talking about itself (peacock-tail's point), so it's necessary but not enough (tightened 2026-10-16).
- **CUTTING-EDGE**: the skill is young, has 6 or more checks and has no real run yet.
- **TESTED**: everything else.

The selftests run from a neutral working directory, as skill-health runs them. Mutation rates come only from a cached result (`{skill: rate}` or a JSON file); mutation-audit is never run here.

```
python vitals.py maturity --only skill-foundry,reading-dial      # one line per skill: grade + why
python vitals.py maturity --mutation-cache rates.json            # whole library (runs every selftest: minutes)
```

## Uses and limits

- The full run executes every skill's selftest through skill-health, which takes minutes on about 220 skills. Use `--no-health` for a quick look.
- Mutation testing never runs by default. `--mutation a,b` runs mutation-audit's `audit()` on each listed skill's top-level tools that have a selftest.
- The bands are judgement calls set on 2026-10-15. Read "watch" as "look at the note", not "broken". For detail on any sign, run the tool that owns it.

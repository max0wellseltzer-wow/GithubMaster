---
name: playbook-from-results
description: Turn a set of research findings into a ranked, fully-specified action playbook - each play carrying its edge thesis, its evidence tier, the exact data source and paid-tier/API/harvest path and cost to run it, concrete numbered steps, the falsification that would kill it, and a dependency/build order - so results become things Max can act on, not just conclusions. Use when Max asks for "N interesting ways to use the results", a dossier, a playbook, "how/where do I get the data", "what would you do with this if you were me", or to turn findings into a prioritized action plan.
---

# playbook-from-results

A finding you cannot act on is a diary entry. A PLAY is a finding plus everything needed to run it - so the deliverable is a ranked set of plays, each specified to the same shape, not a wall of conclusions.

## Each play, same fixed spec (so they're comparable and executable)

1. **Title + edge thesis** - one sentence on why this is an edge.
2. **Evidence tier** - `EXPLORE` / `forward-scored` / `live`, and the receipt it rests on. Do NOT dress an EXPLORE lead as proven (honest-finder discipline).
3. **Data & access** - the EXACT source, the paid tier / API / endpoint, the harvest path (how to pull it - see **harvest-ceilings**), the cost ($/mo or per-call), and any terms gate (see **terms-reader**). This is the part that makes it actionable; never hand-wave it.
4. **Steps** - concrete and numbered, from zero to a decision.
5. **Falsification** - the pre-registered bar that would kill it (see **pre-register**) and the forward test that promotes it (see **forward-score**).
6. **Effort / risk / dependencies** - what it needs built first.

## Rank, then phase

- **Rank** honestly by (edge strength x tradability) / (cost + effort) - cheap high-signal plays first, not the flashiest.
- **Phase** with a dependency graph: shared infrastructure first, so later plays build on earlier ones.
- **Keep Max's two roles separate**: Claude builds the artifact and infra; Max supplies money, credentials, and the go-live decision (**paper-only** - nothing is live until he says so, with a size and loss cap).

## Deliver it as a durable artifact

A playbook is reference material someone acts on later - deliver it as a dated dossier (a file or a published artifact), not a chat message that scrolls away.

## Play template (copy per play)

```
### <n>. <Title>
Edge thesis : <one sentence>
Evidence    : EXPLORE | forward-scored | live  (receipt: <path/hash>)
Data&access : source=<...>  tier/API=<...>  harvest=<how>  cost=<$/mo or per-call>  terms=<gate?>
Steps       : 1) ... 2) ... 3) ... -> <decision>
Falsify     : pre-reg bar <...>; forward test <...>
Effort/deps : <effort>; needs <dependency> first
```

## Worked example (this workspace, 2026-10-13)

From the session's lane verdicts (prediction markets calibrated/no-bias, reversion cost-killed, crypto trend replicates) came the "Fifty Plays" playbook and a 50-spec deep dossier - full build specs, a dependency graph, and a phased build order - each play naming its data source, paid tier, harvest path, and falsification. Pairs with **pre-register**, **forward-score**, **harvest-ceilings**, **terms-reader**, **paper-only**, **handoff-pack**.

## The tool (ships with this skill)

```
from play_spec import validate, rank
validate(play)    # -> {valid, missing, problems}
rank(plays)       # valid plays, best (edge x tradability)/(cost + effort) first
python play_spec.py --selftest   # 6/6
```
`play_spec.py` checks each play carries all six parts, rejects unknown evidence tiers, flags an EXPLORE play described as "proven", and ranks the valid ones.

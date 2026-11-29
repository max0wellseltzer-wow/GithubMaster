---
name: triage
description: Under limited capacity, treat the highest-priority discrete cases first and defer the rest - an explicit priority order with a hard capacity cutoff, not first-come-first-served. Use this whenever Max must prioritize more work/tickets/alerts/patients than capacity allows, rank by severity or urgency and cut at a limit, decide what to handle now vs defer, or asks "what do we deal with first when we can't do it all?" - and to ROUTE an artifact to the destination(s) where it fits (which env/dir/queue/channel/owner; score sites by suitability, send to the best or top N, hold it when nothing is suitable; "where should this land?"). Pairs with capillary, quorum-sense, playbook-from-results and egg-lay.
---

# triage

When casualties outnumber hands you don't go first-come-first-served - you rank by urgency and treat the most critical you can, accepting that some must wait. It's the honest response to scarce capacity: an explicit priority order and a hard cutoff. This ranks discrete cases by a score and allocates capacity to the top ones, reporting plainly who is treated and who is deferred.

## The tool (ships with this skill)

`triage.py` - pure stdlib, deterministic, selftest 6/6:

```
from triage import triage
triage(cases, capacity=2, score=lambda c: c["severity"] * c["urgency"])
# -> {treated: [indices], deferred: [indices], n_treated, n_deferred}
python triage.py --selftest
```

- Cases are ranked by `score` (higher = more urgent, default `c["priority"]`); the top `capacity` are treated, the rest deferred. Zero capacity treats none; ample capacity treats all; ties are stable.

## triage vs capillary

Both ration scarce resources, differently. `triage` handles DISCRETE cases with a hard capacity cutoff - the top-priority ones are served in full and the rest get nothing now (tickets, alerts, patients, jobs). `capillary` divides a CONTINUOUS supply fairly across competing demands (everyone gets a proportional share). Use triage when units are indivisible and priority order matters; use capillary when the resource is divisible and fairness is the goal. Define `score` as severity×urgency (or your own weighting) to encode what "priority" means.

## Fit-based routing (merged from seed-disperse)

Triage ranks cases for ONE capacity; dispersal ranks DESTINATIONS for one artifact. A plant sends seeds where they can germinate; a seed on barren ground is wasted - so "no good home yet" beats forcing a landing.

```
from seed_disperse import disperse
r = disperse(artifact, sites, suitability=lambda seed, site: score, top=1)
# r = {landed, dispersed, best_score, considered}
python seed_disperse.py --selftest   # 6/6
```
`suitability(seed, site)` <= 0 is barren and never a landing site; `top` scatters to the best N; `dispersed=False` means nothing was suitable (hold it - a good candidate to lay as a dormant `egg-lay` egg). Uses: which env a build deploys to, which project a bred skill belongs in, which queue/owner a task routes to.

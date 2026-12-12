---
name: quorum-sense
description: Trigger an action only when enough independent voices agree - a configurable agreement threshold over equal or weighted votes, which ABSTAINS below the threshold and never acts on an empty vote. Use this whenever Max wants multi-source confirmation before acting, a consensus/voting gate, "only do X if N of M sources agree", a safeguard against a single source committing a decision, or asks for agreement/quorum/consensus logic. A reproduction-family skill (quorum sensing); pairs with polyploid (redundant copies) and second-source.
---

# quorum-sense

Bacteria hold off on a colony-wide action until enough of them are present and agreeing - a density threshold that stops a lone cell from committing everyone. It is exactly the gate you want before an action that should need corroboration: act only when the agreeing fraction of independent votes crosses a threshold, otherwise abstain. The key discipline is that the votes should be INDEPENDENT (three readings off the same source is one vote wearing three hats), and that an empty vote never acts.

## The tool (ships with this skill)

`quorum.py` - pure stdlib, deterministic, selftest 6/6:

```
from quorum import quorum, weighted_quorum
quorum([v1, v2, v3, v4, v5], threshold=0.6)              # -> {decision, yes, n, fraction, quorum_met}
weighted_quorum([(vote, weight), ...], threshold=0.5)    # when voices carry different trust
python quorum.py --selftest
```

- Below the threshold it returns `decision=False` (abstain), not a coin flip; an empty vote never reaches quorum.
- Weighted quorum lets a high-trust source outweigh a headcount majority (or a heavy dissenter block one).

## Where it belongs

Confirming a signal before trading it (several independent models/feeds must agree), a release gate (enough green checks), accepting a cross-venue match only on corroboration, or any "don't act on one source" rule. Pair with second-source (to get a genuinely independent second vote) and polyploid (to run the independent copies whose votes you then count here). Keep the votes independent, or the quorum is theater.

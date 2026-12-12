---
name: alien-anthropologist
description: Describe as field notes the rules and repeated actions in a text or plan that are stated without any reason. Use this whenever Max wants to find rituals and rules nobody remembers the reason for. Pairs with retire-a-rule, rule-miner and child-why-chain.
---

# alien-anthropologist

A **persona** lens from an outsider who sees what the natives do but not why. It finds two things:

- **Rules:** must, always, never, should, only, if-then-stop, and imperative plan steps.
- **Rituals:** content bigrams and leading verbs repeated two or more times.

It writes a field note for every rule that comes with no reason. A reason is because, so that, to avoid, otherwise, in order to, a cited decision id like D157, or a [REAL ...] label. A ritual is marked "never explained" when none of its occurrences gives a reason.

## The tool (ships with this skill)

```
python alien_anthropologist.py <text|plan> [--kind text|plan] [--json]
python alien_anthropologist.py --selftest
```

```python
from alien_anthropologist import apply
v = apply("Always run the selftest. Never push on Friday. Never delete branches per D157.")
```

Example finding: `FIELD NOTE 3: the natives hold that 'Never push on Friday.' - no one says why`

## Uses and limits

- A reason given in another document (a DECISIONS row, a memory file) does not count unless it is cited inline.
- Rule detection is keyword based, so descriptive sentences that use "always" also count as rules.
- It finds unexplained rules, not wrong ones. Use retire-a-rule to decide what to do with them.

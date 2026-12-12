---
name: golden-rule
description: Swaps actor and receiver in every action sentence and flags the actions you would reject if they were done to you. Use this whenever Max drafts a rule, a message or a process that acts on other people or sessions. Pairs with exchange-places, counterparty-view, cost-to-whom and pov-core.
---

# golden-rule

A VALUE lens of the point-of-view family (engine: pov-core). It puts the receiver in the actor's seat. Each sentence or plan step is parsed as ACTOR VERB RECEIVER, where imperative plan steps have the actor "we" and possessives such as "the user's files" count as receivers. The action is then reversed. Imposing verbs (delete, overwrite, interrupt, charge, revert, block) are rejected when reversed unless the sentence carries a consent marker (ask, notify, with permission). A negated marker is no consent: "without asking", "never asked", "with no warning" still reject (fixed after the 2026-10-24 survey, which saw "We delete Max's branches without asking" accepted). Courteous verbs (tell, help, review) are accepted.

## The tool (ships with this skill)

```
python golden_rule.py --selftest
python golden_rule.py <file|text|plan> [--json]
```
```python
from golden_rule import apply
apply("Another session overwrites our notes.")["stats"]["rejected"]   # [0]
```
Example: `REJECT: 'session overwrites us' reversed is 'we overwrites session' - imposed with no consent marker`

## Uses and limits

- Shallow parsing: one action per sentence, the nearest party on each side of the first known verb. Passive voice ("files were deleted") has no actor and is skipped; a by-clause names the actor ("we were blocked by Max" is Max blocking us). A party after as, at, by, per, on, under or following gave the word and did not receive the action.
- The reversed sentence is not conjugated. It shows the swap, not polished grammar.
- Whether an action is acceptable depends on context the verb lists cannot see. Treat REJECT as "ask first", not as "wrong".

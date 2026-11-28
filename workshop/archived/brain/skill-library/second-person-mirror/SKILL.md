---
name: second-person-mirror
description: Rewrite each sentence as a you-directive and score whether a reader could act on it (action verb, object, number, trigger). Use this whenever Max gets a note, plan or reply and wants to know if someone could actually do what it says. Pairs with read-as-human, plain-terms and view-from-zero.
---

# second-person-mirror

A **persona** lens: it turns the text around so it addresses the reader ("we will launch" becomes "You will launch") and then asks whether "you" could actually do it. Each line is scored 0-4 on four parts a doable instruction needs: an action verb, an object it acts on, an amount (a number), and a trigger (when/if/after/by). A line is ACTABLE if it has a verb and an object.

## The tool (ships with this skill)

```
python second_person_mirror.py <file|text> [--kind text|plan] [--json]
python second_person_mirror.py --selftest
```

```python
from second_person_mirror import apply
v = apply("If the nightly job fails again, we stop.")   # view dict: summary, findings, stats
```

Example finding: `2/4 NOT ACTABLE | If the nightly job fails again, you stop. | missing object, amount`

## Uses and limits

- Use it on notes, handoffs, plans and replies that someone will act on.
- It is heuristic. Verbs come from a fixed list of about 80 action verbs, and the object is the first content word after the verb. A rare verb it does not know reads as "no verb".
- It cannot tell whether the action is the right one, only whether it is specified well enough to carry out.

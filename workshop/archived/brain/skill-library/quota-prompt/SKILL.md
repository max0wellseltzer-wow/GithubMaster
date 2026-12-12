---
name: quota-prompt
description: Deliver Max's "N of each" prompts exactly - "2 of your favorite tasks, 2 of your favorite specifications, 2 of your favorite remodelings...", "44 favorite next steps", "no less than 33 strategies and 11 personalities", "50 dual tasks" - by turning the prompt into slots, filling each with a distinct real item, executing it, and checking a ledger (right count per category, no item counted twice, evidence that each was DONE). Use this whenever a Max prompt contains counts of categories, "N of your favorite X", "no less than N", or "execute every single one". Pairs with literal-execution and finish-everything.
---

# quota-prompt

Max's quota form (10-06, 10-07): *"2 of your favorite tasks, 2 of your favorite specifications, 2 of your favorite remodelings, 2 of your favorite manuvers…"*, *"You must come up with 50 duel task … and then execute every single one"*, *"no less than 33 strategies … and 11 personalities"*.

1. **Slot the prompt.** `slots(prompt)` gives each category and its count. "No less than N" is a floor, so N is the minimum.
2. **Each slot gets a distinct, real item.** Don't rename one item to fill two slots, and don't pad with near-duplicates.
3. **Execute, don't just list.** Every item needs evidence it was done: a commit, a file, an output.
4. **Check the ledger** before reporting. Then report by slot, so Max can see every category filled.

## The tool (ships with this skill)

`quota.py` - pure stdlib (uses literal-execution's parser), selftest 6/6:

```
from quota import slots, check_ledger
want = slots(prompt)
check_ledger(want, {"tasks": [("item", "evidence"), ...], ...})
```

## Uses and limits

Category names come from the words after the number, so check the slots against the prompt. "Favorite" means my genuine pick, not the easiest one.

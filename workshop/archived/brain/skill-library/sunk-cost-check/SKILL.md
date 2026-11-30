---
name: sunk-cost-check
description: Ask which open work should be ABANDONED - judge every open item on remaining cost versus expected remaining value (p_success x value_if_done) only, never on effort already spent, flag items superseded by newer work or no longer wanted by Max, and return CONTINUE / ABANDON / ASK-MAX, where anything Max explicitly asked for becomes ASK-MAX with the reason instead of being dropped silently. Use this whenever Max asks what to drop, what to stop, what is not worth finishing, whether to keep pushing a long-running item, or when a queue has grown faster than it drains. Pairs with finish-everything, max-inbox, triage, token-thrift and chain-the-queue.
---

# sunk-cost-check

Reverses **finish-everything**. Angle flip: finish-everything looks at open work from the ask list forward and refuses to stop while anything is open; sunk-cost-check looks at the same open work from the cost still ahead and asks which items should be let go.

The trap it guards against is the usual one: "we've already put 500 into it" is not a reason to put in 40 more for an expected 25. What is already spent is gone whichever way you decide, so only the remaining cost and the remaining expected value count.

1. **List the open items** (the finish-everything ledger's NOT DONE rows, the open queue, parked branches). For each one, estimate `remaining_cost`, `value_if_done` and `p_success` in the same units (hours, tokens, dollars). Write down `spent` too, so the report shows it was looked at and ignored.
2. **Mark what Max said.** `still_wanted` holds Max's answer (True / False / unknown). `asked_by_max` marks items from his own prompts. `superseded_by` names newer work that replaces an item.
3. **Run the tool and act on it.** CONTINUE items go back to chain-the-queue. ABANDON items get dropped, and the report says so and why. ASK-MAX items go to Max as one batch (max-inbox) with the reason, because his asks are never dropped silently. finish-everything's rule still holds for them until he answers.

## The tool (ships with this skill)

`sunk_check.py` is pure stdlib. Its selftest runs 8 checks, including the planted sunk-cost trap and a poisoned `spent` that raises if the decision ever reads it.

```
from sunk_check import judge
judge([{"item": "...", "spent": 500, "remaining_cost": 40, "value_if_done": 50, "p_success": 0.5,
        "superseded_by": None, "still_wanted": None, "asked_by_max": False}])
python sunk_check.py items.json     # exit 0 all CONTINUE, 1 something to ABANDON / ASK-MAX, 2 bad input
python sunk_check.py --selftest
```

Decision: ABANDON when `p_success * value_if_done <= remaining_cost`, when the item is superseded, or when `still_wanted` is False. The result becomes ASK-MAX instead when `asked_by_max` is set or `still_wanted` is True. Max's own "no longer wanted" is an ABANDON he chose, not a silent one.

## Uses and limits

- The verdict can only be as good as the three estimates. A made-up `p_success` gives a made-up verdict, so label each estimate as measured or guessed (source-labels).
- It is a point comparison with no variance. Treat items with net value close to zero as ASK-MAX in practice.
- It does not delete anything. Following stop-means-stop-spending, ABANDON means stop spending effort on the item. It does not mean delete its code or branch (D157 governs deletes).

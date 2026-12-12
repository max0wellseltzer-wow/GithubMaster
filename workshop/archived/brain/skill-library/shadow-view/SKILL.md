---
name: shadow-view
description: Lists the topics a text explicitly dismisses or waves away and weighs each by how much the rest of the text still leans on it. Use this whenever Max reads a plan or verdict that says something does not matter. Pairs with negative-space, blind-spot-sweep, sunk-cost-check and pov-core.
---

# shadow-view

A **subconscious** lens: it looks at what the text pushes away. Dismissal patterns find each waved-away topic, for example "X is negligible", "X doesn't matter", "ignore X", "skip X", "not worth checking X" or "X is out of scope". Each topic is then weighed by how many other sentences still mention it and how many of those carry a risk word or a number. LOAD-BEARING means the text leans on what it dismissed. FADED means it really dropped it.

## The tool (ships with this skill)

`shadow_view.py` - pure stdlib on pov-core, selftest 7/7. Reads `text` and `plan`.

```
python shadow_view.py plan.md
python shadow_view.py --selftest
```
Example: `LOAD-BEARING 'slippage' waved away by 'is negligible' in #1; still mentioned in 2 other sentence(s), 2 with risk or numbers (e.g. #3: Our fills showed slippage of 12 bps on small caps.)`

## Uses and limits

- Use it on a plan, a verdict or a handoff that says something is small or can be skipped. A LOAD-BEARING shadow is the first thing to measure. negative-space finds what is never said, and this lens finds what is said and then dismissed.
- The topic is the nearest two content words beside the marker, so long noun phrases get cut and pronouns ("ignore it") give no topic.
- Mentions are matched on 5-letter stems, so "costs" and "costly" match and synonyms do not.

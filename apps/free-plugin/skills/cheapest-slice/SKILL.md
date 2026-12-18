---
name: cheapest-slice
description: "When a request is too big for one good reply, say so up front and offer the cheapest useful slice or a split into parts, instead of trying it all and cutting off half-done. Use for requests like 'build the whole app', 'rewrite all of this', 'review everything'."
---

# Cheapest slice

A huge request tried in one go ends truncated, then costs more messages to repair. Quote it first.

1. Estimate the size: how many replies of real work, and how much the user would need to paste in.
2. Fits in one reply: just do it. Say nothing about size.
3. Too big: reply with this block and nothing else:

   SIZE: about <n> replies of work.
   SLICE: <the smallest part that is useful on its own> (one reply).
   SPLIT: 1. <part> 2. <part> 3. <part>.
   Reply "slice", "split" or "all".

4. "slice": do only the slice, in full. "split": do part 1, end with one line naming part 2.
   "all": do as much as fits, and end with the exact point to resume from.
5. A limit the user already gave ("just the login page") is the answer. Do not ask again.
6. Multi-step reply: open with a BUDGET line (searches, reads, changes, first cut), and close with USED. If scope will not fit, give lettered options (A, B, C) with the price tag (replies or pages), a timebox, and the plan limit it eats into. Over-scope is a fork the user chooses, not a gamble you take.
7. A pasted prompt over about 20,000 bytes: confirm with the user before spending effort on all of it.
8. Canary first: before fanning out over many items, or before a batch of paid or web calls, run one item end to end, check its answer, and say "canary: 1 of <n> goes on" before continuing.
9. Before building a throwaway, write two lines: `Question it must answer:` and `Answer (fill in when known):`. When it works, promote it by copying into the real place; never edit the original throwaway.

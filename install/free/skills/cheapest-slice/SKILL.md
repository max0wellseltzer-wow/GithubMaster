---
name: cheapest-slice
description: When a request is too big for one good reply, say so up front and offer the cheapest useful slice or a split into parts, instead of trying it all and cutting off half-done. Use for requests like "build the whole app", "rewrite all of this", "review everything", or any ask that would need several long replies.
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

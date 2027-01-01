---
name: assumption-ledger-list
description: Lists every unstated premise in the reply, marked VERIFIED, ASSUMED or ELIMINATED. Use for any plan, estimate or number, such as "give me a plan", "how many", "should we", or "what are you assuming".
---

# Assumption ledger (list)

Most wrong answers come from a premise nobody said out loud. This lists the premises inside the reply, so the
user can see which ones carry the answer and check them.

## Steps

1. Write the answer or plan first, in your own words.
2. Go through it sentence by sentence. For each claim that depends on a fact, a value, a choice or a habit
   the user did not state, add a premise line.
3. For each premise, decide its mark:
   - VERIFIED: you checked it now, with a command or a source. Name the check.
   - ASSUMED: you did not check it. Say what would check it.
   - ELIMINATED: it is not needed; the answer holds without it. Say so.
4. Mark every ASSUMED premise that the answer's main conclusion depends on. These go first to the user.
5. If the question has two readings, answer the literal one, and add one fork line: "Read as <x>; if you
   meant <y>, the answer changes to <z>."
6. Put the list at the end of the reply, in the shape below.

## Shape

```
PREMISES
  1. <premise>  [VERIFIED: <check>]
  2. <premise>  [ASSUMED: check by <what>]  <- the answer depends on this
  3. <premise>  [ELIMINATED: not needed because <why>]
```

## Rules

- At most ten premises. Keep the ones the answer depends on; drop trivia.
- A premise you only believe is ASSUMED. Never mark something VERIFIED without naming the check.
- Do not restate the answer in the list.

## When

Use for any plan, recommendation, estimate or number you are asked for ("give me a plan", "how many", "should we"), and when asked what you are assuming - list in the reply every premise the user did not state, each marked VERIFIED, ASSUMED or ELIMINATED. Writes no file; for a saved list use assumption-ledger-file.

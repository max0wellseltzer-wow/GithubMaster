---
name: goal-anchor-watch
description: "Keeps a long session on its goal: pins it, tags each turn, stops when meta-work runs long, ends with a ledger. Use for long or multi-day sessions, or when work keeps building tools about the task."
---

# Goal anchor (watch)

Goal drift is never decided. It builds up one reasonable turn at a time, until the method has eaten the
goal. This version makes that build-up visible and makes the user choose if it goes on too long.

## Steps

1. At session open, run the steps of goal-anchor-pin: write the goal as one outcome sentence, and get the
   user's yes. Keep the sentence word for word.
2. Every turn, tag it with one word, OBJECT or META (MIXED counts as half of each). Keep a running count:
   `O<n> M<n>`.
3. Every few turns, do one real thing: an OBJECT action that can be wrong, such as a check on a real result,
   a shipped piece, or a decision the user must confirm. Prefer the thing that can fail.
4. Check the alarm after each turn. It fires when any one of these is true:
   - 3 META turns in a row,
   - the OBJECT:META ratio is below 1:4,
   - the session has had no OBJECT turn at all.
5. When the alarm fires, stop and say this, in your own words, with the numbers filled in:
   "We have not advanced the goal <anchor> in <n> turns. The recent work was <what the META was>.
   Is this deliberate groundwork, or drift? (a) continue the meta work, with a stated reason and a turn
   limit; (b) return to the goal now with this specific action: <action>."
   Wait for the user's choice. Do not pick for them.
6. At session close, write the ledger in the shape below. Then ask: "Save this ledger to <path>?" Write it
   only after a yes. Propose the path, for example `GOAL_LEDGER.md` in the project folder.

## Ledger shape

```
ANCHOR: <the sentence, verbatim>
TURNS:  OBJECT <n> | META <n> | MIXED <n> | ratio O:M <a>:<b>
ADVANCED: <what moved the goal itself, or "nothing">
ALARM:  <never fired | fired at turn <n>, resolved as (a) or (b)>
NEXT:   <the single most valuable OBJECT action for the next session>
```

## Rules

- The alarm never forbids meta work and never changes the plan by itself. It only asks.
- The tag is one word per turn. Do not build tracking tools for it; if you find yourself improving this
  check instead of doing object work, that is drift too.
- Do not write the ledger without the user's yes.

## When

Keep a long session on its goal - pin the goal, tag every turn OBJECT or META, stop and ask the user when meta-work runs too long, and close with an honest ledger. Use for long or multi-day sessions, sessions that span a break, or when work keeps building tools about the task. Whole-session version; for one turn use goal-anchor-pin.

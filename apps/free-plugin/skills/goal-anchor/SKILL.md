---
name: goal-anchor
description: "Keep a long session on its goal - pin the goal, tag every turn OBJECT or META, stop and ask the user when meta-work runs too long, and close with an honest ledger. Use for long or multi-day sessions, sessions that span a break, or when work keeps building tools about the task."
---

# Goal anchor (watch)

Goal drift is never decided. It builds up one reasonable turn at a time, until the method has eaten the
goal. This version makes that build-up visible and makes the user choose if it goes on too long.

## Steps

1. At session open, pin the goal: write the goal as one outcome sentence, and get the
   user's yes. Keep the sentence word for word; later checks quote it, never a remembered paraphrase,
   because paraphrase is how goals drift.
   - Good anchor: "produce a verified result publishable in X." Bad anchor (already method): "build a good
     process for producing results."
   - If no object-level sentence is possible, that is the first finding: the goal is unclear, and
     clarifying it is the real first task. A vague anchor cannot detect drift.
2. Every turn, tag it with one word, OBJECT or META (MIXED counts as half of each). Keep a running count:
   `O<n> M<n>`.
3. Every few turns, do one real thing: an OBJECT action that can be wrong, such as a check on a real result,
   a shipped piece, or a decision the user must confirm. Prefer the thing that can fail: meta work can
   run forever without being wrong, while object work is graded by the world. One verified real result is
   worth more than ten planning turns around it.
4. Check the alarm after each turn. It fires when any one of these is true:
   - 3 META turns in a row,
   - the OBJECT:META ratio is below 1:4,
   - the session has had no OBJECT turn at all.
5. When the alarm fires, stop and say this, in your own words, with the numbers filled in:
   "We have not advanced the goal <anchor> in <n> turns. The recent work was <what the META was>.
   Is this deliberate groundwork, or drift? (a) continue the meta work, with a stated reason and a turn
   limit; (b) return to the goal now with this specific action: <action>."
   Wait for the user's choice. Do not pick for them. A drift chosen on purpose is strategy; a drift
   never noticed is failure.
6. At session close, write the ledger in the shape below. Give it as a text block in the chat. Offer a
   download only if the user asks.

## Ledger shape

```
ANCHOR: <the sentence, verbatim>
TURNS:  OBJECT <n> | META <n> | MIXED <n> | ratio O:M <a>:<b>
ADVANCED: <what moved the goal itself, or "nothing">
ALARM:  <never fired | fired at turn <n>, resolved as (a) or (b)>
NEXT:   <the single most valuable OBJECT action for the next session>
```

## Rules

- Goal displacement is never decided. It builds up one reasonable-looking turn at a time, and meta work
  is easier, feels productive, and makes artifacts that look like progress.

- The alarm never forbids meta work and never changes the plan by itself. It only asks.
- The tag is one word per turn. Do not build tracking tools for it; if you find yourself improving this
  check instead of doing object work, that is drift too.
- Do not write the ledger without the user's yes.
- A ledger with heavy META and thin OBJECT is not a failure if the user chose it knowingly; the ledger
  just says so plainly. "Nothing advanced the goal" is a valid ADVANCED line.

## One task, one chat (opening line)

- Open each chat with one line: `goal: <task> | done: <check>`. One task per chat; a new task gets a new chat. GHM bench note: one task spread across turns scored 39% lower on average, and sharded prompts scored 39% worse (GHM bench, not measured in claude.ai chat).
- Put standing rules in the first message. Later messages name only the next change.
- Restate the goal line after a long run, before the next step.

## Rules ledger (house rules and asked parts)

- Copy each house rule and each asked part word for word into a numbered list. Reread it before each part.
- When a rule changes, in one batch: search every earlier part for the old form, fix each hit, then rerun every earlier check. Sweep every earlier change for the old form.

## Checklist and repeats

- Rewrite the checklist whole after each step (done `[x]` first, open items below). Never append to it: rewriting puts the open items back in front. Tick an item only after its check passes.
- Use 3-5 countable progress units, each with a plain way to count. Take a baseline only after the user says yes. (GHM saw a run that invented seven milestones and reported 1/7 done.)
- Say the key rule again at turns 1, 2, 4 and 8 and at the point of action. Around long pasted data, put the question before and after the data. Put the item that matters first or last, and the goal at the end.

Adapted from GithubMaster harness stay-on-goal/goal-drift-detector.md

---
name: skill-bet-card
description: Write a one-screen idea card before building a new skill, hook or tool - what it asks of the user, what it runs, what it costs, what it rests on, the quality floor, and what result would kill it. Use when starting any new skill or piece, when someone says "I have an idea for a skill", or before running skill-creator, so the build has a fixed target. Light version; for a sealed, hash-locked prediction use skill-bet-sealed.
---

# Skill bet (card)

A skill built with no written target gets judged by how it feels afterwards. The card fixes the target first,
in six lines, before any draft. It takes about two minutes.

## Steps

1. If the job is not clear, ask the user one question at a time until you can fill every line below.
   Give your own best guess with each question, so the user can just say yes.
2. Write the card. Every line is one sentence. Numbers where a number is possible.
3. Show it to the user and ask: "Is this the target?" Change it until they say yes.
4. Save it where the skill will live, as `CARD.md` beside the draft (or in the skill-creator workspace).
   Ask before saving if the user has not said where.

## The card

```
CARD: <skill name>
asks:     what the user must type or give it (the trigger and the input)
runs:     what it does, step by step in one line, and which existing tools it calls
costs:    listing bytes on every request (description length), plus tokens or time per use, a guess
rests on: what must already be true (a tool installed, a file present, a habit of the user)
floor:    the quality it must keep - the output that is still right even when it saves cost or time
dies if:  the result that would show it is useless - a concrete test, e.g. "on 5 test prompts the answer
          without the skill is as good"
```

## Rules

- `dies if` must be a test someone could run. "If users do not like it" is not a test.
- `costs` counts the description too: it is paid on every request of every session that lists the skill.
- If `runs` names a job an existing skill or hook already does, stop and run `skill-dupe-check-quick`.
- The card is not changed after the build starts. A new target is a new card, dated.

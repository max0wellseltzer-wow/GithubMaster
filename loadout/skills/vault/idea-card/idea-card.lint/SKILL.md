---
name: idea-card-lint
description: Checks idea cards for six fields, repeated ids and feeling-based dies-if lines. Use before building from a wave, after editing cards, or asked 'are these cards good enough to build from'.
---

# Idea card (lint)

A card with an empty field or a vague kill test lets a build start on guesswork. This checks every card in a wave file
the same way and names each fault by card id.

## Steps

1. Run the check on the wave file:
   `python3 -B {{GHM}}/loadout/skills/vault/idea-card/idea_card.py lint <wave.md>`
2. Read each FAULT line. Each names a card id and the field that fails.
3. Read each WARN line. A WARN on `dies if` means the test is not yet a test: rewrite it as a result someone can run.
4. Report in the shape below.
5. For each fault, say what to change. Do not change the card yourself. Ask first if the user wants you to.

## Shape

```
WAVE: <file>  <n> cards
FAULT: <id> `<name>`: <what>
WARN:  <id> `<name>`: <what>
RESULT: ready to build | not ready (<n> faults)
```

## Rules

- A FAULT means not ready. A WARN means ready only after the card's owner reads it.
- Do not add or remove cards here.
- Quote the card's own words when you name a problem.

## When

Check a wave file of idea cards for the six fields in order, empty fields, repeated ids, and a dies-if line that names a feeling instead of a result. Use before building from a wave, after editing cards, or when someone asks "are these cards good enough to build from". Reads only.

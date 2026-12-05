---
name: idea-card-write
description: Write one idea card - what it asks of the user, what it runs, what it costs, what it rests on, its quality floor, and the result that would kill it - and add it to a wave file with the next id. Use when a new candidate piece or skill comes up and needs a card before any build. Shows the card first and asks before saving. For checking existing cards use idea-card-lint.
---

# Idea card (write)

An idea without a card gets built because it sounds good. The card fixes six facts before any build, and the last one
is a test that could show the idea is useless. This writes that card, in the wave format.

## Steps

1. Ask the user for the idea in one line, and which wave file it goes in (for example
   `workshop/vaults/wayfinder/first-whole-preset/cards/wave-01.md`). Give your best guess so they can say yes.
2. Fill the six fields, one bullet each, in this order:
   - asks: what the user types or gives it,
   - runs: what it does, in one line, and which existing tools it calls,
   - costs: bytes on every request, and tokens or time per use, as a guess with "~",
   - rests on: what must already be true,
   - floor: the quality it must keep even when it saves cost,
   - dies if: one result someone could run, with a number where possible.
3. Get the next id: `python3 -B {{GHM}}/loadout/skills/vault/idea-card/idea_card.py next <wave.md>`.
4. Write the card as `### <id> `<name>``, then the six bullets. Show it to the user with the wave file's path.
5. Ask: "Add this card to <wave.md> as <id>?" Add it only after a yes, at the end of the file.
6. Check the file: `python3 -B {{GHM}}/loadout/skills/vault/idea-card/idea_card.py lint <wave.md>`. Show the last line.

## Rules

- `dies if` must be a test. "If users do not like it" is not one.
- Costs counts the description too: it is paid on every request.
- If `runs` repeats a piece that already exists, stop and say which one.
- Do not change an existing card here. A new target is a new card.

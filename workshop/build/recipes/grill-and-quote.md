# Recipe: grill Max, then quote him exactly

**Use it:** a decision is Max's (a new kit family, a new folder, what a preset is for, keeping or cutting a piece),
or the request has two readings.
**Why:** a session's summary of what Max wants drifts; his words do not. `loadout/practices/README.md`: "Each row
is Max's own words, quoted exactly, with the date. Nothing here is reworded."

## Steps

1. Make it a ticket: `makeGHM.py ticket <map> <slug> "<question>" --type grilling`.
2. Ask with the `grilling` (or `grill-me`) skill: one question at a time, each with options and your
   recommendation. Lists of choices for him: the `decision-menu` skill.
3. Write his answer under `## Resolution` word for word, typos kept, with the date:
   `Max, 2026-11-22: "..."`. Then read it plainly in one sentence of your own, marked as yours.
4. `makeGHM.py close <map> <NN> "<decision>"`.
5. If it is a standing way of working, it may become a row in `loadout/practices/README.md`, but only when Max
   puts it there.

## Real example

`workshop/vaults/wayfinder/first-whole-preset/04-what-a-stackable-is.md`: the question, then "2026-11-22, Max."
and the ruling. Seven lines; every later session rests on it.

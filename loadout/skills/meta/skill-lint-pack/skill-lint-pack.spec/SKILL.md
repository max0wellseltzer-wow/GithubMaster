---
name: skill-lint-pack-spec
description: Makes a lint for a report shape from one good example, saved after a yes. Use when a skill or session drifts from a fixed output shape, or asked for a checker for 'our report format'.
---

# Lint pack (spec)

A fixed report shape drifts one line at a time. A spec built from one good example checks that every label is there once,
in order, and that no banned phrase slips in. This makes the spec; the run is a separate skill.

## Steps

1. Ask for one good example of the output, as a plain text file. If there is none, ask the user to write the shape they
   want with its labels (for example `RESULT:`, `FILES:`, `OPEN:`).
2. Read the example. Check its labels are the ones the user wants, in the order they want.
3. Build the spec:
   `python3 -B {{GHM}}/loadout/skills/meta/skill-lint-pack/lint_pack.py from-example <example.txt> <name>`
4. Show the spec. Ask about the two choices it makes: the forbidden phrases (default `TODO` and `TBD`) and the line limit
   (default 160 characters). Change them as the user says.
5. Ask: "Save this spec to <path>?" Propose a path beside the skill, for example `<name>.spec.json`. Save only after a yes.
6. Test it on the example: `python3 -B {{GHM}}/loadout/skills/meta/skill-lint-pack/lint_pack.py run <spec.json> <example.txt>`.
   Every line must say PASS. If one does not, the example itself breaks its own shape: fix the spec, not the example.

## Rules

- Labels come from the example. Do not add a label the example does not show.
- A spec with one label checks almost nothing. Use at least three labels.
- Keep the spec file small. It is read whole each time it is used.

## When

Make a lint for a report or answer shape you use often - take one good example, list its labels and order, add the phrases to forbid, and save the spec after the user says yes. Use when a skill or session keeps drifting from a fixed output shape, or when someone asks for a checker for "our report format". Asks before saving the spec.

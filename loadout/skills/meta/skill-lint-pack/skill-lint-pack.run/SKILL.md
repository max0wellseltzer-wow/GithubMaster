---
name: skill-lint-pack-run
description: "Checks a draft against a saved shape spec: labels in order, banned phrases, long lines. Use before sending a fixed-shape report, or when output keeps breaking its format. Reads only."
---

# Lint pack (run)

A draft that is checked against its spec before sending breaks its shape less often. This runs the saved spec on the
draft and names each failure, so the fix is quick.

## Steps

1. Get the spec file (made by skill-lint-pack-spec) and the draft text. Save the draft to a file first.
2. Run it:
   `python3 -B {{GHM}}/loadout/skills/meta/skill-lint-pack/lint_pack.py run <spec.json> <draft.txt>`
3. Read each line. PASS lines are fine. FAIL lines are the fixes.
4. Fix each FAIL in the draft, then run again. Stop after the run prints only PASS.
5. Report the final run in the shape below.

## Shape

```
LINT: <spec name>  <n> checks, <f> FAIL
FAIL: <what, with the line or count>
RESULT: all PASS | <f> FAIL, not sent
```

## Rules

- The lint checks shape, not truth. A PASS does not mean the content is right.
- Never add a forbidden word to a draft just to pass. Remove it, or say why it is needed.
- If the spec is wrong for the draft, say so and ask; do not change the spec here.

## When

Check a draft answer, report or file against a saved shape spec - every label once and in order, no banned phrase, no over-long line - and name each failure. Use before sending a report that must follow a fixed shape, or when a saved output keeps breaking its format. Reads only; never rewrites the draft.

---
name: preset-compare
description: "Compares two workflow presets: pieces, limits, settings, steps, omissions and measured results. Use when asked 'what is the difference between these presets' or choosing between setups. Reads only."
---

# Preset compare

Two presets can share most pieces and differ in one limit or one step. This skill shows the difference, so the
owner can see what the choice changes.

## Steps

1. Get the two preset names. If one is missing, list them:
   ```bash
   python -B {{GHM}}/loadout/presets/presetGHM.py list
   ```
2. Show the difference in what each preset holds. The output of `show` has the pieces, limits, what it leaves out
   and the steps. Use `diff` on the two outputs:
   ```bash
   diff <(python -B {{GHM}}/loadout/presets/presetGHM.py show <A>) <(python -B {{GHM}}/loadout/presets/presetGHM.py show <B>)
   ```
   Lines starting with `<` are only in A; lines starting with `>` are only in B. The `ok` or `MISSING` lines
   that name this PC's plugins are not a difference in the presets; drop them from the report.
3. Read each preset's measured result, as written in its file:
   ```bash
   python -B -c "import json,sys; print(json.load(open(sys.argv[1])).get('measured', 'not measured'))" "{{GHM}}/loadout/presets/use/<A>.json"
   ```
   Do the same for B.
4. Report in this shape:
   ```
   COMPARE: <A> vs <B>
   same:        <the pieces both hold, short>
   only in <A>: <pieces, limits, steps>
   only in <B>: <pieces, limits, steps>
   measured <A>: <result line>
   measured <B>: <result line>
   ```

## Rules

- Read only.
- Quote the measured lines exactly. Where a result is not measured, say "not measured".
- Do not say which one is better unless the owner's situation is given. Say which fits which situation.

## When

Compare two workflow presets side by side - their pieces, limits, settings, steps and what each leaves out, with the measured result of each. Use when someone asks "what is the difference between these two presets" or wants to choose between two setups. Reads only and changes nothing.

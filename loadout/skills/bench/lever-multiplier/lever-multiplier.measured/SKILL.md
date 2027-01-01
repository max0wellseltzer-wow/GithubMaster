---
name: lever-multiplier-measured
description: Accepts a saving lever only when a measurement file backs it, so a combined figure can be quoted as measured. Use before quoting a combined saving for a preset or stack. Refuses sourceless levers.
---

# Lever multiplier (measured)

The same arithmetic as `lever-multiplier-paper`, with one rule added: every lever must name the file its saving
was measured in, and that file must exist. A lever without one stops the run. A combined figure that passes
this may be quoted, and it still says which levers it rests on.

## Cost

None. Reads the source files you name, does the arithmetic.

## Steps

1. For each lever, find the measurement: the bench's own file (for example `workshop/bench/usage.d/` via
   `benchGHM.py --rent` or `--odds`), or a research page with its numbers and the run count.
2. Write each lever as `NAME:SAVE:ON:SOURCE`, where SOURCE is that file's path, from the repo root.
3. Run it:
   ```bash
   python3 -B {{GHM}}/loadout/skills/bench/lever-multiplier/lever_mult.py --measured --lever <name>:<save>:<on>:<source> --lever ... --target 0.8
   ```
4. If it refuses: the refused lever has no usable source file. The reason is printed: missing, documentation (a README or SKILL.md, or a backup of one), a backup or old copy, a hidden file, placeholder text (TODO, TBD, FIXME, placeholder), empty, a symbolic link to any of these, or a name with a line break. Measure it, or leave it out and say the figure is missing that lever.
5. Read the result as in `lever-multiplier-paper`. Quote the figure with its sources.

## Report

```
LEVERS:   <n> measured, each with its source file
CUT:      <x>% (product), ceiling <z>%
RESULT:   CANNOT REACH | SHORT by <s>% | REACHES <target>
LEFT OUT: <levers without a source, or none>
```

## Rules

- A source file that exists is not proof: the numbers in it must be the ones you use. Copy them exactly.
- Stacked levers measured as one stack beat the product on paper; say which one was used.

## When

Run the same lever arithmetic, but accept a lever only when its saving has a measurement file behind it, so a combined figure can be quoted as measured. Use before quoting a combined saving for a preset or a stack. No session; refuses any lever without a source file.

---
name: lever-multiplier-paper
description: Multiplies several cost levers on paper and shows the ceiling they cannot pass. Use when planning a combined target such as 'save 80 percent', or a sum of savings looks too big. No session; not measured.
---

# Lever multiplier (paper)

Levers multiply, they do not add: each one cuts the same tokens, so the second finds less to cut
(23-the-80-playbook.md, "The arithmetic"). This mode prints the product (the bill left), the plain sum for
comparison, and the ceiling: the most the levers can cut when the parts do not overlap.

## Cost

None. A small script does the arithmetic. Nothing is measured here: the output is on paper.

## Steps

1. For each lever, write its saving (SAVE: the fraction it saves on the part it touches) and that part's share of
   the whole bill (ON). Take them from a source, and note the source.
   The playbook's bill shares are: cache reads 47.6%, cache writes 35.0%, output 17.4% (23-the-80-playbook.md).
2. Run:
   ```bash
   python3 -B {{GHM}}/loadout/skills/bench/lever-multiplier/lever_mult.py --lever <name>:<save>:<on> --lever <name>:<save>:<on> --target 0.8
   ```
   Example from the playbook: three levers of 30 percent each on the whole bill (ON 1.0) give a bill left of 0.343,
   a cut of 65.7 percent.
3. Read PRODUCT, PAPER, CEILING and the final line: CANNOT REACH, SHORT by, or REACHES on paper.
4. Say "on paper" in every report. The number becomes real only through `lever-multiplier-measured`.
5. Check the selftest once: `python3 -B {{GHM}}/loadout/skills/bench/lever-multiplier/lever_mult.py --selftest`.

## Report

```
LEVERS:   <n>: <names and shares>
PRODUCT:  cut <x>% (on paper)
PAPER:    plain sum <y>% (overstates)
CEILING:  <z>%
RESULT:   CANNOT REACH | SHORT by <s>% | REACHES on paper
```

## Rules

- Never report the plain sum as the saving. The product is the paper figure.
- If the ceiling is below the target, no set of these levers can reach it. Say so before building.

## When

Work out what several cost levers add up to on paper, by multiplying them, and the ceiling they cannot pass, from each lever's saving and the share of the bill it touches. Use when planning a combined saving target, such as 80 percent, or when a sum of savings looks too big. No session; numbers are not measured.

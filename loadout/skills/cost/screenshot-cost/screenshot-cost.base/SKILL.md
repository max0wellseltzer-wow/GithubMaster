---
name: screenshot-cost
description: Works out what an image costs in tokens and the largest size under a budget. Use before sending long text, a table or log 'as a picture' to save tokens, or asked what an image will cost.
---

# Screenshot cost

A picture costs tokens by its area, whatever text it holds: ceil(width/28) times ceil(height/28), plus 3. A picture
whose long side is over 1568 px is read downscaled, so its cost is taken after that. This works out the cost and the
biggest size under a budget. It does not draw the picture.

## Steps

1. Get the picture's pixel size. Use the size you will render at, not the size on screen.
2. Work out the cost:
   ```bash
   python3 -S -B {{GHM}}/loadout/skills/cost/screenshot-cost/image_cost.py <width> <height>
   ```
3. If the cost is over the budget, ask for the biggest picture of the same shape under it:
   ```bash
   python3 -S -B {{GHM}}/loadout/skills/cost/screenshot-cost/image_cost.py <width> <height> --budget <tokens>
   ```
   Render at that size, or cut the text so the picture fits.
4. Compare with the text. Text sent as a picture saves tokens only when it is dense and the picture stays legible.
   The source page (`{{GHM}}/workshop/vaults/languages/sutra-glyph.md`) says keep the text tokens per image token
   at 2.5 or below, and paste plain text when the ratio is below 1.2. Measure the ratio on the real text before you
   rely on it.
5. Run the script's self test once if you change it:
   ```bash
   python3 -B {{GHM}}/loadout/skills/cost/screenshot-cost/image_cost.py --selftest
   ```

## Report

```
PICTURE:  <width>x<height> px, read at <width>x<height>, <tokens> tokens (+3 included)
budget:   <tokens> -> largest <width>x<height> px, <tokens> tokens | nothing fits
compare:  text tokens <n>, ratio <n> (or not measured)
```

## Rules

- The cost is the picture's area rule. Do not claim a saving until the text was counted.
- Picture cost is an estimate from the rule. Say "about" for any saving.

## When

Work out what a picture costs in tokens from its pixel size, and the largest picture of the same shape that stays under a token budget, before sending long text as an image to save tokens. Use when someone wants to send a long document, table, log or dataset as a picture, or asks what an image will cost.

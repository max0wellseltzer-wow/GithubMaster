---
name: table-to-glyph
description: Sends a big repetitive table or log to a model as a dense image, proving every cell survives. Use when the user pastes a long table, register or log, or asks to 'send it as an image to save tokens'.
---

# Table to glyph

A long table costs tokens as text. Packed into one image, the same cells can cost far fewer tokens, if they stay
legible and lose nothing. This plans that change, and proves no cell is lost before the image is made.

## Steps

1. Check the table is worth it: at least 20 rows and a repeated shape. A short table stays text.
2. Save the table to a file. Plan the dense block and its sizes:
   `python3 -B {{GHM}}/loadout/skills/meta/table-to-glyph/glyph_plan.py plan <table.md> > <dense.txt>`
   The size line (image pixels and tokens, against the text tokens) prints to the screen.
3. Check the image is legible: the block must fit the width cap, and the cell box must not be below 8 by 16 pixels.
   If it does not, split the table into two images and plan each.
4. Prove nothing is lost:
   `python3 -B {{GHM}}/loadout/skills/meta/table-to-glyph/glyph_plan.py verify <table.md> <dense.txt>`
   It must print PASS. A FAIL names the row. Fix the block and verify again.
5. Render the image from `<dense.txt>` with an image library in the session, in monospace text, at the planned cell size.
   If no image library is installed, stop after step 4 and say so: the block is ready, the image is not made.
6. Check the rendered image by reading it back: its first and last row must match the table. Report the token estimate
   from step 2 as an estimate, not a measured count.

## Rules

- Never abbreviate a cell in the block. The check proves the block is the table.
- Keep the table's column names in line 1, exactly.
- The image is a copy for reading. The table file stays the source of truth.
- If the user needs the cells as data, send them the table text as well.

## When

Send a big table, register or dataset to a model as a dense image instead of text, when the table is repetitive and large. Plans the dense block, proves every cell survives the change, and gives the token estimate for the image. Use when the user pastes a long table, a register or a log, or asks to "send it as an image to save tokens".

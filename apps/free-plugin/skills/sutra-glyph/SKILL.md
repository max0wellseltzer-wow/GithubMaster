---
name: sutra-glyph
description: "Turns long text, number tables or datasets into dense PNG images or charts that Claude reads for about 2.5-55x fewer tokens, with tested safety limits. Use when the user says send this as an image to save tokens, wants to paste a long document, log, register, table or dataset into a chat cheaply."
---

# sutra-glyph

Claude bills an image by area: ceil(w/28)*ceil(h/28) tokens (+3 per image), whatever text it holds. Pack text into pixels, but stay legible.
Real Claude text counts vs the script's o200k estimate: prose/markdown ~1.47x higher (images save ~1.5x more than the ratio line says), digits ~0.9x (images save slightly less).

## Steps
1 Repetitive records (rows of the same fields)? Restructure losslessly into a `|` table, header line naming columns + units + abbreviations. Verify by rebuilding every field from the table. Tested: -60% tokens as text alone.
2 The user uploads the text file (or paste it and save it to a file in the sandbox). Run `python3 scripts/glyph.py <file>` (13px monospace; `--px 8` for plain prose; number tables: csv with header row + label column, run with `--grid --px 11`). It needs Pillow; if missing, `pip install pillow`; if pip install fails, turn network on in Settings > Capabilities, or skip images and paste the text. No tiktoken needed (it falls back to a length estimate). Without a monospace font file it falls back to PIL's default font; a larger `--px` may then do nothing, so expect lower quality.
3 Read its ratio line. <=2.5 text tokens per image token = tested safe; above -> bigger --px. Below 1.2 -> just paste the text. (The ratio line uses o200k; in real Claude tokens the same limit is ~3.96, so real savings are 35-54% larger than it prints.)
4 Open a page image to confirm legibility.
5 Give the user the PNG files to download. Tell them: attach the PNGs in a NEW chat, only when the document is reused across chats (images made in this chat do not save tokens here), say what they are; type any number, code or decision they will act on as text too; ask Claude to quote the exact row when it matters.

## Asking questions about an imaged document
Lookup of one fact: ask directly. Questions that combine many rows or facts (chains, counts, max/min, filters): first write out the needed rows as plain text, then reason from that text. Tested on 12 such questions: image direct 11/12, write-out-first 12/12 (text table 12/12). The write-out costs output tokens (~5x input price), so use it only for multi-row questions.
- order: label images ("Image 1: station register p1"), images first, question last
- keep exact ids, key numbers and the question itself in text; the image carries bulk
- bigger font helps reasoning, not just reading (literature: 10pt -> 20pt raised reasoning 20 -> 46 on VTCBench)
- give rows distinct names before imaging: the one error came from "Ironmead" vs "Ironmead S"

## Limits (tested 2026-11-18, 25-fact quiz, fresh Claude readers)
- table 13px 513x1036 = 703 tokens: 25/25 (5.7x proxy; 8.8x real Claude tokens)
- prose 8px full page = 1,521-1,560 tokens: 25/25 (2.6x)
- same 7px pixels cropped short: 19/25; 6px: 14/25; 5px: 0/25. Digits fail first, silently
- never image terse shorthand (sutra) at small px: decision flipped in test
- short prompts: no gain, text is cheaper
- larger images get downscaled silently: keep each image <=1568 px long side and <=1568 image tokens (newest models allow more)

## Numbers and the shape of data (tested 2026-11-18, ~105 fresh readers)
- shape questions (trend, spikes, level shifts, cycles, hot spots, clusters): send a chart, not numbers. 784x392 line chart = 392 tok vs 23.8k text tok: 61x, 21/21 right. 392x196 too small. Charts give no exact values: add a short computed text summary (min/max with dates, period means, outliers, change points)
- exact number tables: restructure into a row x column grid (row label at both ends, column header top and bottom, banded rows, divider every 5 cols), then `--grid --px 11`, regular not bold: 97-100% exact; 4.8x vs the same table as text, up to 17x vs the original csv (real Claude counts)
- digits: keep <=8 characters per image token. Confirmed at n=90: mono 11px 97.8%. Denser fails whatever the layout: 10px, narrow or condensed fonts, no-space column zebra all 73-79%; bold or tight lines worse (30%). This caps exact-number images at ~4.8x vs the same table as text
- no check digits/letters per value: they get misread too (31%), and dense errors are mostly wrong cells or invented values, not single-digit slips
- ask the reader to mark guesses "(estimate)": unflagged answers were 94% right; re-check flagged values in text
- networks: send the edge list as text; diagram had equal accuracy but cost 0.14-1.2x
- never: QR codes (0/3 decoded), colour-coded bits, heatmaps for exact values

## scripts/glyph.py
Usage: `python3 scripts/glyph.py input.txt [--px 13] [--out glyph_out] [--grid]`. Writes `page1.png`... (or `grid.png`) to the out folder and prints size, image-token estimate, ratio and warnings.

## Picture cost and size (scripts/image_cost.py)
A picture with a long side over 1568 px is downscaled first, so cost is taken after the cap: ceil(w/28) x ceil(h/28) + 3. `python3 scripts/image_cost.py <w> <h>` prints the read size and tokens (3000x1000 reads at 1568x523 = 1067 tokens); `--budget N` prints the biggest picture of that shape at or under N tokens (3000x1000 with `--budget 500` gives 1064x355 = 497). Choose the biggest size under the budget. Below a text-per-image-token ratio of 1.2, paste plain text instead. `--selftest` checks it. Standard library only.

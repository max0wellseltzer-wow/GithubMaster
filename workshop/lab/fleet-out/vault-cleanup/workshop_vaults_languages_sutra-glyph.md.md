I found no broken links and no tag problems. The note does repeat other notes, and a few claims don't hold, either inside the note or against the repo. One thing to check before applying anything: `workshop/vaults/languages/VAULT.md:7` says *"Nobody edits a page here by hand: a new version is copied in whole from the account."* So the diff below breaks that rule unless the same change goes into the claude.ai copy too. Otherwise the next copy from the account will overwrite it.

## Links
- The note has no wiki-links or markdown links. Nothing breaks in that sense.
- It does name one path that isn't in the repo: `experiments/beyond_text` (`sutra-glyph.md:33`). It isn't at the repo root, under `workshop/`, or under `workshop/vaults/languages/`. The vault says its pages were copied from Max's claude.ai account (`VAULT.md:3`), so this path probably points somewhere outside this repo. The diff removes it.
- `glyph.py` (`:13`, `:42`) is a file the note tells the reader to write, not a repo file. That's fine.

## Tags
- None of the 8 notes in the folder has tags. Each front matter has only `name` and `description` (`sutra.md:1-4`, `longrun.md:1-4`, `indra.md:1-4`, `ops-lean.md:1-4`, `indra-corpus.md:1-4`, `braid.md:1-4`, `receipt-cage.md:1-4`). `sutra-glyph.md:1-4` follows the same pattern, so nothing needs fixing.
- Keep the `name: "sutra-glyph"` line as it is. The selftest checks for it in the first 200 characters (`loadout/kits/limit/skills/skills.lang/install.py:54-55`).
- I couldn't list the folder (no directory listing), so there may be files beyond these 8 that I didn't see. The 8 match the list in `VAULT.md:14-21` and `loadout/stacks/languages.txt:1-2`.

## Text that repeats other notes
| sutra-glyph line | Also in |
|---|---|
| `:8` image cost `ceil(w/28)*ceil(h/28)` +3 | `longrun.md:30`, `ops-lean.md:65` (cropshot) |
| `:14` real-token limit ~3.96 | `longrun.md:29` |
| `:23` "Ironmead" vs "Ironmead S" | `sutra.md:28`, `indra.md:26` |
| `:34` 784x392 chart, 21/21 | `longrun.md:27`, `ops-lean.md:62`. The numbers differ: here 392 vs 23.8k tokens; there 395 vs 22,003 |
| `:35-36` 11px grid, ≤8 chars per image token, 97.8%, ~4.8x | `longrun.md:28`, `ops-lean.md:63` ("~16x vs csv"; here "up to 17x") |
| `:40` never: QR codes, colour-coded bits | `longrun.md:31` |
| `:36` itself repeats `:35` ("4.8x vs the same table as text … (real Claude counts)") | same note |

## Claims that don't hold
- **Description says "~2.5-55x" (`:3`), but the body's largest number is 61x (`:34`).** `sutra.md:48` says "~2.5-5x" for the same skill, and `VAULT.md:15` points out that the description's range differs from the tested 8.8x.
- **`VAULT.md:15` says "never for digit-exact reading", but the note says otherwise.** It recommends exact-number images at 97–100% (`:35-36`). The mismatch is in VAULT.md, not this note. It's outside this diff.
- **`:14` "real savings are 35-54% larger" is open to question.** `:9` says digits save *less* in real tokens (~0.9x), and 3.96/2.5 is about 1.58. I left the line as it is: I couldn't trace the 35% figure. NOT CHECKED.
- **The script reads the csv inconsistently.** The `--grid` branch reads the csv twice: once with `encoding="utf-8"` (`:59`) and once without (`:67`). The second read can fail on non-ASCII input on Windows. I didn't run it (I can't run commands).

## Diff
```diff
--- a/workshop/vaults/languages/sutra-glyph.md
+++ b/workshop/vaults/languages/sutra-glyph.md
@@ -1,6 +1,6 @@
 ---
 name: "sutra-glyph"
-description: "Send long text, number tables or datasets to Claude as dense images or charts for ~2.5-55x fewer tokens, with tested safety limits. Use for /sutra glyph, \"send this as an image to save tokens\", or when the user wants to paste a long document, register, log, table or dataset into a chat cheaply."
+description: "Send long text, number tables or datasets to Claude as dense images or charts for ~2.5-61x fewer tokens, with tested safety limits. Use for /sutra glyph, \"send this as an image to save tokens\", or when the user wants to paste a long document, register, log, table or dataset into a chat cheaply."
 ---
 
 # sutra-glyph
@@ -20,7 +20,7 @@
 - order: label images ("Image 1: station register p1"), images first, question last
 - keep exact ids, key numbers and the question itself in text; the image carries bulk
 - bigger font helps reasoning, not just reading (literature: 10pt -> 20pt raised reasoning 20 -> 46 on VTCBench)
-- give rows distinct names before imaging: the one error came from "Ironmead" vs "Ironmead S"
+- give rows distinct names before imaging (the sutra skill's naming rule): the one error came from "Ironmead" vs "Ironmead S"
 
 ## Limits (tested 2026-11-18, 25-fact quiz, fresh Claude readers)
 - table 13px 513x1036 = 703 tokens: 25/25 (5.7x proxy; 8.8x real Claude tokens)
@@ -30,10 +30,10 @@
 - short prompts: no gain, text is cheaper
 - larger images get downscaled silently: keep each image <=1568 px long side and <=1568 image tokens (newest models allow more)
 
-## Numbers and the shape of data (tested 2026-11-18, ~105 fresh readers, experiments/beyond_text)
+## Numbers and the shape of data (tested 2026-11-18, ~105 fresh readers)
 - shape questions (trend, spikes, level shifts, cycles, hot spots, clusters): send a chart, not numbers. 784x392 line chart = 392 tok vs 23.8k text tok: 61x, 21/21 right. 392x196 too small. Charts give no exact values: add a short computed text summary (min/max with dates, period means, outliers, change points)
 - exact number tables: restructure into a row x column grid (row label at both ends, column header top and bottom, banded rows, divider every 5 cols), then `--px 11`, regular not bold: 97-100% exact; 4.8x vs the same table as text, up to 17x vs the original csv (real Claude counts)
-- digits: keep <=8 characters per image token. Confirmed at n=90: mono 11px 97.8%. Denser fails whatever the layout: 10px, narrow or condensed fonts, no-space column zebra all 73-79%; bold or tight lines worse (30%). This caps exact-number images at ~4.8x vs the same table as text (real Claude counts)
+- digits: keep <=8 characters per image token. Confirmed at n=90: mono 11px 97.8%. Denser fails whatever the layout: 10px, narrow or condensed fonts, no-space column zebra all 73-79%; bold or tight lines worse (30%). This is why the 4.8x above is a cap
 - no check digits/letters per value: they get misread too (31%), and dense errors are mostly wrong cells or invented values, not single-digit slips
 - ask the reader to mark guesses "(estimate)": unflagged answers were 94% right; re-check flagged values in text
 - networks: send the edge list as text; diagram had equal accuracy but cost 0.14-1.2x
@@ -64,7 +64,7 @@
         if i%2==0 and 0<i<len(L)-1: d.rectangle([0,M+i*LH,W,M+(i+1)*LH-1],fill=232)
         d.text((M,M+i*LH),l,font=font,fill=0)
     for k in range(5,len(R[0])-1,5): x=int(M+(lw+k*vw)*cw+cw/2); d.line([x,0,x,H],fill=170)
-    os.makedirs(a.out,exist_ok=True); im.save(f"{a.out}/grid.png"); t=-(-W//28)*-(-H//28); txt=open(a.src).read()
+    os.makedirs(a.out,exist_ok=True); im.save(f"{a.out}/grid.png"); t=-(-W//28)*-(-H//28); txt=open(a.src,encoding="utf-8").read()
     print(f"{a.out}/grid.png {W}x{H} ~{t} image tokens; {len(txt)/t:.1f} chars per image token (keep <=8; split wide grids)"); raise SystemExit
 text=open(a.src,encoding="utf-8").read(); raw=[p for p in text.split("\n") if p.strip()]
 # width = 90th-percentile line length (outliers like long headers get wrapped, not paid for in every row)
```

I didn't remove the repeats in other notes: `sutra-glyph.md` is the page `VAULT.md:15` assigns to image and chart forms, so the copies belong in `longrun.md` and `ops-lean.md`. Those two are outside this note, as is the 392 vs 395 / 23.8k vs 22,003 chart mismatch. `skills.lang` installs vault pages as `SKILL.md` byte for byte (`install.py:40`), so any edit here reaches every repo where the skill is installed or reinstalled.

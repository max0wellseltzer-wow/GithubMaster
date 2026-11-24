---
name: "sutra-glyph"
description: "Send long text, number tables or datasets to Claude as dense images or charts for ~2.5-55x fewer tokens, with tested safety limits. Use for /sutra glyph, \"send this as an image to save tokens\", or when the user wants to paste a long document, register, log, table or dataset into a chat cheaply."
---

# sutra-glyph

Claude bills an image by area: ceil(w/28)*ceil(h/28) tokens (+3 per image; confirmed with the count_tokens API), whatever text it holds. Pack text into pixels, but stay legible.
Real Claude text counts vs glyph.py's o200k estimate: prose/markdown ~1.47x higher (images save ~1.5x more than the ratio line says), digits ~0.9x (images save slightly less).

## Steps
1 Repetitive records (rows of the same fields)? Restructure losslessly into a `|` table, header line naming columns + units + abbreviations. Verify by rebuilding every field from the table. Tested: -60% tokens as text alone.
2 Write the script below to `glyph.py` and run `python3 glyph.py <file>` (13px monospace; `--px 8` for plain prose; number tables: save as csv with header row + label column and run `--grid --px 11`).
3 Read its ratio line. <=2.5 text tokens per image token = tested safe; above -> bigger --px. Below 1.2 -> just paste text. (The ratio line uses o200k; in real Claude tokens the same limit is ~3.96, so real savings are 35-54% larger than it prints.)
4 Open a page to confirm legibility.
5 Tell the user: attach the PNGs and say what they are; type any number, code or decision they will act on as text too; ask Claude to quote the exact row when it matters.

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

## Numbers and the shape of data (tested 2026-11-18, ~105 fresh readers, experiments/beyond_text)
- shape questions (trend, spikes, level shifts, cycles, hot spots, clusters): send a chart, not numbers. 784x392 line chart = 392 tok vs 23.8k text tok: 61x, 21/21 right. 392x196 too small. Charts give no exact values: add a short computed text summary (min/max with dates, period means, outliers, change points)
- exact number tables: restructure into a row x column grid (row label at both ends, column header top and bottom, banded rows, divider every 5 cols), then `--px 11`, regular not bold: 97-100% exact; 4.8x vs the same table as text, up to 17x vs the original csv (real Claude counts)
- digits: keep <=8 characters per image token. Confirmed at n=90: mono 11px 97.8%. Denser fails whatever the layout: 10px, narrow or condensed fonts, no-space column zebra all 73-79%; bold or tight lines worse (30%). This caps exact-number images at ~4.8x vs the same table as text (real Claude counts)
- no check digits/letters per value: they get misread too (31%), and dense errors are mostly wrong cells or invented values, not single-digit slips
- ask the reader to mark guesses "(estimate)": unflagged answers were 94% right; re-check flagged values in text
- networks: send the edge list as text; diagram had equal accuracy but cost 0.14-1.2x
- never: QR codes (0/3 decoded), colour-coded bits (max 4 bits per patch, plain text ~5 bits per token), heatmaps for exact values

## glyph.py
```python
#!/usr/bin/env python3
"""glyph: render text into PNG page(s) Claude reads for fewer tokens. Cost = ceil(w/28)*ceil(h/28) tokens.
Best: first restructure repetitive records into a table with a header legend (lossless), then render it.
Usage: python3 glyph.py input.txt [--px 13] [--out dir]   (monospace; width shrinks to fit the longest line)
Tested: table 13px 513x1036 = 703 tokens, 25/25 facts (5.7x proxy, 8.8x real); prose 8px full page 25/25 (2.6x).
Fails: > ~2.5 text tokens per image token, fonts <= 7px, cropped-short canvases."""
import argparse, os, textwrap
from PIL import Image, ImageDraw, ImageFont
ap=argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("--px",type=int,default=13); ap.add_argument("--out",default="glyph_out")
ap.add_argument("--grid",action="store_true",help="input is csv: header row + label column; renders the tested number grid")
a=ap.parse_args()
MONO=["/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf","/System/Library/Fonts/Menlo.ttc","C:/Windows/Fonts/consola.ttf"]
font=next((ImageFont.truetype(f,a.px) for f in MONO if os.path.exists(f)),None) or ImageFont.load_default()
M=8; LH=int(a.px*1.2); cw=font.getlength("M"); maxcols=int((1092-2*M)/cw)
if a.grid:  # tested layout: row label both ends, header top+bottom, banded rows, divider every 5 columns, line height 1.25
    import csv; R=[r for r in csv.reader(open(a.src,encoding="utf-8")) if r]; lw=max(len(r[0]) for r in R)+1; vw=max(len(x) for r in R for x in r[1:])+2
    fmt=lambda r: r[0].ljust(lw)+"".join(x.rjust(vw) for x in r[1:])+" "+r[0]
    L=[fmt(R[0])]+[fmt(r) for r in R[1:]]+[fmt(R[0])]; LH=round(a.px*1.25); W=int(len(L[0])*cw)+2*M; H=len(L)*LH+2*M
    im=Image.new("L",(W,H),255); d=ImageDraw.Draw(im)
    for i,l in enumerate(L):
        if i%2==0 and 0<i<len(L)-1: d.rectangle([0,M+i*LH,W,M+(i+1)*LH-1],fill=232)
        d.text((M,M+i*LH),l,font=font,fill=0)
    for k in range(5,len(R[0])-1,5): x=int(M+(lw+k*vw)*cw+cw/2); d.line([x,0,x,H],fill=170)
    os.makedirs(a.out,exist_ok=True); im.save(f"{a.out}/grid.png"); t=-(-W//28)*-(-H//28); txt=open(a.src).read()
    print(f"{a.out}/grid.png {W}x{H} ~{t} image tokens; {len(txt)/t:.1f} chars per image token (keep <=8; split wide grids)"); raise SystemExit
text=open(a.src,encoding="utf-8").read(); raw=[p for p in text.split("\n") if p.strip()]
# width = 90th-percentile line length (outliers like long headers get wrapped, not paid for in every row)
cols=min(maxcols,sorted(len(p) for p in raw)[int(len(raw)*0.9)] if len(raw)>3 else maxcols)
lines=[]
for p in raw: lines+=textwrap.wrap(p,cols)
W=int(max(font.getlength(l) for l in lines))+2*M; per=(1092-2*M)//LH
np_=-(-len(lines)//per); per=-(-len(lines)//np_)  # balance pages: no tiny trailing page
os.makedirs(a.out,exist_ok=True); total=0
for n in range(0,len(lines),per):
    pg=lines[n:n+per]; H=2*M+len(pg)*LH; im=Image.new("L",(W,H),255); d=ImageDraw.Draw(im)
    for i,l in enumerate(pg): d.text((M,M+i*LH),l,font=font,fill=0)
    f=f"{a.out}/page{n//per+1}.png"; im.save(f); t=-(-W//28)*-(-H//28); total+=t; print(f,f"{W}x{H} ~{t} image tokens")
try:
    import tiktoken; est=len(tiktoken.get_encoding("o200k_base").encode(text))  # real Claude counts prose ~1.47x and digits ~0.9x of o200k: real saving larger for prose, slightly smaller for digits
except Exception: est=len(text)/3.2
r=est/total
print(f"total ~{total} image tokens vs ~{est:.0f} text tokens (rough); ratio {r:.1f} text tok per image tok")
cpt=len(text)/total; dig=sum(c.isdigit() for c in text)/max(1,len(text))
if r>2.5 and dig<=0.3: print("WARNING: ratio > 2.5 - misreads likely. Use bigger --px or keep exact values in text.")
if r<1.2: print("NOTE: little saving - just paste the text.")
print(f"{cpt:.1f} chars per image token, {dig:.0%} digits")
if dig>0.3 and cpt>8: print("WARNING: digit-heavy and > 8 chars per image token - single-digit misreads likely. Use a bigger --px.")
```
#!/usr/bin/env python3
"""glyph: render text into PNG page(s) Claude reads for fewer tokens. Cost = ceil(w/28)*ceil(h/28) tokens.
Best: first restructure repetitive records into a table with a header legend (lossless), then render it.
Usage: python3 glyph.py input.txt [--px 13] [--out dir]   (monospace; width shrinks to fit the longest line)
Tested: table 13px 513x1036 = 703 tokens, 25/25 facts (5.7x proxy, 8.8x real); prose 8px full page 25/25 (2.6x).
Fails: > ~2.5 text tokens per image token, fonts <= 7px, cropped-short canvases."""
import argparse, os, sys, textwrap
try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    sys.exit("glyph needs Pillow to draw: python -m pip install pillow. Until then, read the text file itself.")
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

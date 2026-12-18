#!/usr/bin/env python3
"""Regex search with context. usage: find.py PATTERN [FILE] [-C N=20] [-m MAXHITS=10] [-i]
Hits within the context of an earlier hit are merged. stdin if no FILE."""
import re, sys
def main(a):
    if not a or "-h" in a or "--help" in a:
        print(__doc__); return
    ctx, mx, fl, pos = 20, 10, 0, []
    i = 0
    while i < len(a):
        if a[i] == "-C": ctx = int(a[i+1]); i += 1
        elif a[i] == "-m": mx = int(a[i+1]); i += 1
        elif a[i] == "-i": fl = re.I
        else: pos.append(a[i])
        i += 1
    rx = re.compile(pos[0], fl)
    lines = (open(pos[1], encoding="utf-8", errors="replace") if len(pos) > 1 else sys.stdin).read().split("\n")
    hits = [k for k, l in enumerate(lines) if rx.search(l)]
    print(f"-- {len(hits)} matching lines")
    last = -1; shown = 0
    for h in hits:
        if h <= last: continue
        if shown >= mx:
            print(f"-- stopped at {mx} hits; narrow the pattern"); break
        lo, hi = max(0, h-ctx), min(len(lines), h+ctx+1)
        print(f"==== hit at line {h+1}")
        for k in range(lo, hi):
            print(f"{k+1}{'>' if k == h else ':'} {lines[k]}")
        last = hi-1; shown += 1
main(sys.argv[1:])

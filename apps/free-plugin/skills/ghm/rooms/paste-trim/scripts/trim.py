#!/usr/bin/env python3
"""Shrink logs: strip ANSI, collapse repeated lines, keep N lines around error words.
usage: trim.py [FILE] [-C N=3] [-w extra,words]   (stdin if no FILE)
Output: kept lines with original line numbers; gaps marked."""
import re, sys
ANSI = re.compile(r'\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b\][^\x07]*\x07')
WORDS = "error fail fatal exception traceback panic denied refused timeout cannot unable assert warn critical segfault"
def main(a):
    if "-h" in a or "--help" in a:
        print(__doc__); return
    ctx, words, pos, i = 3, WORDS.split(), [], 0
    while i < len(a):
        if a[i] == "-C": ctx = int(a[i+1]); i += 1
        elif a[i] == "-w": words += a[i+1].split(","); i += 1
        else: pos.append(a[i])
        i += 1
    raw = (open(pos[0], encoding="utf-8", errors="replace") if pos else sys.stdin).read()
    raw = ANSI.sub("", raw).replace("\r", "\n")
    src = raw.split("\n")
    # collapse consecutive identical lines
    ded = []
    for n, l in enumerate(src, 1):
        l = l.rstrip()
        if ded and ded[-1][1] == l: ded[-1][2] += 1
        else: ded.append([n, l, 1])
    rx = re.compile("|".join(map(re.escape, words)), re.I)
    keep = set()
    for k, (_, l, _) in enumerate(ded):
        if rx.search(l): keep.update(range(max(0, k-ctx), min(len(ded), k+ctx+1)))
    if not keep:  # nothing matched: head and tail
        keep = set(range(min(10, len(ded)))) | set(range(max(0, len(ded)-10), len(ded)))
    prev = -1
    for k in sorted(keep):
        if k != prev+1: print(f"   ... [{k-prev-1} lines skipped]")
        n, l, c = ded[k]
        print(f"{n}: {l}" + (f"  (x{c})" if c > 1 else ""))
        prev = k
    if prev < len(ded)-1: print(f"   ... [{len(ded)-1-prev} lines skipped]")
    print(f"-- {len(src)} lines in, {len(keep)} shown", file=sys.stderr)
main(sys.argv[1:])

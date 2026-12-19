#!/usr/bin/env python3
"""Pack the best sections of a notes file for a question, within a token budget.
usage: pack.py FILE "question words" [-t TOKENS=1500]
Splits on markdown headings (or blank-line blocks), scores by word hits (heading hits x3),
prints best sections in file order with line numbers. ~4 chars = 1 token."""
import re, sys
STOP = set("the a an of to in is it and or for on with what how why when do does i my me we you be are was this that at as by from".split())
def main(a):
    if len(a) < 2 or "-h" in a or "--help" in a:
        print(__doc__); return
    budget, pos, i = 1500, [], 0
    while i < len(a):
        if a[i] == "-t": budget = int(a[i+1]); i += 1
        else: pos.append(a[i])
        i += 1
    lines = open(pos[0], encoding="utf-8", errors="replace").read().split("\n")
    q = {w for w in re.findall(r'\w+', pos[1].lower()) if w not in STOP and len(w) > 1}
    secs, cur = [], None
    for n, l in enumerate(lines, 1):
        if re.match(r'#{1,6}\s', l) or cur is None:
            cur = {"start": n, "head": l, "body": []}; secs.append(cur)
        cur["body"].append(l)
    if len(secs) == 1:  # no headings: blocks
        secs, cur, n0 = [], None, 0
        for n, l in enumerate(lines, 1):
            if cur is None or (not l.strip() and cur["body"] and cur["body"][-1].strip() and len(cur["body"]) > 12):
                cur = {"start": n, "head": l, "body": []}; secs.append(cur)
            cur["body"].append(l)
    for s in secs:
        hw = set(re.findall(r'\w+', s["head"].lower())); bw = re.findall(r'\w+', "\n".join(s["body"]).lower())
        s["score"] = 3*len(q & hw) + sum(1 for w in bw if w in q) / (1 + len(bw)/200)
    chosen, used = [], 0
    for s in sorted(secs, key=lambda s: -s["score"]):
        if s["score"] <= 0: break
        txt = "\n".join(s["body"]); t = len(txt)//4 + 1
        if used + t > budget:
            if used == 0: txt = txt[:budget*4]; t = budget
            else: continue
        chosen.append((s, txt)); used += t
    if not chosen:
        print("-- no section matches; try other words or run big-file-reading outline"); return
    for s, txt in sorted(chosen, key=lambda c: c[0]["start"]):
        print(f"==== from line {s['start']} (score {s['score']:.1f})\n{txt}")
    print(f"-- {len(chosen)} of {len(secs)} sections, ~{used} tokens", file=sys.stderr)
main(sys.argv[1:])

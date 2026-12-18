#!/usr/bin/env python3
"""Print the skeleton of a JSON file: keys, types, list lengths, one sample item.
usage: json_skeleton.py [FILE] [-d DEPTH=6]   (stdin if no FILE)"""
import json, sys
def sk(v, d, mx):
    if isinstance(v, dict):
        if d >= mx: return f"{{...{len(v)} keys}}"
        return {k: sk(x, d+1, mx) for k, x in v.items()}
    if isinstance(v, list):
        if not v: return "[]"
        if d >= mx: return f"[...{len(v)} items]"
        types = {type(x).__name__ for x in v}
        return [f"<{len(v)} items, types: {','.join(sorted(types))}>", sk(v[0], d+1, mx)]
    if isinstance(v, str): return f"str({len(v)})" if len(v) > 30 else repr(v)
    return v if v is None or isinstance(v, bool) else type(v).__name__ + f"={v}"
def main(a):
    if "-h" in a or "--help" in a:
        print(__doc__); return
    mx, pos, i = 6, [], 0
    while i < len(a):
        if a[i] == "-d": mx = int(a[i+1]); i += 1
        else: pos.append(a[i])
        i += 1
    data = json.load(open(pos[0], encoding="utf-8") if pos else sys.stdin)
    print(json.dumps(sk(data, 0, mx), indent=1))
main(sys.argv[1:])

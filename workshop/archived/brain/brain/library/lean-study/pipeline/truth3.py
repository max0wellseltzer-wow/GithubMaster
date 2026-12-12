"""truth3.py: restarts, repeat Writes, hook blocks, and where a proxied thinking block goes. Reads only. usage: python truth3.py <scratchpad>"""
import glob, json, os, re, sys
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, r"C:\Autotrade\tools")
from cost_truth import ROOT, TS, finish, prices, scan_file, simulate
sp = sys.argv[1]
print("A. THINKING IN THE NEXT REQUEST (proxy)")
for p in sorted(glob.glob(sp + "/proxy3/request*.json")):
    d = json.load(open(p, encoding="utf-8"))
    bl = []
    for m in d["messages"]:
        if m["role"] == "assistant":
            bl += [(b.get("type"), len(json.dumps(b))) for b in (m["content"] if isinstance(m["content"], list) else [])]
    print(" ", os.path.basename(p), "assistant blocks sent back:", bl)
for l in open(sp + "/proxy3/calls.jsonl", encoding="utf-8"):
    r = json.loads(l)
    if r.get("usage"):
        print("  call msgs", r.get("messages"), "chars", r.get("messages_chars"), "last usage", r["usage"][-1][:110])
since = TS("2026-10-24T00:00:00+00:00")
files, writes, blocks, wsize = [], defaultdict(list), Counter(), Counter()
pat = re.compile(r"(blocked[^\"\\]{0,70}|hook error[^\"\\]{0,10}\[?[^\]\"]{0,70})")
for f in ROOT.rglob("*.jsonl"):
    if f.stat().st_mtime < since:
        continue
    sub = "subagents" in str(f)
    reps = scan_file(f, since, 1e12)
    if not reps:
        continue
    finish(reps, sub)
    files.append({"reps": reps, "sub": sub, "sid": f.stem})
    with f.open(encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if '"name":"Write"' in line or '"name": "Write"' in line:
                try:
                    for b in json.loads(line)["message"]["content"]:
                        if isinstance(b, dict) and b.get("name") == "Write":
                            inp = b.get("input") or {}
                            n = len(inp.get("content") or "")
                            writes[(f.stem, inp.get("file_path"))].append(n)
                            wsize[os.path.splitext(inp.get("file_path") or "")[1][:6]] += n
                except (ValueError, KeyError, TypeError):
                    pass
            if '"is_error":true' in line or '"is_error": true' in line:
                m = pat.search(line)
                if m:
                    blocks[re.sub(r"\s+", " ", m.group(1))[:80]] += 1
print("B. WRITE TOOL: first writes against rewrites of the same path in one session")
first = sum(v[0] for v in writes.values())
again = sum(sum(v[1:]) for v in writes.values())
print(f"  files {len(writes)}  first-write chars {first/1e6:.2f}M  rewrite chars {again/1e6:.2f}M  ({100*again/max(first+again,1):.0f}% of Write text is a rewrite)")
print("  by type:", " ".join(f"{k or 'none'}:{v/1e6:.1f}M" for k, v in wsize.most_common(8)))
top = sorted(writes.items(), key=lambda kv: -sum(kv[1]))[:5]
print("  biggest:", [(os.path.basename(k[1] or '?')[:30], len(v), sum(v) // 1000) for k, v in top])
print("C. HOOK BLOCKS, top reasons")
for k, v in blocks.most_common(7):
    print(f"  {v:4}  {k}")
print("D. RESTARTS INSIDE A MAIN SESSION: how big")
sizes = [r.ctx for f in files if not f["sub"] for i, r in enumerate(f["reps"]) if i and r.first]
b = Counter("under 30k" if s < 30000 else "30-50k" if s < 50000 else "50-80k" if s < 80000 else "80k+" for s in sizes)
print(f"  {len(sizes)} restarts, median {sorted(sizes)[len(sizes)//2]//1000}k:", dict(b))
c = sum(r.ctx * (prices(r)[2] if r.w1 >= r.w5 else prices(r)[1]) / 1e6 for f in files if not f["sub"] for i, r in enumerate(f["reps"]) if i and r.first and r.ctx >= 50000)
print(f"  the 50k+ ones cost ${c:.0f} just to write")
tot = sum(r.cost for f in files for r in f["reps"])
base = simulate(files)
print(f"  billed ${tot:.0f}, no-change run ${base:.0f}")
for size in (25000, 35000, 45000, 60000):
    print(f"  every restart at most {size//1000}k: saves {100*(base-simulate(files, restart=size))/base:+.1f}%")
late = TS("2026-10-31T05:05:00+00:00")
print("  since auto-compact went off (10-31 05:05Z), restarts in main:", sum(1 for f in files if not f["sub"] for i, r in enumerate(f["reps"]) if i and r.first and r.ts >= late))

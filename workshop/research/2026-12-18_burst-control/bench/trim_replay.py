"""Replay Bash results from transcripts through trim_pointer.shorten at several KEEP sizes; count bytes saved and
error lines lost (cut from the middle).  python -B trim_replay.py <transcript.jsonl> ..."""
import json, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../../.claude/hooks"))
import trim_pointer as tp
ERR = re.compile(r"Traceback|Error\b|error:|ERROR|FAILED|fatal:|Exception|panic:|No such file|denied", re.I)
outs = []
for p in sys.argv[1:]:
    calls = set()
    for line in open(p, encoding="utf-8"):
        c = (json.loads(line).get("message") or {}).get("content")
        if not isinstance(c, list): continue
        for b in c:
            if b.get("type") == "tool_use" and b.get("name") == "Bash": calls.add(b["id"])
            elif b.get("type") == "tool_result" and b.get("tool_use_id") in calls:
                o = b.get("content"); o = "\n".join(x.get("text", "") for x in o if isinstance(x, dict)) if isinstance(o, list) else str(o)
                outs.append(o)
tot = sum(tp.size(o) for o in outs)
print(f"{len(outs)} results, {tot} bytes, max {max(map(tp.size, outs))}, over 2000: {sum(tp.size(o)>2000 for o in outs)}")
for limit, keep in [(6000, 4000), (4000, 3000), (3000, 2000), (2000, 1500)]:
    os.environ["GHM_TRIM_KEEP"] = str(keep); after = lost = hit = 0
    for o in outs:
        if tp.size(o) <= limit or tp.test_run(o): after += tp.size(o); continue
        s = tp.shorten(o, "F"); after += tp.size(s); hit += 1
        kept = set(s.splitlines()); lost += sum(1 for l in o.splitlines() if ERR.search(l) and tp.cut(l) not in kept)
    print(f"LIMIT {limit} KEEP {keep}: trimmed {hit}, saved {tot-after} B ({100*(tot-after)/tot:.1f}%), error lines cut {lost}")
# variant: also keep middle lines that match ERR (cut to WIDE)
for limit, keep in [(4000, 3000), (3000, 2000), (2000, 1500)]:
    os.environ["GHM_TRIM_KEEP"] = str(keep); after = 0; real = 0
    for o in outs:
        if tp.size(o) <= limit or tp.test_run(o): after += tp.size(o); continue
        s = tp.shorten(o, "F"); kept = set(s.splitlines())
        extra = [tp.cut(l) for l in o.splitlines() if ERR.search(l) and tp.cut(l) not in kept]
        real += sum(1 for l in extra if re.match(r"\s*(Traceback|\w+Error:|fatal:|error:|FAILED)", l))
        after += tp.size(s) + sum(tp.size(l) + 1 for l in extra)
    print(f"keep-errors LIMIT {limit} KEEP {keep}: saved {tot-after} B ({100*(tot-after)/tot:.1f}%), real error lines among cut: {real}")

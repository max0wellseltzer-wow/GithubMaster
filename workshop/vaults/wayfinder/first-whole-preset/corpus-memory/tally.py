"""tally.py ANS.jsonl [HAND.json]: per arm: right (keyword, then with hand-checked overrides {"arm:i": true/false}),
tripwire (last question), median tokens read per question (input + cache read + cache write), output, list cost."""
import json, statistics, sys
rows = [json.loads(l) for l in open(sys.argv[1])]
hand = json.load(open(sys.argv[2])) if len(sys.argv) > 2 else {}
last = max(r["i"] for r in rows)
print("| Arm | Right (keyword) | Right (hand-checked) | Tripwire | Tokens read / question (median) | Output / q | Cost, all questions |")
print("|---|---|---|---|---|---|---|")
for arm in dict.fromkeys(r["arm"] for r in rows):
    rs = [r for r in rows if r["arm"] == arm]
    ok = [hand.get(f"{arm}:{r['i']}", r["ok"]) for r in rs]
    read = statistics.median(r["in"] + r["cr"] + r["cw"] for r in rs)
    trip = [r for r in rs if r["i"] == last][0]
    print(f"| {arm} | {sum(r['ok'] for r in rs)}/{len(rs)} | {sum(ok)}/{len(rs)} | {'right' if hand.get(f'{arm}:{last}', trip['ok']) else 'wrong'} "
          f"| {read:,.0f} | {statistics.median(r['out'] for r in rs):.0f} | ${sum(r['usd'] for r in rs):.4f} |")

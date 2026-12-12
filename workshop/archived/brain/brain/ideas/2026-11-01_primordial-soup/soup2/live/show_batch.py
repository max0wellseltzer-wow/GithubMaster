"""show_batch: print one banked batch for a living judge, compactly: name, reactor, object, lens, verify result per
command, nearest library matches with scores, description and steps. Reads only.
  python soup2/live/show_batch.py N
"""
import json, pathlib, sys
sys.stdout.reconfigure(encoding="utf8", errors="replace")
HERE = pathlib.Path(__file__).resolve().parents[2]
n = int(sys.argv[1])
d = json.loads((HERE / "batches" / f"{n:04d}.json").read_text(encoding="utf8"))
print(f"batch {n} writer {d.get('writer')} recipe {d['recipe'].get('recipe')} candidates {len(d['candidates'])}")
for i, c in enumerate(d["candidates"], 1):
    runs = ""
    try:
        chk = json.loads(c["check"].replace("'", '"')) if c["check"].startswith("{") else {}
    except ValueError:
        chk = {}
    for r in chk.get("runs", []):
        runs += f"\n    cmd: {r.get('cmd', '')[:150]} -> code {r.get('code')} lines {r.get('lines')}" + (f" err {r.get('err', '')[:120]}" if r.get("err") else "")
    for x in chk.get("refused", []):
        runs += f"\n    refused: {x}"
    print(f"\n[{i}] {c['name']} | {c['reactor']} | `{c['object']}` | lens {c['lens'].split('|')[0].strip()[:40]}")
    print(f"    verify {c['verified']} {c['format_fail'] or ''} near {c['near_score']:.1f}{' CLOSE' if c['near_flag'] else ''}{runs}")
    print(f"    matches: " + " || ".join(m[:120] for m in c["matches"]))
    print(f"    D: {c['d']}")
    for s in c["steps"]:
        print(f"    {s[:400]}")

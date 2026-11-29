import sys, json, statistics as st
from pathlib import Path
from datetime import datetime, timezone
sys.path.insert(0, r"C:\Autotrade\tools")
import cost_truth as ct
since = datetime(2026, 10, 24, tzinfo=timezone.utc).timestamp()
until = 9e12
NOTE = ("brain/handoffs", "brain\\handoffs", "brain\\\\handoffs", "Exact next step", "Read and continue from",
        "continued from a previous conversation")


def utexts(f, n=3):
    out = []
    for line in f.open(encoding="utf-8", errors="replace"):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        m = r.get("message") or {}
        if r.get("type") != "user" or m.get("role") != "user" or r.get("isSidechain"):
            continue
        c = m.get("content")
        if isinstance(c, str):
            c = [{"type": "text", "text": c}]
        for b in c or []:
            if isinstance(b, dict) and b.get("type") == "text" and b.get("text", "").strip():
                out.append(b["text"])
        if len(out) >= n:
            break
    return out[:n]


rows = {True: [], False: []}
for f in ct.ROOT.glob("*/*.jsonl"):
    try:
        reps = ct.scan_file(f, since, until)
    except Exception:
        continue
    if len(reps) < 11:
        continue
    reps.sort(key=lambda r: r.ts)
    ct.finish(reps, False)
    note = any(any(k in t for k in NOTE) for t in utexts(f))
    first = reps[:10]
    rd = sum(it[1] for r in first for it in r.items if it[0] in ("Read", "Bash")) / 4
    rows[note].append(dict(c1=reps[0].ctx, c5=reps[4].ctx, c10=reps[9].ctx, g=(reps[9].ctx - reps[0].ctx) / 9,
                           rd=rd, usd=sum(r.cost for r in first)))
out = []
for k, l in rows.items():
    out.append(f"{'started-from-note' if k else 'other'}: n={len(l)}")
    for key, lab in (("c1", "median ctx reply1"), ("c5", "median ctx reply5"), ("c10", "median ctx reply10"),
                     ("g", "median growth/reply (1->10)"), ("rd", "median Read+Bash tokens (chars/4) first 10"),
                     ("usd", "median list $ first 10")):
        if l:
            out.append(f"  {lab}: {st.median(x[key] for x in l):.2f}")
t = "\n".join(out)
print(t)
Path(sys.argv[1]).write_text(t + "\n\n--- script: b19_relearn.py ---\n" + Path(__file__).read_text(), encoding="utf-8")

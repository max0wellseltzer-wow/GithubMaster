"""goal_83: reply value. For each final assistant reply (main sessions; text, no tool call) followed directly by a typed message of Max:
 CORRECT  = next typed message matches a correction phrase (same list as goal_71, first 400 chars)
 ACT      = not correct, and (starts with an assent word, or <=6 words, or reply ends in a question and message <=25 words, or >=2 distinctive words (len>=5) shared with the reply, or >=15% of the message's distinctive words are in the reply)
 v1 of this rule (shared>=3, <=6 words with assent only, no question test) scored 6/15 on a hand sample (60% error, seed 11); this is v2, sample seed 12
 SUBJECT  = everything else (changed subject)
 END      = no typed message follows (not scored)
The rule is rough and labelled so. A 15-reply sample is printed for hand reading; verdicts in VERDICT.
usage: python goal_83.py"""
import re, random, statistics, collections
from lean_common import *
from goal_71_rules import CORR, ASSENT
VERDICT = {0:'ACT',1:'ACT',2:'CORRECT',3:'ACT',4:'CORRECT',5:'SUBJECT',6:'ACT',7:'ACT',8:'ACT',9:'SUBJECT',10:'ACT',11:'ACT',12:'ACT',13:'CORRECT',14:'ACT'}  # hand reading, seed 12, 2026-11-01
seqs = sequences()
cls = collections.defaultdict(list)
rows = []
def dw(s): return set(w for w in re.findall(r"[a-z0-9_]{5,}", s.lower()))
for sid, ev in seqs.items():
    for i, e in enumerate(ev):
        if not is_final(e): continue
        n = words(e["text"])
        nxt = ev[i + 1] if i + 1 < len(ev) else None
        if nxt is None or nxt["k"] != "u":
            cls["END"].append(n); continue
        t = nxt["text"]
        if t.strip().lower() == "handoff": continue
        if CORR.search(t[:400]): c = "CORRECT"
        else:
            a, b = dw(e["text"]), dw(t)
            sh = len(a & b)
            q = "?" in e["text"][-250:]
            if (words(t) <= 6 and ASSENT.match(t.strip())) or sh >= 2 or (b and sh / len(b) >= .15) or (q and words(t) <= 25) or ASSENT.match(t.strip()) or words(t) <= 6: c = "ACT"
            else: c = "SUBJECT"
        cls[c].append(n); rows.append((c, sid[:8], e["text"], t, e["usd"]))
out = ["goal 83 reply value (rule-based, rough; window 2026-10-18..2026-11-01; main sessions; words per final reply)"]
for c in ("ACT", "CORRECT", "SUBJECT", "END"):
    v = cls[c]
    if v: out.append(f"{c:8} n {len(v):5}  median words {statistics.median(v):6.0f}  mean {sum(v)/len(v):6.0f}")
tot = sum(len(cls[c]) for c in ("ACT", "CORRECT", "SUBJECT"))
out.append(f"scored (followed by typed message) {tot}: " + ", ".join(f"{c} {len(cls[c])/tot:.0%}" for c in ("ACT", "CORRECT", "SUBJECT")))
cost = collections.defaultdict(float)
for c, s, r, t, u in rows: cost[c] += u
out.append("list-price cost of the final-reply requests only: " + ", ".join(f"{c} ${v:.1f}" for c, v in cost.items()))
random.seed(12)
smp = random.sample(rows, 15)
out.append("")
out.append("SAMPLE of 15 scored replies (rule class, then reply tail and Max's next message, for hand check):")
ok = 0
for i, (c, s, r, t, u) in enumerate(smp):
    v = VERDICT.get(i)
    out.append(f"[{i}] rule={c} hand={'?' if v is None else v} {s}\n    REPLY({words(r)}w) ...{re.sub(chr(10), ' ', r[-220:])}\n    NEXT: {re.sub(chr(10), ' ', t[:220])}")
if VERDICT:
    agree = sum(1 for i, (c, *_) in enumerate(smp) if VERDICT.get(i) == c)
    out.append(f"rule error rate on sample: {len(smp)-agree}/{len(smp)}")
(EVID / "goal_83.txt").write_text("\n".join(out), encoding="utf-8")
print("\n".join(out))

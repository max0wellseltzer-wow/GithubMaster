"""goal_71: Max's own budget. Typed messages only (tool results, hooks, system reminders, skill injections, cross-session
messages, summaries excluded; a message that is exactly 'handoff' is counted apart because the mod may send it).
REPEAT (rule): typed msg (>=5 words) with word-set Jaccard >=0.5 against one of his previous 10 typed msgs in the same session,
  or (>=8 words) Jaccard >=0.6 against any earlier typed msg in another session (cross-session, >1 h after the match; within 1 h it is a fan-out and not counted).  CORRECTION (rule): starts with / contains a correction phrase.
Messages are ordered per session, sessions in extract order, so 'earlier' across sessions is approximate. Weeks are 7-day buckets from 2026-10-18. Mean words per assistant final reply = replies with text and no tool call, main sessions.
The 15-message samples of flagged rows are printed for hand reading; FP verdicts live in VERDICT (filled after reading).
usage: python goal_71.py"""
import re, random, collections, datetime
from lean_common import *
CORR = re.compile(r"\b(i told you|i said|i already|that'?s not|that is not|not what i|you didn'?t|you did not|you forgot|wrong|incorrect|"
                  r"why did you|why do we|stop (doing|being|making)|i asked|i never|again\b|you (still|keep)|still (not|doesn|broken)|"
                  r"do not do|didn'?t work|doesn'?t work|does not work|not working|you removed|no[,.!] )", re.I)
VERDICT = {"rep": {0: False, 1: True, 2: True, 3: False, 4: True, 5: False},   # read by hand 2026-11-01: 0,3,5 are confirmations / generic close-outs, not re-asks
           "cor": {0: True, 1: True, 2: True, 3: True, 4: True, 5: True, 6: True, 7: False, 8: True, 9: True, 10: True, 11: False, 12: True, 13: True, 14: False}}  # 7,11,14 matched a keyword but are plain instructions
seqs = sequences()
base = datetime.datetime(2026, 10, 18)


def week(ts):
    d = datetime.datetime.strptime(ts[:10], "%Y-%m-%d")
    return (d - base).days // 7


def toks(s):
    return set(re.findall(r"[a-z0-9']{3,}", s.lower()))


allprev = []
scripted = 0; fan = 0
SCRIPTED = ('Use the Read tool', 'You are optimizing')   # harness prompts from test runs, not typed by Max
typed = 0; hand = 0; per = collections.defaultdict(lambda: [0, 0, 0, 0])   # typed, repeats, corrections, handoff
reps, cors = [], []
fw = []   # words of final replies
fw_week = collections.defaultdict(list)
for sid, ev in seqs.items():
    prev = []
    for e in ev:
        if e["k"] == "a":
            if is_final(e):
                n = words(e["text"]); fw.append(n); fw_week[week(e["ts"])].append(n)
            continue
        t = e["text"]; w = week(e["ts"])
        if t.startswith(SCRIPTED): scripted += 1; continue
        if t.strip().lower() == "handoff":
            per[w][3] += 1; hand += 1; continue
        typed += 1; per[w][0] += 1
        ts_ = toks(t)
        hit = None
        if words(t) >= 5 and ts_:
            for p, pt in prev[-10:]:
                if p and len(ts_ & p) / len(ts_ | p) >= 0.5:
                    hit = "same-session"; mt = pt; break
            if not hit and words(t) >= 8:
                for p, pt, pts in allprev:
                    if len(ts_ & p) / len(ts_ | p) >= 0.6:
                        gap = (datetime.datetime.fromisoformat(e['ts'][:19]) - datetime.datetime.fromisoformat(pts[:19])).total_seconds()
                        hit = 'fanout' if abs(gap) < 3600 else 'cross-session'; mt = pt; break
        if hit == 'fanout':
            fan += 1
        elif hit:
            per[w][1] += 1; reps.append((sid[:8], hit + " | " + t[:110] + "  ==MATCHED== " + mt[:110]))
        prev.append((ts_, t)); allprev.append((ts_, t, e['ts']))
        if CORR.search(t[:400]):
            per[w][2] += 1; cors.append((sid[:8], t[:200]))
random.seed(7)
out = []
out.append("goal 71 Max's own budget (window 2026-10-18..2026-11-01; rule-based, false-positive rate from hand sample below)")
out.append(f"typed messages {typed} (plus {hand} that are exactly 'handoff', excluded as possibly mod-sent); sessions {len(seqs)}")
out.append("week bucket (0=10-18..24, 1=10-25..31, 2=11-01 only): typed / repeats / corrections / handoff-lines")
for w in sorted(per): out.append(f"  week {w}: {per[w]}")
out.append(f"same text sent to another session within 1 hour (fan-out, not counted as repeat): {fan}")
out.append(f"harness-scripted prompts excluded: {scripted}")
out.append(f"repeats flagged {len(reps)}, corrections flagged {len(cors)}")
out.append(f"assistant final replies {len(fw)}; mean words per final reply {sum(fw)/len(fw):.0f}; median {sorted(fw)[len(fw)//2]}")
for w in sorted(fw_week): out.append(f"  week {w}: n {len(fw_week[w])} mean {sum(fw_week[w])/len(fw_week[w]):.0f}")
out.append("")
for name, lst in (("rep", reps), ("cor", cors)):
    smp = random.sample(lst, min(15, len(lst)))
    out.append(f"SAMPLE of {len(smp)} flagged {name} (to read by hand):")
    for i, (s, t) in enumerate(smp):
        v = VERDICT.get(name, {}).get(i)
        out.append(f"  [{i}] {'?' if v is None else ('TRUE' if v else 'FALSE-POS')} {s} | {re.sub(chr(10), ' ', t)}")
    if VERDICT.get(name):
        fp = sum(1 for v in VERDICT[name].values() if not v)
        out.append(f"  false-positive rate for {name}: {fp}/{len(VERDICT[name])}")
pathlib_out = EVID / "goal_71.txt"
pathlib_out.write_text("\n".join(out), encoding="utf-8")
print("\n".join(out))

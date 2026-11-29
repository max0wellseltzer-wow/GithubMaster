"""pulse.py: the soup's vital signs, and a decline detector that fires long before 800 rows have passed.

  python pulse.py             vital signs per 100 decided rows; segments reset at every shuffle and judge change; CUSUM alarms
  python pulse.py verdict     go | shuffle | too few, for the rows since the current recipe began
  python pulse.py selftest    planted worlds: a flat stream alarms at most alpha + 3 s.e.; a 10-point fall is found at >= 80% power

Why it exists (EMERGENT_2026-11-05.md). forge2.quality() needed 800 decided rows after a shuffle before it could judge, no
shuffle in the ledger was ever followed by 800 rows, so the engine never steered itself: every shuffle was Max's hand.
A one-sided Bernoulli CUSUM on the same keep stream alarms on a sustained fall after roughly 100-250 rows, with a false
alarm rate set by simulation, not by feel.

What a window reports. keep: the keep rate. dup_share: deaths the judge called duplicate, the number that rose from 0.15
to 0.46 while the keep rate fell. fresh_share: rows whose object the soup had never used before. objects: distinct objects.
H_words: bits of entropy over the words in the candidates' names, which did not move (7.5-7.7 the whole run): the soup
ran out of jobs, not words. Pure stdlib; reads ledger.jsonl and shuffle_log.jsonl; writes nothing.
"""
from __future__ import annotations

import collections
import json
import math
import pathlib
import random
import sys

HERE = pathlib.Path(__file__).resolve().parent
LEDGER = HERE / "ledger.jsonl"
SHUFFLES = HERE / "shuffle_log.jsonl"
STATE = HERE / "shuffle.json"
FLOOR = 0.35          # forge2.FLOOR, Max's floor of 2026-11-02
BASE = 100            # rows that set p0 after a reset
K = 0.05              # half the fall we care about: a 10-point drop in keep rate
ALPHA = 0.05


def jl(p):
    return [json.loads(x) for x in p.read_text(encoding="utf8").splitlines() if x.strip()] if p.exists() else []


def decided(rows):
    return [r for r in rows if r.get("fate")]


def entropy(counter):
    n = sum(counter.values())
    return 0.0 if not n else -sum(c / n * math.log2(c / n) for c in counter.values())


def vitals(rows, window=100):
    """One dict per window of decided rows, in order of birth."""
    rows = decided(rows)
    seen = set()
    out = []
    for i in range(0, len(rows), window):
        w = rows[i:i + window]
        fresh = 0
        for r in w:
            if r.get("object") not in seen:
                fresh += 1
                seen.add(r.get("object"))
        words = collections.Counter(x for r in w for x in str(r.get("name", "")).split("-") if x)
        judge = collections.Counter(r.get("judge", "auto") for r in w).most_common(1)[0][0]
        out.append(dict(start=i, n=len(w), judge=judge,
                        keep=round(sum(r["fate"] == "kept" for r in w) / len(w), 3),
                        dup_share=round(sum(r.get("why") == "duplicate" for r in w) / len(w), 3),
                        fresh_share=round(fresh / len(w), 3),
                        objects=len({r.get("object") for r in w}),
                        H_words=round(entropy(words), 2)))
    return out


def cusum(xs, p0, k=K, h=3.0):
    """Index of the first alarm of a one-sided CUSUM for a FALL in a Bernoulli rate, or None.
    S_t = max(0, S_{t-1} + (p0 - k) - x_t): drifts down by k while the rate holds, climbs once it sits below p0 - k."""
    s = 0.0
    for i, x in enumerate(xs):
        s = max(0.0, s + (p0 - k) - x)
        if s > h:
            return i
    return None


def threshold(p0, n, alpha=ALPHA, sims=300, seed=0, k=K):
    """Smallest h (on a 0.25 grid) whose false-alarm rate on `sims` flat Bernoulli(p0) streams of length n is <= alpha."""
    rng = random.Random(seed)
    streams = [[1 if rng.random() < p0 else 0 for _ in range(n)] for _ in range(sims)]
    h = 0.5
    while h < 20:
        if sum(cusum(s, p0, k, h) is not None for s in streams) / sims <= alpha:
            return h
        h += 0.25
    return h


def standing(log):
    """Shuffles that stood: an 'undone' row cancels the most recent shuffle of that number before it (shuffle 1 was undone
    on 2026-11-02 for firing on too short a window, then re-issued; only the re-issue counts)."""
    out = []
    for s in log:
        if "undone" in s:
            for i in range(len(out) - 1, -1, -1):
                if out[i].get("n") == s["undone"]:
                    out.pop(i)
                    break
        elif "n" in s and "recipe" in s and "change" not in s:  # an added or retired parallel recipe (2026-11-07) replaces nothing
            out.append(s)
    return out


def resets(rows, log=None):
    """Row indexes (into decided rows) where a new segment starts: every shuffle that stood, every judge change."""
    rows = decided(rows)
    at = {0}
    for s in standing(jl(SHUFFLES) if log is None else log):
        if 0 < s["at"] < len(rows):
            at.add(s["at"])
    for i in range(1, len(rows)):
        if rows[i].get("judge", "auto") != rows[i - 1].get("judge", "auto"):
            at.add(i)
    return sorted(at)


def judge_segment(seg):
    """For one segment of decided rows: p0 from its first BASE rows, CUSUM over the rest. Returns a dict."""
    if len(seg) < BASE + 50:
        return dict(n=len(seg), verdict="too few", p0=None, alarm=None, h=None)
    base = seg[:BASE]
    p0 = sum(r["fate"] == "kept" for r in base) / BASE
    rest = [1 if r["fate"] == "kept" else 0 for r in seg[BASE:]]
    h = threshold(p0, max(len(rest), 150))
    a = cusum(rest, p0, K, h)
    tail = seg[-100:]
    low = sum(r["fate"] == "kept" for r in tail) / len(tail) < FLOOR
    return dict(n=len(seg), p0=round(p0, 3), h=h, alarm=None if a is None else BASE + a,
                verdict="shuffle" if (a is not None or low) else "go", under_floor=low)


def report(rows=None):
    rows = decided(jl(LEDGER) if rows is None else rows)
    L = ["start  n   judge   keep  dup_share  fresh  objects  H_words"]
    for v in vitals(rows):
        L.append(f"{v['start']:5d} {v['n']:3d}  {v['judge']:6s}  {v['keep']:.2f}  {v['dup_share']:.2f}       {v['fresh_share']:.2f}   {v['objects']:3d}      {v['H_words']:.2f}")
    cuts = resets(rows) + [len(rows)]
    L.append("")
    L.append("segments (reset at each shuffle that stood, and at each judge change); the old rule needed 800 rows before it could speak")
    for a, b in zip(cuts, cuts[1:]):
        j = judge_segment(rows[a:b])
        where = f"alarm at row {a + j['alarm']} ({j['alarm']} rows after the reset)" if j.get("alarm") is not None else "no alarm"
        L.append(f"  rows [{a},{b}) n={j['n']} judge={rows[a].get('judge', 'auto')}: p0={j['p0']} h={j['h']} -> {j['verdict']}; {where}; old rule: {'could judge' if j['n'] >= 800 else 'silent'}")
    return "\n".join(L)


def verdict(rows=None):
    """What pulse says about the rows since the current recipe began (shuffle.json 'at'), or the last judge change if later."""
    rows = decided(jl(LEDGER) if rows is None else rows)
    st = json.loads(STATE.read_text(encoding="utf8")) if STATE.exists() else {"at": 0}
    start = max([st.get("at", 0)] + [c for c in resets(rows) if c >= st.get("at", 0)]) if rows else 0
    j = judge_segment(rows[start:])
    return dict(since=start, **j)


def selftest():
    rng = random.Random(7)
    ok = {}
    p0, sims, n = 0.6, 200, 400
    h = threshold(p0, n, ALPHA, sims=300, seed=1)
    flat = [[1 if rng.random() < p0 else 0 for _ in range(n)] for _ in range(sims)]
    fa = sum(cusum(s, p0, K, h) is not None for s in flat) / sims
    se = math.sqrt(ALPHA * (1 - ALPHA) / sims)
    ok[f"flat world: false alarms {fa:.3f} <= alpha + 3 s.e. ({ALPHA + 3 * se:.3f}) at h={h}"] = fa <= ALPHA + 3 * se
    fall = [[1 if rng.random() < (p0 if i < 100 else p0 - 0.10) else 0 for i in range(n)] for _ in range(sims)]
    hits = [cusum(s, p0, K, h) for s in fall]
    power = sum(a is not None for a in hits) / sims
    delay = sorted(a - 100 for a in hits if a is not None)
    ok[f"planted 10-point fall at row 100: found at {power:.2f} power (>= 0.80), median delay {delay[len(delay) // 2] if delay else 'n/a'} rows"] = power >= 0.80
    ok["the detector can fail: h=0 alarms on nearly every flat stream"] = sum(cusum(s, p0, K, 0.0) is not None for s in flat) / sims > 0.9
    fake = [dict(name=f"a-{i % 7}-b", fate="kept" if i % 3 else "dead", why="" if i % 3 else "duplicate", object=f"o{i % 5}", judge="auto") for i in range(200)]
    v = vitals(fake)
    ok["vitals: dup_share counts duplicate deaths (67/200 -> 0.34, 0.33)"] = [x["dup_share"] for x in v] == [0.34, 0.33]
    ok["vitals: fresh_share is 1.0 only for the first sight of each object"] = v[0]["fresh_share"] == 0.05 and v[1]["fresh_share"] == 0.0
    seg = [dict(fate="kept" if rng.random() < 0.6 else "dead") for _ in range(400)] + [dict(fate="kept" if rng.random() < 0.3 else "dead") for _ in range(300)]
    j = judge_segment(seg)
    ok[f"a segment that falls from 0.6 to 0.3 after 400 rows: verdict {j['verdict']}, alarm at row {j['alarm']}"] = j["verdict"] == "shuffle" and j["alarm"] is not None and 400 <= j["alarm"] <= 600
    ok["a segment of 120 rows is 'too few' rather than a guess"] = judge_segment(seg[:120])["verdict"] == "too few"
    jumped = [dict(fate="kept", judge="auto")] * 150 + [dict(fate="dead", judge="living")] * 150
    ok["a judge change starts a new segment instead of an alarm"] = resets(jumped, log=[]) == [0, 150]
    log = [dict(n=1, at=50, recipe=["a"]), dict(undone=1), dict(n=1, at=80, recipe=["b"]), dict(n=2, at=120, recipe=["c"])]
    ok["an undone shuffle is not a reset; its re-issue is"] = resets(jumped, log=log) == [0, 80, 120, 150]
    log += [dict(n=2, at=140, parallel=[{"name": "x"}], change="added x")]
    ok["a parallel recipe added beside the main one is not a reset"] = resets(jumped, log=log) == [0, 80, 120, 150]
    for k, v_ in ok.items():
        print(("PASS " if v_ else "FAIL ") + k)
    print("SELFTEST " + ("PASS" if all(ok.values()) else f"FAIL ({sum(not v for v in ok.values())})"))
    return all(ok.values())


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "selftest":
        sys.exit(0 if selftest() else 1)
    if a and a[0] == "verdict":
        print(json.dumps(verdict()))
    else:
        print(report())

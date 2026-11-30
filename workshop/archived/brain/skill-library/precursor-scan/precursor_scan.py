"""precursor_scan - start from the big OUTCOMES and look back at what fired before them (backs the precursor-scan
skill; event-stacking reversed).

event-stacking asks "the signal fired - what followed?". precursor-scan starts at the other end: take the largest
outcomes (top and/or bottom q tail of e.g. returns), look back k bars from each, and ask which signals fired there
more often than they fire in an ordinary k-bar window.

    p_event = P(signal fired in [e-k, e-1] | e is a tail event)        (bar e itself excluded: no same-bar credit)
    base    = P(signal fired in [t-k, t-1]) over every bar t
    lift    = p_event / base

Overlap: tail events cluster, and one signal firing before a burst of 3 big bars would count 3 times. Events are
DECLUSTERED first - an event within k bars after a kept event is dropped - so each look-back window is distinct.
Null: the signal is circularly shifted by a random offset (its own clustering and rate are kept, only its timing
against the outcomes is broken); p = (1 + #shifts with p_event >= observed) / (1 + shifts). CI on the lift:
bootstrap over the declustered events. Many signals -> Benjamini-Hochberg (fdr-control) across them.

Every row is labelled HYPOTHESIS-ONLY. Conditioning on the outcome is hindsight: the scan picks the window AFTER
seeing the answer. A precursor found here must be pre-registered and then tested forward from the signal side
(event-stacking, forward-score) before anyone believes it.

    from precursor_scan import scan, report
    rep = scan(returns, {"vol_spike": [..bools..], "gap_up": [...]}, q=0.05, side="top", k=5)
    print(report(rep))
    python precursor_scan.py --selftest
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "fdr-control"))
from fdr import benjamini_hochberg  # noqa: E402

LABEL = "HYPOTHESIS-ONLY"


def tail_events(outcomes, q=0.05, side="top"):
    """Indices in the top / bottom / both q tail of the outcomes (ties at the cutoff included)."""
    if not 0 < q < .5:
        raise ValueError("q must be in (0, 0.5)")
    vals = sorted(v for v in outcomes if v is not None)
    m = max(1, int(round(q * len(vals))))
    hi, lo = vals[-m], vals[m - 1]
    pick = {"top": lambda v: v >= hi, "bottom": lambda v: v <= lo, "both": lambda v: v >= hi or v <= lo}
    if side not in pick:
        raise ValueError("side must be top, bottom or both")
    return [i for i, v in enumerate(outcomes) if v is not None and pick[side](v)]


def decluster(events, k):
    """Keep an event only if it is more than k bars after the last KEPT event (distinct look-back windows)."""
    kept = []
    for e in sorted(events):
        if not kept or e - kept[-1] > k:
            kept.append(e)
    return kept


def _fired_before(sig, k):
    """fb[t] = any(sig[t-k .. t-1]), computed circularly (so circular shifts of sig shift fb)."""
    n = len(sig)
    c = [0]
    for t in range(2 * n):
        c.append(c[-1] + (1 if sig[t % n] else 0))
    return [c[t + n] - c[t + n - k] > 0 for t in range(n)]


def scan(outcomes, signals: dict, q=0.05, side="top", k=5, shifts=500, boots=500, fdr_q=0.10,
         seed="precursor_scan") -> dict:
    n = len(outcomes)
    if n < 10 * k:
        raise ValueError("series too short for this look-back")
    for name, s in signals.items():
        if len(s) != n:
            raise ValueError(f"signal {name!r} has length {len(s)}, outcomes have {n}")
    raw = [e for e in tail_events(outcomes, q, side) if e >= k]
    events = decluster(raw, k)
    if len(events) < 5:
        raise ValueError(f"only {len(events)} distinct tail events - too few to scan")
    rng = random.Random(f"{seed}/{q}/{side}/{k}")
    offsets = [rng.randrange(k + 1, n - k) for _ in range(shifts)]
    rows = []
    for name, s in signals.items():
        fb = _fired_before([bool(v) for v in s], k)
        base = sum(fb[t] for t in range(k, n)) / (n - k)
        hits = [fb[e] for e in events]
        p_ev = sum(hits) / len(events)
        raw_hits = sum(fb[e] for e in raw)
        if base == 0:
            rows.append({"signal": name, "label": LABEL, "base": 0.0, "p_event": p_ev, "lift": None, "p": 1.0,
                         "ci95": (None, None), "hits": sum(hits), "raw_hits": raw_hits})
            continue
        ge = sum(sum(fb[(e - o) % n] for e in events) / len(events) >= p_ev for o in offsets)
        bl = sorted(sum(hits[rng.randrange(len(hits))] for _ in hits) / len(hits) / base for _ in range(boots))
        rows.append({"signal": name, "label": LABEL, "base": base, "p_event": p_ev, "lift": p_ev / base,
                     "p": (1 + ge) / (1 + shifts), "ci95": (bl[int(.025 * boots)], bl[int(.975 * boots) - 1]),
                     "hits": sum(hits), "raw_hits": raw_hits})
    keep = benjamini_hochberg([r["p"] for r in rows], fdr_q)
    for r, kp in zip(rows, keep):
        r["survives_bh"] = kp
    rows.sort(key=lambda r: r["p"])
    return {"label": LABEL, "n": n, "q": q, "side": side, "k": k, "events_raw": len(raw),
            "events": len(events), "fdr_q": fdr_q, "rows": rows}


def report(rep) -> str:
    out = [f"{rep['label']}: precursors of the {rep['side']} {rep['q']:.0%} tail, look-back {rep['k']} bars; "
           f"{rep['events']} distinct events ({rep['events_raw']} before declustering); BH q={rep['fdr_q']}"]
    for r in rep["rows"]:
        lift = "n/a" if r["lift"] is None else f"{r['lift']:.2f}"
        ci = "" if r["ci95"][0] is None else f" CI95 [{r['ci95'][0]:.2f}, {r['ci95'][1]:.2f}]"
        out.append(f"  {'SURVIVES' if r['survives_bh'] else '        '} {r['signal']:<16} lift {lift}{ci} "
                   f"(fired before {r['hits']}/{rep['events']} events vs base {r['base']:.1%}), p={r['p']:.4f}")
    out.append("  Conditioning on outcomes is hindsight - pre-register any survivor and test it forward "
               "(event-stacking / forward-score) before believing it.")
    return "\n".join(out)


def _selftest() -> bool:
    ok = {}
    rng = random.Random("precursor_scan/selftest")
    n, k = 3000, 5
    ret = [rng.gauss(0, 1) for _ in range(n)]
    planted = [rng.random() < .03 for _ in range(n)]
    big = sorted(range(k, n), key=lambda i: ret[i])[-150:]           # the 5% top tail
    for e in big:                                                    # fires 1-3 bars before 60% of big up-moves
        if rng.random() < .6:
            planted[e - rng.randint(1, 3)] = True
    noise = {f"noise_{j:02d}": [rng.random() < .05 for _ in range(n)] for j in range(20)}
    rep = scan(ret, {"planted": planted, **noise}, q=.05, side="top", k=k, shifts=400, boots=300)
    rows = {r["signal"]: r for r in rep["rows"]}
    print(report({**rep, "rows": rep["rows"][:4]}))
    pl = rows["planted"]
    ok["planted precursor found: lift > 2, CI above 1, survives BH"] = (
        pl["lift"] > 2 and pl["ci95"][0] > 1 and pl["survives_bh"])
    nl = [rows[s]["lift"] for s in noise]
    ok["20 pure-noise signals: mean lift ~1 (0.8-1.2)"] = .8 < sum(nl) / len(nl) < 1.2
    ok["no pure-noise signal survives BH"] = not any(rows[s]["survives_bh"] for s in noise)
    ok["every row is labelled HYPOTHESIS-ONLY"] = all(r["label"] == LABEL for r in rep["rows"]) and rep["label"] == LABEL
    # overlap: a burst of 3 big bars right after ONE firing must count once, not three times
    out = [0.0] * 400
    for e in (50, 51, 52, 120, 200, 280, 350):
        out[e] = 10.0
    sig = [False] * 400
    sig[48] = True
    r2 = scan(out, {"once": sig}, q=7 / 400, side="top", k=5, shifts=50, boots=50)["rows"][0]
    ok["overlapping windows: one firing before a 3-bar burst counts once (raw would count 3)"] = (
        r2["raw_hits"] == 3 and r2["hits"] == 1)
    crash = [rng.gauss(0, 1) for _ in range(n)]
    warn = [rng.random() < .03 for _ in range(n)]
    for e in sorted(range(k, n), key=lambda i: crash[i])[:150]:
        if rng.random() < .6:
            warn[e - 2] = True
    rb = scan(crash, {"warn": warn}, q=.05, side="bottom", k=k, shifts=200, boots=100)["rows"][0]
    rt = scan(crash, {"warn": warn}, q=.05, side="top", k=k, shifts=200, boots=100)["rows"][0]
    ok["side matters: a crash precursor shows lift on the bottom tail, not the top"] = rb["lift"] > 2 and rt["lift"] < 1.5
    try:
        scan(ret, {"short": planted[:-1]})
        ok["planted bad input (signal length mismatch) is rejected"] = False
    except ValueError:
        ok["planted bad input (signal length mismatch) is rejected"] = True
    for kk, v in ok.items():
        print(("PASS " if v else "FAIL ") + kk)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

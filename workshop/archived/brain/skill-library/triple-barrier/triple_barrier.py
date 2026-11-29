"""triple_barrier - label trades by which barrier the price hits first (backs the triple-barrier skill).

Lopez de Prado's triple-barrier method: from each event bar t, set a profit-take barrier at
p_t * (1 + up * vol_t), a stop-loss at p_t * (1 - down * vol_t), and a vertical (time) barrier at t + horizon.
The label is +1 / -1 for whichever horizontal barrier is touched first, or 0 (or the sign of the return,
with sign_at_vertical=True) when time runs out. vol_t is an EWMA of past returns using bars <= t only,
so a label never peeks at its own future to size its barriers. Each label also returns t1, the bar where it
ended - feed those spans to walk-forward-split so overlapping labels don't leak across folds.

Meta-labels: given a primary model's side (+1 long / -1 short) per event, meta_label() returns 1 when that
bet would have hit its profit barrier first and 0 otherwise - the target for a "should I take this trade?" model.

    from triple_barrier import ewma_vol, triple_barrier, meta_label
    labels = triple_barrier(prices, events=range(20, len(prices)), up=2, down=2, horizon=10)
    python triple_barrier.py --selftest
"""
from __future__ import annotations

import math
import random
import sys


def ewma_vol(prices, span=20):
    """Causal EWMA std of simple returns; vol[t] uses returns up to and including bar t (known at t's close)."""
    alpha = 2 / (span + 1)
    out, var = [float("nan")], None
    for t in range(1, len(prices)):
        r = prices[t] / prices[t - 1] - 1
        var = r * r if var is None else (1 - alpha) * var + alpha * r * r
        out.append(math.sqrt(var))
    return out


def triple_barrier(prices, events, up=2.0, down=2.0, horizon=10, vol=None, span=20, sign_at_vertical=False,
                   side=None):
    """Return one dict per event: {t, t1, label, ret, barrier ('up'|'down'|'time'), truncated}.
    side (optional list aligned with events, +1/-1) flips the barriers for shorts: label is then from the bet's view."""
    if up <= 0 or down <= 0:
        raise ValueError("barrier multiples up and down must be > 0")
    if horizon < 1:
        raise ValueError("horizon must be >= 1 bar")
    if any(p <= 0 for p in prices):
        raise ValueError("prices must be positive")
    vol = vol if vol is not None else ewma_vol(prices, span)
    n, out = len(prices), []
    for i, t in enumerate(events):
        s = 1 if side is None else side[i]
        v = vol[t]
        if not (v > 0):
            continue                                              # no vol estimate yet: no label
        p0, end = prices[t], min(t + horizon, n - 1)
        hit, t1 = "time", end
        for u in range(t + 1, end + 1):
            r = s * (prices[u] / p0 - 1)                           # return from the bet's point of view
            if r >= up * v:
                hit, t1 = "up", u
                break
            if r <= -down * v:
                hit, t1 = "down", u
                break
        ret = s * (prices[t1] / p0 - 1)
        if hit == "up":
            lab = 1
        elif hit == "down":
            lab = -1
        else:
            lab = (1 if ret > 0 else -1 if ret < 0 else 0) if sign_at_vertical else 0
        out.append({"t": t, "t1": t1, "label": lab, "ret": ret, "barrier": hit, "truncated": t + horizon > n - 1})
    return out


def meta_label(prices, events, side, **kw):
    """1 when the primary model's bet hit its profit barrier first (or ended positive at the time barrier)."""
    kw.setdefault("sign_at_vertical", True)
    return [1 if r["label"] == 1 else 0 for r in triple_barrier(prices, events, side=side, **kw)]


def _selftest() -> bool:
    ok = {}
    upser = [100 * 1.01 ** i for i in range(80)]
    dnser = [100 * 0.99 ** i for i in range(80)]
    wig = [100 * (1 + 0.01 * (-1) ** i) for i in range(80)]           # gives a vol estimate, then goes flat
    flat = wig[:30] + [wig[29]] * 50
    lu = triple_barrier(upser, range(5, 60), up=0.5, down=0.5, horizon=5, vol=[0.01] * 80)
    ld = triple_barrier(dnser, range(5, 60), up=0.5, down=0.5, horizon=5, vol=[0.01] * 80)
    ok["a rising series labels +1 at the upper barrier"] = all(r["label"] == 1 and r["barrier"] == "up" for r in lu)
    ok["a falling series labels -1 at the lower barrier"] = all(r["label"] == -1 and r["barrier"] == "down" for r in ld)
    lf = triple_barrier(flat, range(35, 60), horizon=5)
    ok["a flat series times out with label 0"] = all(r["label"] == 0 and r["barrier"] == "time" for r in lf)

    rng = random.Random(7)
    p = [100.0]
    for _ in range(600):
        p.append(p[-1] * math.exp(rng.gauss(0, 0.01)))
    vol = ewma_vol(p)
    labs = triple_barrier(p, range(25, 600), up=1.5, down=1.0, horizon=12, vol=vol)
    good = True
    for r in labs:                                               # brute force: first touch, never past t+horizon
        t, v = r["t"], vol[r["t"]]
        first = None
        for u in range(t + 1, min(t + 12, len(p) - 1) + 1):
            x = p[u] / p[t] - 1
            if x >= 1.5 * v or x <= -1.0 * v:
                first = u
                break
        exp_t1 = first if first is not None else min(t + 12, len(p) - 1)
        good &= r["t1"] == exp_t1 and r["t1"] <= t + 12
    ok["labels match a brute-force first-touch search (575 events)"] = good and len(labs) == 575
    ok["events near the end are flagged truncated"] = (labs[-1]["truncated"] and not labs[0]["truncated"])
    q = p[:300] + [x * 3 for x in p[300:]]                        # rewrite the future after bar 299
    ok["vol at t ignores everything after t (no look-ahead)"] = ewma_vol(q)[299] == vol[299]
    ok["a short bet on a falling series meta-labels 1"] = meta_label(dnser, range(5, 30), side=[-1] * 25,
                                                                  vol=[0.01] * 80, up=0.5, down=0.5, horizon=5) == [1] * 25
    downs = ups = 0
    for _ in range(3000):                                         # independent paths, one event each
        path = [100.0]
        for _ in range(12):
            path.append(path[-1] * math.exp(rng.gauss(0, 0.01)))
        lab = triple_barrier(path, [0], up=1.5, down=1.0, horizon=12, vol=[0.01] * 13)[0]["label"]
        downs += lab == -1
        ups += lab == 1
    ok["asymmetric barriers bias labels with no edge (tight stop hit more)"] = downs > 1.2 * ups
    try:
        triple_barrier(p, [30], up=0, down=1)
        ok["planted bad input (zero barrier) is rejected"] = False
    except ValueError:
        ok["planted bad input (zero barrier) is rejected"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  3000 driftless paths, profit-take 1.5 vol / stop 1.0 vol / 12 bars: +1 {ups}, -1 {downs} "
          "- label balance reflects barrier placement, not skill")
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

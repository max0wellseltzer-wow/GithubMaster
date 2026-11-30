"""crossmatch - match two time-stamped event streams one-to-one, the way astronomers cross-match star catalogues
(backs the crossmatch skill).

Astronomy: cross-matching two catalogues of the same sky (e.g. 2MASS against Gaia) pairs each source with its
counterpart within a match radius, one-to-one, best match first; reports the systematic offset between the
catalogues (an astrometric shift, corrected and re-matched), sources with no counterpart, sources with several
candidates (blends), and the CHANCE-match rate measured by re-matching against a deliberately shifted catalogue
(the "offset catalogue" or "shift-and-rematch" test - from memory, verify against e.g. Budavari & Szalay 2008 for
the Bayesian version this simplifies).

Here the sky is the time axis: two feeds' trades, bars, alerts, fills or log lines.
  * candidates: sorted two-pointer sweep, every (a, b) with |b - a - offset| <= tol
  * one-to-one: greedy by |distance|, smallest first (each event used at most once)
  * report: pairs, unmatched on each side, lag distribution (median, MAD, quantiles), ambiguous events (more than
    one candidate), duplicate timestamps within a stream, chance-match fraction from shifted re-matches
  * estimate_offset: peak of the histogram of ALL candidate lags within +-max_offset, re-match centred on it
    (a wide-radius greedy match is NOT used: when the lag exceeds the event spacing it pairs neighbours)
  * asof(): the as-of join (each A event gets the latest B event at or before it, optional tolerance)

    from crossmatch import crossmatch, asof
    r = crossmatch(times_a, times_b, tol=0.5)                       # floats (e.g. epoch seconds)
    python crossmatch.py a.csv b.csv --tol 0.5 [--estimate-offset]  # first column of each = time
    python crossmatch.py --selftest
"""
from __future__ import annotations

import bisect
import csv
import math
import random
import sys


def _times(xs, name):
    out = []
    for x in xs:
        t = float(x[0] if isinstance(x, (tuple, list)) else x)
        if not math.isfinite(t):
            raise ValueError(f"non-finite timestamp in stream {name}")
        out.append(t)
    return out


def _candidates(a, b, tol, offset):
    """All (|d|, i, j, d) with d = b_j - a_i - offset and |d| <= tol, via a sorted sweep."""
    ia = sorted(range(len(a)), key=a.__getitem__)
    ib = sorted(range(len(b)), key=b.__getitem__)
    bs = [b[j] for j in ib]
    out = []
    lo = 0
    for i in ia:
        c = a[i] + offset
        while lo < len(bs) and bs[lo] < c - tol:
            lo += 1
        k = lo
        while k < len(bs) and bs[k] <= c + tol:
            d = bs[k] - c
            out.append((abs(d), i, ib[k], d))
            k += 1
    return out


def _quant(v, q):
    if not v:
        return None
    s = sorted(v)
    x = q * (len(s) - 1)
    lo = int(math.floor(x))
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (x - lo)


def _match(a, b, tol, offset):
    cand = _candidates(a, b, tol, offset)
    cand.sort(key=lambda c: (c[0], c[1], c[2]))
    used_a, used_b, pairs = set(), set(), []
    na, nb = {}, {}
    for _, i, j, _ in cand:
        na[i] = na.get(i, 0) + 1
        nb[j] = nb.get(j, 0) + 1
    for dist, i, j, d in cand:
        if i in used_a or j in used_b:
            continue
        used_a.add(i)
        used_b.add(j)
        pairs.append((i, j, d + offset))
    pairs.sort()
    return pairs, na, nb


def _peak_offset(a, b, tol, offset, max_offset):
    """Systematic offset = the densest tol-wide window of ALL candidate lags within +-max_offset (the peak of the
    pair-separation histogram, as in astrometric catalogue alignment); median of the lags in that window."""
    lags = sorted(c[3] + offset for c in _candidates(a, b, max_offset, offset))
    if not lags:
        return offset
    best, bi, j = 0, 0, 0
    for i in range(len(lags)):
        while lags[i] - lags[j] > tol:
            j += 1
        if i - j + 1 > best:
            best, bi = i - j + 1, j
    return _quant(lags[bi:bi + best], 0.5)


def crossmatch(stream_a, stream_b, tol, offset=0.0, estimate_offset=False, max_offset=None,
               chance_shifts=(3.37, -4.13, 5.71, -6.59)):
    """One-to-one nearest-time match of two streams within tol (same units as the timestamps).
    estimate_offset searches lags within +-max_offset (default 20 * tol) around `offset`."""
    tol = float(tol)
    if not (math.isfinite(tol) and tol > 0):
        raise ValueError("tol must be a positive finite number")
    a, b = _times(stream_a, "A"), _times(stream_b, "B")
    if not a or not b:
        raise ValueError("both streams must be non-empty")
    max_offset = 20.0 * tol if max_offset is None else float(max_offset)
    offset = float(offset)
    if estimate_offset:
        offset = _peak_offset(a, b, tol, offset, max_offset)
    pairs, na, nb = _match(a, b, tol, offset)
    lags = [p[2] for p in pairs]
    med = _quant(lags, 0.5)
    mad = _quant([abs(x - med) for x in lags], 0.5) if lags else None
    ma = {p[0] for p in pairs}
    mb = {p[1] for p in pairs}
    chance = []
    for s in chance_shifts:
        cp, _, _ = _match(a, b, tol, offset + s * tol)
        chance.append(len(cp) / len(a))
    return {
        "pairs": pairs, "n_a": len(a), "n_b": len(b), "matched": len(pairs),
        "unmatched_a": [i for i in range(len(a)) if i not in ma],
        "unmatched_b": [j for j in range(len(b)) if j not in mb],
        "offset_used": offset, "median_lag": med, "mad_lag": mad,
        "lag_q05": _quant(lags, 0.05), "lag_q95": _quant(lags, 0.95),
        "ambiguous_a": sum(1 for v in na.values() if v > 1), "ambiguous_b": sum(1 for v in nb.values() if v > 1),
        "dup_a": len(a) - len(set(a)), "dup_b": len(b) - len(set(b)),
        "chance_frac": sum(chance) / len(chance) if chance else None,
        "match_frac_a": len(pairs) / len(a),
    }


def asof(stream_a, stream_b, tolerance=None, allow_exact=True):
    """As-of join: for each A event, the index of the latest B event at (or strictly before) its time.
    Returns a list of (i, j or None, lag a - b). Not one-to-one: many A can share one B."""
    a, b = _times(stream_a, "A"), _times(stream_b, "B")
    ib = sorted(range(len(b)), key=b.__getitem__)
    bs = [b[j] for j in ib]
    out = []
    for i, t in enumerate(a):
        k = (bisect.bisect_right(bs, t) if allow_exact else bisect.bisect_left(bs, t)) - 1
        if k < 0 or (tolerance is not None and t - bs[k] > tolerance):
            out.append((i, None, None))
        else:
            out.append((i, ib[k], t - bs[k]))
    return out


def _selftest() -> bool:
    ok = {}
    rng = random.Random("crossmatch/selftest")
    A = sorted(rng.uniform(0, 1000) for _ in range(200))
    A = [t for k, t in enumerate(A) if k == 0 or t - A[k - 1] > 1.2]         # keep events resolvable at tol 0.5
    keep = [rng.random() > 0.1 for _ in A]
    B = [t + 0.35 + rng.gauss(0, 0.05) for t, kp in zip(A, keep) if kp]
    spur = [1000 + 10 * k for k in range(1, 16)]                              # spurious B far from any A
    r = crossmatch(A, B + spur, tol=0.5)
    ok["planted: every kept event matched, every dropped/spurious one unmatched"] = (
        r["matched"] == sum(keep) and len(r["unmatched_a"]) == len(A) - sum(keep) and len(r["unmatched_b"]) == 15)
    ok["median lag recovers the planted 0.35 s feed delay (within 0.02)"] = abs(r["median_lag"] - 0.35) < 0.02
    g = crossmatch([0.0, 1.0], [0.9], tol=1.0)
    ok["greedy by distance: B=0.9 goes to A=1.0 (0.1 away), not first-come A=0.0"] = (
        g["pairs"] == [(1, 0, 0.9 - 1.0)] or (g["pairs"][0][:2] == (1, 0)))
    amb = crossmatch([5.0], [4.8, 5.1], tol=0.5)
    ok["one-to-one: two candidates for one event -> 1 match, 1 unmatched, ambiguity counted"] = (
        amb["matched"] == 1 and amb["pairs"][0][1] == 1 and amb["unmatched_b"] == [0] and amb["ambiguous_a"] == 1)
    late = [t + 2.0 for t in A]
    plain = crossmatch(A, late, tol=0.5)
    est = crossmatch(A, late, tol=0.5, estimate_offset=True)
    ok["2 s systematic lag: plain match gets only chance pairs, estimate_offset re-centres and matches all"] = (
        plain["match_frac_a"] < 0.2 and est["matched"] == len(A) and abs(est["median_lag"] - 2.0) < 1e-9)
    ra = rng.random
    X = sorted(ra() * 1000 for _ in range(300))
    Y = sorted(ra() * 1000 for _ in range(300))
    ind = crossmatch(X, Y, tol=0.5)
    ok["independent streams: matches are at chance level (real ~ shifted, both < 0.45)"] = (
        abs(ind["match_frac_a"] - ind["chance_frac"]) < 0.12 and ind["match_frac_a"] < 0.45)
    j = asof([0.5, 2.0, 3.0, 10.0], [1.0, 2.0, 2.9], tolerance=5.0)
    ok["as-of join: latest B at or before each A, None before the first B or past tolerance"] = (
        [x[1] for x in j] == [None, 1, 2, None] and
        [x[1] for x in asof([2.0], [1.0, 2.0], allow_exact=False)] == [0])
    d = crossmatch([1.0, 1.0, 2.0], [1.0, 2.0], tol=0.1)
    ok["duplicate timestamps counted"] = d["dup_a"] == 1 and d["dup_b"] == 0
    try:
        crossmatch([1.0, float("nan")], [1.0], tol=0.5)
        ok["planted bad input (NaN timestamp) is rejected"] = False
    except ValueError:
        ok["planted bad input (NaN timestamp) is rejected"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def _read_first_col(path):
    out = []
    with open(path, newline="", encoding="utf-8") as fh:
        for row in csv.reader(fh):
            try:
                out.append(float(row[0]))
            except (ValueError, IndexError):
                continue
    return out


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if argv[0] in ("-h", "--help") or len(argv) < 2:
        print(__doc__)
        return 0
    tol = float(argv[argv.index("--tol") + 1]) if "--tol" in argv else 1.0
    r = crossmatch(_read_first_col(argv[0]), _read_first_col(argv[1]), tol,
                   estimate_offset="--estimate-offset" in argv)
    print(f"A {r['n_a']}  B {r['n_b']}  matched {r['matched']} ({100 * r['match_frac_a']:.1f}% of A; chance level "
          f"{100 * r['chance_frac']:.1f}%)")
    print(f"unmatched A {len(r['unmatched_a'])}  unmatched B {len(r['unmatched_b'])}  ambiguous A/B "
          f"{r['ambiguous_a']}/{r['ambiguous_b']}  duplicate stamps A/B {r['dup_a']}/{r['dup_b']}")
    if r["matched"]:
        print(f"lag B-A: median {r['median_lag']:.6g}  MAD {r['mad_lag']:.3g}  5-95% [{r['lag_q05']:.6g}, "
              f"{r['lag_q95']:.6g}]  (offset used {r['offset_used']:.6g})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

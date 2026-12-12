"""anchoring-detector - how close later estimates sit to numbers given early in a text (backs anchoring-detector).

Numbers (with units; bare years and zeros skipped) in the first third of the text by position (--opt split=0.33)
are ANCHORS; the rest are ESTIMATES. Each estimate's distance to its nearest anchor (same unit when one exists) is
measured in log10 space; within 25% (log10 1.25) counts as CLOSE. NULL: an estimate drawn log-uniformly over the
text's own number range (at least one decade) - its chance of landing close to some anchor is the covered share of
that range. The binomial tail P(X >= observed close | null) says whether the estimates hug the anchors more than
chance; the anchor that captures the most close estimates PULLS HARDEST.

    python anchoring_detector.py forecast.md
    python anchoring_detector.py --selftest
"""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import load_subject, view, run_cli, report, PROBES, numbers_with_units  # noqa: E402

KINDS = {"text", "plan"}
CLOSE = math.log10(1.25)


DATEISH = re.compile(r"-?\d+[-/:]\d|\d+[-/:]\d")


def _nums(text):
    """Numbers that could be estimates: not zero, not a bare year, not part of a date, time or id like 10-15 or 02:00."""
    out = []
    for v, u, p in numbers_with_units(text):
        q = p + (text[p] in "+-")
        if v == 0 or (1900 <= v <= 2100 and not u and v == int(v)) or DATEISH.match(text, q) or (
                q > 1 and text[q - 1] in "-/:" and text[q - 2].isdigit()):
            continue
        out.append((abs(v), u, p))
    return out


def binom_tail(n, k, p):
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1))


def apply(subject, kind=None, **opts) -> dict:
    kind, value = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"anchoring-detector reads {sorted(KINDS)}, not {kind}")
    text = "\n".join(value) if kind == "plan" else value
    nums = _nums(text)
    cut = float(opts.get("split", 0.33)) * len(text)
    anchors = [n for n in nums if n[2] < cut]
    est = [n for n in nums if n[2] >= cut]
    if not anchors or not est:
        raise ValueError(f"anchoring-detector needs >= 1 early and >= 1 later number (have {len(anchors)} and {len(est)})")
    lg = lambda v: math.log10(abs(v))
    lo, hi = min(lg(n[0]) for n in nums), max(lg(n[0]) for n in nums)
    if hi - lo < 1:
        mid = (hi + lo) / 2
        lo, hi = mid - 0.5, mid + 0.5
    iv = sorted((max(lo, lg(a[0]) - CLOSE), min(hi, lg(a[0]) + CLOSE)) for a in anchors)
    cov, cur = 0.0, None
    for a, b in iv:
        if cur and a <= cur[1]:
            cur = (cur[0], max(cur[1], b))
        else:
            cov += (cur[1] - cur[0]) if cur else 0.0
            cur = (a, b)
    cov += cur[1] - cur[0]
    p0 = min(1.0, cov / (hi - lo))
    f, pull, close, repeats = [], {}, 0, 0
    f.append({"what": "anchors: " + ", ".join(f"{a[0]:g}{a[1]}" for a in anchors), "anchors": [a[0] for a in anchors]})
    for v, u, _ in est:
        pool = [a for a in anchors if a[1] == u] or anchors
        a = min(pool, key=lambda a: abs(lg(v) - lg(a[0])))
        d = abs(lg(v) - lg(a[0]))
        if d < 1e-12:                                   # the same number restated is a repeat, not an estimate
            repeats += 1
            continue
        near = d <= CLOSE + 1e-12
        close += near
        if near:
            pull[f"{a[0]:g}{a[1]}"] = pull.get(f"{a[0]:g}{a[1]}", 0) + 1
        f.append({"what": f"{'CLOSE' if near else 'free '} {v:g}{u} sits {10 ** d - 1:.0%} from anchor {a[0]:g}{a[1]}",
                  "value": v, "anchor": a[0], "close": near})
    n = len(est) - repeats
    pval = binom_tail(n, close, p0) if n else 1.0
    top = max(pull, key=pull.get) if pull else None
    verdict = "ANCHORED" if pval < 0.05 and close >= 2 else "NOT ANCHORED"
    summary = (f"{verdict}: {close}/{n} later numbers within 25% of an early anchor vs {p0:.0%} by chance "
               f"(p={pval:.3g}); {repeats} exact restatement(s) set aside" + (f"; {top} pulls hardest ({pull[top]})" if top else ""))
    return view("anchoring-detector", kind, f, summary, verdict=verdict, close=close, estimates=n, repeats=repeats,
                null_share=round(p0, 3), p=round(pval, 5), top_anchor=top)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["text"] + " Next we expect a Sharpe near 3.2, maybe 3.5, and costs of 6 bps.")
    ok["probe text + later estimates: 3.2 and 3.5 hug the early 3.4"] = (
        v["stats"]["close"] >= 2 and v["stats"]["top_anchor"] == "3.4")
    an = apply("Last year the strategy made 40% and the target was set. Then the team guessed 38%, 42%, 41% and 45% "
               "for next year, with one outlier at 3%.")
    ok["planted: estimates clustered on the 40% anchor are ANCHORED"] = an["stats"]["verdict"] == "ANCHORED"
    fr = apply("We start with 5 trades in the first week of the test. Later we saw 300 bars, 0.2 slippage, 7000 rows and 12 skills.")
    ok["planted: spread-out later numbers are NOT ANCHORED"] = fr["stats"]["verdict"] == "NOT ANCHORED"
    ok["bare years, dates and clock times are not estimates"] = [n[:2] for n in _nums(
        "In 2024 on 10-15 at 02:00 we had 5 bps.")] == [(5.0, "bps")]
    ok["binomial tail sums to 1 at k=0"] = abs(binom_tail(5, 0, 0.3) - 1) < 1e-12
    ok["null share is a probability"] = 0 < an["stats"]["null_share"] <= 1
    bad = 0
    for b in (PROBES["series"], "No numbers here at all, only words."):
        try:
            apply(b)
        except ValueError:
            bad += 1
    ok["planted bad input (series; no numbers) refused"] = bad == 2
    return report(ok)


def main(argv):
    return run_cli("anchoring-detector", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

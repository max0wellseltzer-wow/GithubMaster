"""foreshortening - measure how recency inflates the apparent importance of near items (backs foreshortening).

    python foreshortening.py --selftest
    python foreshortening.py <series|items.json> [--opt window=6 --opt col=NAME] [--json]
Series: moves = |diff|. For the latest move and for the biggest move of the recent window, compare its rank inside the
window (how big it looks up close) with its percentile across the whole history (how big it is). Also the ratio of
recent to full-history move size. Items: needs an age column (age, age_days, days, days_ago) and a score column; the
Spearman correlation of recency vs score, and each item's rank before and after removing the linear age trend.
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, corr, diff, label_of, load_subject, mean, numeric_columns, ranks, report, run_cli, slope, view  # noqa: E402

NAME = "foreshortening"
AGE_KEYS = ("age", "age_days", "days", "days_ago")


def _pct(x, pool):
    return sum(p <= x for p in pool) / len(pool)


def _series(x, window):
    mv = [abs(d) for d in diff(x)]
    if len(mv) < 8:
        raise ValueError("foreshortening needs 9+ points")
    w = int(window) if window else max(4, len(mv) // 4)
    recent = mv[-w:]
    big = max(recent)
    last = mv[-1]
    f = []
    for lab, val in (("latest move", last), ("biggest recent move", big)):
        r_w = 1 + sum(m > val for m in recent)
        f.append({"what": f"{lab} {val:.4g}: rank {r_w} of the last {w} (looks {'like the biggest' if r_w == 1 else f'top {r_w}'}) "
                          f"but only the {_pct(val, mv):.0%} percentile of all {len(mv)} moves", "near_rank": r_w,
                  "full_pct": round(_pct(val, mv), 4)})
    scale = mean(recent) / max(1e-12, mean(mv))
    f.append({"what": f"recent mean move is {scale:.2f}x the full-history mean move"})
    infl = 1.0 - _pct(big, mv)
    summ = (f"the window's biggest move sits at the {_pct(big, mv):.0%} full-history percentile; "
            f"recency inflation {infl:.0%} (0% = it really is the biggest)")
    return view(NAME, "series", f, summ, inflation=round(infl, 4), window=w, recent_scale=round(scale, 4),
                latest_pct=round(_pct(last, mv), 4))


def _items(items, col):
    age = next((k for k in AGE_KEYS if all(isinstance(it.get(k), (int, float)) for it in items)), None)
    cols = [c for c in numeric_columns(items) if c != age]
    col = col or (cols[0] if cols else None)
    if age is None or col not in cols:
        raise ValueError(f"foreshortening items need an age column {AGE_KEYS} and a numeric score column")
    a, s = [it[age] for it in items], [it[col] for it in items]
    rho = corr(ranks(a), ranks(s))
    b = slope(s, a)
    adj = [v - b * (g - mean(a)) for v, g in zip(s, a)]
    r0, r1 = ranks([-v for v in s]), ranks([-v for v in adj])
    f = [{"what": f"{label_of(it, i)} (age {a[i]:g}): {col} rank {r0[i]:g} -> {r1[i]:g} after removing the age trend",
          "item": label_of(it, i), "drop": r1[i] - r0[i]} for i, it in enumerate(items)]
    f.sort(key=lambda d: -d["drop"])
    summ = (f"Spearman(age, {col}) = {rho:+.2f}: " + ("near items score higher - recency inflates them" if rho < -0.3 else
            "far items score higher" if rho > 0.3 else "no strong recency tilt") + f"; slope {b:+.3g} per unit age")
    return view(NAME, "items", f, summ, spearman=round(rho, 4), inflation=round(max(0.0, -rho), 4),
                demoted=[d["item"] for d in f if d["drop"] > 0])


def apply(subject, kind=None, window=None, col=None, **opts) -> dict:
    k, v = load_subject(subject, kind)
    if k == "series":
        return _series(v, window)
    if k in ("items", "table"):
        return _items(v, col)
    raise ValueError(f"foreshortening reads a series or dated items, not {k}")


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["series"])
    ok["probe series: window 5, inflation in [0, 1]"] = p["stats"]["window"] == 5 and 0 <= p["stats"]["inflation"] <= 1
    calm_end = [100 + (8 if i == 5 else 0) + 0.1 * (i % 2) for i in range(60)]
    calm_end[-2] += 0.5
    c = apply(calm_end, window=5)
    ok["planted series: a 0.5 wiggle is the window's biggest but far from the full-history top"] = (
        c["findings"][1]["near_rank"] == 1 and c["stats"]["inflation"] > 0.02)
    shock = [100.0 + 0.1 * (i % 2) for i in range(40)] + [120.0]
    ok["planted real shock at the end: no inflation"] = apply(shock)["stats"]["inflation"] == 0
    its = [{"name": f"r{i}", "age": i, "score": 10 - i + (0.5 if i == 7 else 0)} for i in range(10)]
    r = apply(its)
    ok["planted items: score falls with age -> recency tilt; newest r0 demoted, r7 (beats its age trend) rises to rank 1"] = (
        r["stats"]["spearman"] < -0.9 and "r0" in r["stats"]["demoted"] and r["findings"][-1]["what"].startswith("r7")
        and r["findings"][-1]["what"].endswith("-> 1 after removing the age trend"))
    for bad, label in ((PROBES["items"], "probe items with no age column"), (PROBES["text"], "text")):
        try:
            apply(bad)
            ok[f"planted bad input ({label}) is refused"] = False
        except ValueError:
            ok[f"planted bad input ({label}) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

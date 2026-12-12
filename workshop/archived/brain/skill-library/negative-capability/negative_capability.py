"""negative-capability - hold two contradictory hypotheses and list the evidence that would separate them (backs negative-capability).

    python negative_capability.py --selftest
    python negative_capability.py <series|items.json> [--opt x=COL --opt y=COL --opt z=2] [--json]
Series: H-drift (the steps have a non-zero mean / persistence) against H-walk (driftless random walk). Separating
statistics: drift t, lag-1 autocorrelation of steps, variance ratio VR(q). Items: H-related against H-unrelated for two
columns; separating statistics: Pearson r (Fisher z) and Spearman rho. For each: the value, what each hypothesis
predicts, its z against the null, whether it decides at |z| >= 2, and the total sample that would decide it if the
observed effect is real (n * (2 / |z|)^2). Hypotheses stay jointly open until some statistic decides.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, corr, diff, load_subject, mean, numeric_columns, ranks, report, run_cli, sd, view  # noqa: E402

NAME = "negative-capability"


def _row(stat, val, z, n, pa, pb, zc):
    need = math.inf if z == 0 else math.ceil(n * (zc / abs(z)) ** 2)
    dec = abs(z) >= zc
    return {"what": f"{stat} = {val:+.3f} (z {z:+.2f}); {pa} vs {pb}: "
                    + ("DECIDES" if dec else f"open - about {need if need < math.inf else 'infinite'} obs would decide it ({max(0, need - n) if need < math.inf else 'inf'} more)"),
            "stat": stat, "z": round(z, 3), "decides": dec, "n_needed": need if need < math.inf else None}


def _series(x, zc):
    d = diff(x)
    n = len(d)
    if n < 8:
        raise ValueError("negative-capability needs 9+ points")
    s = sd(d)
    t = 0.0 if s == 0 else mean(d) / (s / math.sqrt(n))
    r1 = corr(d[:-1], d[1:])
    q = max(2, min(4, n // 4))
    sums = [sum(d[i:i + q]) for i in range(n - q + 1)]
    vr = (sd(sums) ** 2) / (q * s * s) if s else 1.0
    vr_se = math.sqrt(2 * (2 * q - 1) * (q - 1) / (3 * q * n))
    rows = [_row("drift t", t, t, n, "H-drift predicts |t| large", "H-walk predicts t ~ 0", zc),
            _row("lag-1 autocorr of steps", r1, r1 * math.sqrt(n), n, "H-drift (persistence) predicts > 0", "H-walk predicts 0", zc),
            _row(f"variance ratio VR({q})", vr, (vr - 1) / vr_se, n, "H-drift predicts > 1", "H-walk predicts 1", zc)]
    return rows, ("H-drift", "H-walk")


def _items(items, xk, yk, zc):
    cols = numeric_columns(items)
    xk, yk = xk or (cols[0] if cols else None), yk or (cols[1] if len(cols) > 1 else None)
    if xk not in cols or yk not in cols or len(items) < 4:
        raise ValueError("negative-capability items need 4+ rows and two numeric columns")
    a, b = [it[xk] for it in items], [it[yk] for it in items]
    n = len(items)
    r, rho = corr(a, b), corr(ranks(a), ranks(b))
    fz = lambda c: math.atanh(max(-0.999999, min(0.999999, c))) * math.sqrt(n - 3)  # noqa: E731
    rows = [_row(f"Pearson r({xk},{yk})", r, fz(r), n, "H-related predicts r != 0", "H-unrelated predicts 0", zc),
            _row(f"Spearman rho({xk},{yk})", rho, fz(rho), n, "H-related predicts rho != 0", "H-unrelated predicts 0", zc)]
    return rows, ("H-related", "H-unrelated")


def apply(subject, kind=None, x=None, y=None, z=2.0, **opts) -> dict:
    k, v = load_subject(subject, kind)
    if k == "series":
        rows, (ha, hb) = _series(v, float(z))
    elif k in ("items", "table"):
        rows, (ha, hb) = _items(v, x, y, float(z))
    else:
        raise ValueError(f"negative-capability reads a series or items, not {k}")
    dec = [r["stat"] for r in rows if r["decides"]]
    needs = [r["n_needed"] for r in rows if not r["decides"] and r["n_needed"]]
    summ = (f"{ha} and {hb} both stay open: none of {len(rows)} separating statistics decides"
            + (f"; the cheapest would need ~{min(needs)} obs" if needs else "") if not dec
            else f"{len(dec)} of {len(rows)} statistics already separate {ha} from {hb}: {', '.join(dec)}")
    return view(NAME, k, rows, summ, open=not dec, decided_by=dec, cheapest_n=min(needs) if needs else None)


def _selftest() -> bool:
    ok = {}
    rng = __import__("random").Random("negative-capability/selftest")
    p = apply(PROBES["series"])
    ok["probe series (24 bars): three separating statistics listed, each with a z"] = len(p["findings"]) == 3 and all("z" in r for r in p["findings"])
    ramp = [0.0]
    for _ in range(300):
        ramp.append(ramp[-1] + 1.0 + rng.gauss(0, 0.5))
    ok["planted strong drift: drift t decides, hypotheses no longer both open"] = "drift t" in apply(ramp)["stats"]["decided_by"]
    walk = [0.0]
    for _ in range(40):
        walk.append(walk[-1] + rng.gauss(0, 1))
    w = apply(walk)
    ok["planted short random walk: drift t stays open with a finite sample estimate"] = (
        "drift t" not in w["stats"]["decided_by"] and w["findings"][0]["n_needed"] is not None)
    rel = [{"x": float(i), "y": 2.0 * i + rng.gauss(0, 1)} for i in range(30)]
    ok["planted y = 2x + noise: Pearson decides H-related"] = any(s.startswith("Pearson") for s in apply(rel)["stats"]["decided_by"])
    ok["probe items (5 rows): sharpe vs turnover is still open"] = apply(PROBES["items"])["stats"]["open"]
    try:
        apply(PROBES["text"])
        ok["planted bad input (text) is refused"] = False
    except ValueError:
        ok["planted bad input (text) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

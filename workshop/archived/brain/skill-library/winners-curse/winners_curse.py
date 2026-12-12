"""winners-curse: what forward edge should the WINNER of a candidate set be expected to keep?

The highest bid in a sealed auction is the most over-optimistic estimate of a common value; the top in-sample
candidate is the same. Input: k >= 3 candidates with an in-sample mean and its standard error (CSV "name,mean,se"
or JSON [{"name","mean","se"}]). Empirical-Bayes normal-normal shrinkage (method of moments):
  center m  = average of the means (or 0 with --center zero: shrink toward no edge)
  tau^2     = max(0, sample variance of the means - average se^2)       (the real spread between candidates)
  B_i       = se_i^2 / (se_i^2 + tau^2)                                 (how much of candidate i is noise)
  shrunk_i  = m + (1 - B_i) (mean_i - m)
  var_i     = (1 - B_i) se_i^2 + B_i^2 * (tau^2 + avg se^2) / k         (Morris; includes the center's uncertainty)
  P(edge>0) = Phi(shrunk_i / sqrt(var_i))
Reports each candidate raw vs shrunk, the haircut, P(edge > 0), the raw winner's haircut, whether the leader
changes after shrinkage, and NO DETECTABLE SPREAD when tau^2 = 0 (every difference between candidates is noise).
Read-only. Exit 0 report, 2 refused (k < 3, se <= 0, duplicate names, non-finite numbers).
"""
import argparse
import json
import math
import sys
from pathlib import Path
from statistics import NormalDist


class Refused(ValueError):
    pass


def shrink(cands, center="mean"):
    k = len(cands)
    if k < 3:
        raise Refused("need at least 3 candidates (shrinkage is only an improvement from 3 on)")
    if len({c["name"] for c in cands}) != k:
        raise Refused("duplicate candidate name")
    xs = [float(c["mean"]) for c in cands]
    ses = [float(c["se"]) for c in cands]
    if any(not math.isfinite(v) for v in xs + ses):
        raise Refused("non-finite mean or se")
    if any(s <= 0 for s in ses):
        raise Refused("every se must be > 0")
    m = sum(xs) / k if center == "mean" else 0.0
    xbar = sum(xs) / k
    var_means = sum((x - xbar) ** 2 for x in xs) / (k - 1)
    avg_se2 = sum(s * s for s in ses) / k
    tau2 = max(0.0, var_means - avg_se2)
    var_center = (tau2 + avg_se2) / k if center == "mean" else 0.0
    rows = []
    for c, x, s in zip(cands, xs, ses):
        B = s * s / (s * s + tau2)
        post = m + (1 - B) * (x - m)
        v = (1 - B) * s * s + B * B * var_center
        p_pos = NormalDist().cdf(post / math.sqrt(v)) if v > 0 else (1.0 if post > 0 else 0.0)
        rows.append({"name": c["name"], "raw": x, "se": s, "B": B, "shrunk": post, "p_pos": p_pos,
                     "haircut": (1 - post / x) if x != 0 else None})
    raw_lead = max(rows, key=lambda r: r["raw"])
    post_lead = max(rows, key=lambda r: r["shrunk"])
    return {"k": k, "center": m, "tau2": tau2, "avg_se2": avg_se2, "rows": sorted(rows, key=lambda r: -r["raw"]),
            "raw_winner": raw_lead["name"], "shrunk_winner": post_lead["name"],
            "leader_changes": raw_lead["name"] != post_lead["name"], "no_spread": tau2 == 0.0}


def render(r):
    w = next(x for x in r["rows"] if x["name"] == r["raw_winner"])
    out = [f"winners-curse: raw winner {w['name']} {w['raw']:.4g} -> expected {w['shrunk']:.4g}"
           + (f" (haircut {100 * w['haircut']:.0f}%)" if w["haircut"] is not None else "")
           + f", P(edge > 0) {w['p_pos']:.2f}",
           f"  {r['k']} candidates; center {r['center']:.4g}; real spread tau {math.sqrt(r['tau2']):.4g} "
           f"vs typical noise se {math.sqrt(r['avg_se2']):.4g}"]
    if r["no_spread"]:
        out.append("  NO DETECTABLE SPREAD - the candidates differ by no more than their noise; the winner is luck")
    if r["leader_changes"]:
        out.append(f"  LEADER CHANGES after shrinkage: {r['shrunk_winner']}")
    out.append("  name                 raw        se    shrunk   P(>0)")
    for x in r["rows"]:
        out.append(f"  {x['name']:<16} {x['raw']:>8.4g} {x['se']:>8.3g} {x['shrunk']:>9.4g}   {x['p_pos']:.2f}")
    return "\n".join(out)


def load(path):
    text = Path(path).read_text(encoding="utf-8").strip()
    if text.startswith("["):
        return json.loads(text)
    out = []
    for line in text.splitlines():
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 3 or parts[0].lower() == "name":
            continue
        out.append({"name": parts[0], "mean": float(parts[1]), "se": float(parts[2])})
    return out


def _selftest():
    ok = True

    def check(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    def C(vals, ses):
        return [{"name": f"c{i}", "mean": v, "se": s} for i, (v, s) in enumerate(zip(vals, ses))]

    r = shrink(C([1, 2, 3, 4, 5], [1] * 5))
    top = r["rows"][0]
    check("hand case: tau2 1.5, B 0.4, winner 5 -> 4.2", abs(r["tau2"] - 1.5) < 1e-12 and abs(top["B"] - 0.4) < 1e-12
          and abs(top["shrunk"] - 4.2) < 1e-12)
    check("posterior variance (Morris) 0.6 + 0.16*0.5 = 0.68",
          abs(top["p_pos"] - NormalDist().cdf(4.2 / math.sqrt(0.68))) < 1e-12)
    r = shrink(C([0.1, 0.0, -0.1], [1, 1, 1]))
    check("spread below noise -> NO DETECTABLE SPREAD, all shrink to the center",
          r["no_spread"] and all(abs(x["shrunk"]) < 1e-12 for x in r["rows"]))
    r = shrink(C([0, 10, 20], [0.1] * 3))
    check("spread far above noise -> haircut under 1%", r["rows"][0]["haircut"] < 0.01)
    r = shrink(C([5, 4, 0.5, 0.0, -0.5], [5, 0.5, 0.5, 0.5, 0.5]))
    check("noisy raw winner loses the lead after shrinkage", r["raw_winner"] == "c0" and r["leader_changes"]
          and r["shrunk_winner"] == "c1")
    r = shrink(C([0.3, 0.2, 0.1], [1, 1, 1]), center="zero")
    check("--center zero shrinks toward no edge", r["center"] == 0.0 and all(abs(x["shrunk"]) < 1e-12 for x in r["rows"]))
    for bad in (C([1, 2], [1, 1]), C([1, 2, 3], [1, 0, 1]),
                [{"name": "a", "mean": 1, "se": 1}] * 3, C([1, float("nan"), 3], [1, 1, 1])):
        try:
            shrink(bad)
            check("bad candidate set refused", False)
        except Refused:
            check("bad candidate set refused", True)
    print("SELFTEST OK" if ok else "SELFTEST FAILED")
    return ok


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("candidates", nargs="?", help="CSV name,mean,se or JSON list")
    ap.add_argument("--center", choices=["mean", "zero"], default="mean")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if not a.candidates:
        ap.error("candidates file is required")
    try:
        r = shrink(load(a.candidates), a.center)
    except (Refused, OSError, ValueError, KeyError) as e:
        print(f"REFUSED: {e}")
        return 2
    print(json.dumps(r, indent=1) if a.json else render(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())

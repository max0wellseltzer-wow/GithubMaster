"""survivorship-view - estimate what died before the sample was taken (backs survivorship-view).

    python survivorship_view.py --selftest
    python survivorship_view.py <file|series|json> [--json] [--opt col=sharpe] [--opt cutoff=0.5]
Two readings. (1) Items with a status field (alive/dead, active/closed, kept/dropped...) give the visible-to-total
ratio and the survivor bias in a numeric column directly. (2) Otherwise the sample is taken as a normal population
truncated below a cutoff (default: the sample minimum). A truncated normal is fitted by the method of moments -
solve for the standardized cutoff a with (mean - c)/sd = (lam - a)/sqrt(1 + a*lam - lam^2), lam = pdf(a)/(1-cdf(a)) -
which yields the population mean, the visible fraction 1-cdf(a), the count of the missing and the bias.
The moment fit is declared FAILED when (mean - c)/sd <= 1 (no truncated normal has that; fat tails inflate sd) or
when the fitted population exceeds MAX_POPULATION_X times the sample (the 2026-10-24 survey saw "visible 0% of an
estimated 5177016789" on real returns whose truth was 55%). The lens then shows that diagnostic and falls back to a
rank-based reflection estimate: the densest visible point (half-sample mode) stands for the centre of a symmetric
population, and the unseen mass below c mirrors the visible count above 2*centre - c. Unless the density clearly
rises from the cutoff to that point (rise z >= RISE_Z) the centre may be hidden and the estimate is an upper bound:
"at most X% visible, at least M unseen".
"""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path
from statistics import NormalDist

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, mean, numeric_columns, report, run_cli, sd, view  # noqa: E402

NAME = "survivorship-view"
N01 = NormalDist()
DEAD = re.compile(r"^(?:dead|closed|dropped|delisted|failed|retired|killed|liquidated|inactive|false|0)$", re.I)
STATUS_KEYS = ("status", "alive", "active", "state", "survived")
MAX_POPULATION_X = 40.0   # a fitted population beyond 40x the sample (under 2.5% visible, a > +1.96) is implausible
RISE_Z = 2.5              # the reflection fallback is a point estimate only when the density rises this clearly


def _ratio(a: float) -> float:
    lam = N01.pdf(a) / max(1e-300, 1 - N01.cdf(a))
    return (lam - a) / math.sqrt(max(1e-12, 1 + a * lam - lam * lam))


def fit_truncated(x: list, c: float) -> dict:
    m, s = mean(x), sd(x)
    if s == 0:
        raise ValueError(f"{NAME}: constant sample, nothing to fit")
    target = (m - c) / s
    lo, hi = -8.0, 5.0                       # _ratio falls as a rises: big ratio = cutoff far in the left tail
    if target >= _ratio(lo):
        a = lo
    else:
        for _ in range(80):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if _ratio(mid) > target else (lo, mid)
        a = (lo + hi) / 2
    lam = N01.pdf(a) / max(1e-300, 1 - N01.cdf(a))
    sig = s / math.sqrt(max(1e-12, 1 + a * lam - lam * lam))
    mu = c - a * sig
    vis = 1 - N01.cdf(a)
    missing = len(x) * (1 - vis) / max(vis, 1e-9)
    population_x = (len(x) + missing) / len(x)
    return {"mu": mu, "sigma": sig, "a": a, "visible": vis, "missing": missing, "bias": m - mu, "target": target,
            "population_x": population_x, "ok": target > 1.0 and population_x <= MAX_POPULATION_X}


def half_sample_mode(x: list) -> float:
    """Bickel's half-sample mode: keep shrinking to the shortest half of the sorted sample. Rank-based, so a fat tail
    cannot drag it the way it drags the mean and sd."""
    s = sorted(x)
    while len(s) > 3:
        h = (len(s) + 1) // 2
        i = min(range(len(s) - h + 1), key=lambda j: s[j + h - 1] - s[j])
        s = s[i:i + h]
    if len(s) == 3:
        d1, d2 = s[1] - s[0], s[2] - s[1]
        return (s[0] + s[1]) / 2 if d1 < d2 else (s[1] + s[2]) / 2 if d2 < d1 else s[1]
    return mean(s)


def fit_reflection(x: list, c: float) -> dict:
    """Robust fallback for a symmetric population cut below c: the unseen mass below c equals the visible count above
    2*centre - c, the centre being the densest visible point (half-sample mode). That is exact when the centre is in
    view and an over-estimate when the centre is hidden below the cutoff (then at most half is visible), so the
    estimate is a point only when the density clearly RISES from the cutoff to the centre: `rise` is the z-score of
    the count in a slice around the centre against the count in a same-width slice at the cutoff. bound=True (rise
    below RISE_Z) means "at most this visible, at least this many unseen, bias at least this"."""
    n = len(x)
    centre = half_sample_mode(x)
    w = (centre - c) / 2
    edge = sum(1 for v in x if c <= v < c + w)
    peak = sum(1 for v in x if centre - w / 2 <= v < centre + w / 2)
    rise = (peak - edge) / math.sqrt(max(1.0, peak + edge))
    missing = sum(1 for v in x if v > 2 * centre - c)
    return {"centre": centre, "visible": n / (n + missing), "missing": float(missing), "bias": mean(x) - centre,
            "rise": rise, "bound": rise < RISE_Z}


def apply(subject, kind=None, **opts) -> dict:
    k, val = load_subject(subject, kind or ("series" if isinstance(subject, (list, tuple)) and subject
                                            and not isinstance(subject[0], dict) else None))
    if k in ("items", "table"):
        cols = numeric_columns(val)
        col = str(opts.get("col", cols[0] if cols else ""))
        if col not in cols:
            raise ValueError(f"{NAME}: no numeric column {col!r} (have {cols})")
        skey = next((s for s in STATUS_KEYS if s in val[0]), None)
        if skey:
            alive = [it for it in val if not DEAD.match(str(it[skey]))]
            if not alive or len(alive) == len(val):
                raise ValueError(f"{NAME}: status field '{skey}' does not split the sample")
            ma, mt = mean(it[col] for it in alive), mean(it[col] for it in val)
            f = [{"what": f"{len(val) - len(alive)} of {len(val)} are dead by '{skey}'; survivors' mean {col} {ma:.3g} "
                          f"vs everyone {mt:.3g} (bias {ma - mt:+.3g})", "visible": len(alive) / len(val), "bias": ma - mt}]
            return view(NAME, k, f, f"visible {len(alive)}/{len(val)} = {len(alive) / len(val):.0%}; survivor bias in "
                        f"{col} {ma - mt:+.3g}", visible=round(len(alive) / len(val), 4), bias=round(ma - mt, 6), mode="status")
        x = [float(it[col]) for it in val]
    elif k == "series":
        x, col = val, "value"
    else:
        raise ValueError(f"{NAME} reads a series or items, not {k}")
    if len(x) < 5:
        raise ValueError(f"{NAME} needs >= 5 values, got {len(x)}")
    c = float(opts.get("cutoff", min(x)))
    if c > min(x):
        raise ValueError(f"{NAME}: cutoff {c} is above visible value {min(x)}")
    t = fit_truncated(x, c)
    if t["ok"]:
        f = [{"what": f"fitted population {col} ~ N({t['mu']:.3g}, {t['sigma']:.3g}) cut at {c:.3g} (a = {t['a']:+.2f})"},
             {"what": f"visible fraction {t['visible']:.0%}: {len(x)} seen, about {t['missing']:.0f} unseen below {c:.3g}"},
             {"what": f"survivor bias: visible mean {mean(x):.3g} vs fitted population mean {t['mu']:.3g} ({t['bias']:+.3g})"}]
        if t["visible"] > 0.97:
            f.append({"what": "the sample shows no sign of a cut-off - its left edge looks like a natural tail"})
        return view(NAME, k, f, f"visible {t['visible']:.0%} of an estimated {len(x) + t['missing']:.0f}; bias {t['bias']:+.3g}",
                    visible=round(t["visible"], 4), missing=round(t["missing"], 2), bias=round(t["bias"], 6),
                    mode="truncated", fit="moments")
    # The moment fit is implausible: say so with its numbers, then fall back to the rank-based reflection estimate.
    r = fit_reflection(x, c)
    why = ("is below 1, which no truncated normal can produce (fat tails or a soft filter inflate sd)" if t["target"] <= 1
           else f"puts the cutoff at a = {t['a']:+.2f}, a population {t['population_x']:.3g}x the sample")
    f = [{"what": f"moment fit FAILED: (mean - cutoff)/sd = {t['target']:.2f} {why}; it would claim {t['visible']:.3g} "
                  f"visible of {len(x) + t['missing']:.0f}. Fallback: rank-based reflection about the densest visible "
                  f"point {r['centre']:.3g}", "kind": "diagnostic", "moment_visible": t["visible"],
          "moment_total": round(len(x) + t["missing"])}]
    mirror = 2 * r["centre"] - c
    stats = dict(visible=round(r["visible"], 4), missing=round(r["missing"], 2), bias=round(r["bias"], 6), mode="truncated",
                 centre=round(r["centre"], 6), rise=round(r["rise"], 2), moment_visible=t["visible"])
    if r["bound"]:
        f += [{"what": f"the density does not clearly rise from the cutoff to {r['centre']:.3g} (rise z = {r['rise']:+.1f}), so "
                       f"the population's centre may be hidden below {c:.3g}: AT MOST {r['visible']:.0%} visible, at least "
                       f"{r['missing']:.0f} unseen (the {r['missing']:.0f} visible above {mirror:.3g} mirror the hidden side)"},
              {"what": f"survivor bias: visible mean {mean(x):.3g} is at least {r['bias']:+.3g} above the population mean"}]
        return view(NAME, k, f, f"visible at most {r['visible']:.0%} of at least {len(x) + r['missing']:.0f} (reflection bound; "
                    f"moment fit failed); bias >= {r['bias']:+.3g}", fit="reflection-bound", **stats)
    f += [{"what": f"visible fraction {r['visible']:.0%}: {len(x)} seen, about {r['missing']:.0f} unseen below {c:.3g} "
                   f"(the mirror image of the {r['missing']:.0f} visible above {mirror:.3g}; rise z = {r['rise']:+.1f})"},
          {"what": f"survivor bias: visible mean {mean(x):.3g} vs population centre {r['centre']:.3g} ({r['bias']:+.3g})"}]
    return view(NAME, k, f, f"visible {r['visible']:.0%} of an estimated {len(x) + r['missing']:.0f} (reflection fallback; "
                f"moment fit failed); bias {r['bias']:+.3g}", fit="reflection", **stats)


def _selftest() -> bool:
    import random
    ok = {}
    p = apply(PROBES["items"])
    ok["probe items: sharpe column is fitted with a visible fraction in (0, 1]"] = 0 < p["stats"]["visible"] <= 1
    s = apply(PROBES["series"])
    ok["probe series: three readable findings"] = len(s["findings"]) >= 3 and s["stats"]["mode"] == "truncated"
    rng = random.Random("survivorship-view/selftest")
    pop = [rng.gauss(0, 1) for _ in range(4000)]
    seen = [v for v in pop if v > 0.5]
    q = apply(seen, cutoff=0.5)
    ok["planted truncation at +0.5 of N(0,1): visible fraction ~0.31 recovered within 0.05"] = abs(q["stats"]["visible"] - 0.3085) < 0.05
    ok["planted truncation: bias near the true +0.64 (within 0.15)"] = abs(q["stats"]["bias"] - (mean(seen) - mean(pop))) < 0.15
    ok["normal case still uses the moment fit"] = q["stats"]["fit"] == "moments"
    fat_rng = random.Random("survivorship-view/fat-tails")

    def boxmuller() -> float:
        u1, u2 = fat_rng.random(), fat_rng.random()
        return math.sqrt(-2.0 * math.log(1.0 - u1)) * math.cos(2.0 * math.pi * u2)

    def student_t3() -> float:        # a normal over the root of a chi-square(3)/3 built from three more normals
        return boxmuller() / math.sqrt(sum(boxmuller() ** 2 for _ in range(3)) / 3.0)

    fat = [student_t3() for _ in range(4000)]
    fat_seen = [v for v in fat if v > -0.3]
    w = apply(fat_seen, cutoff=-0.3)
    ok["survey 2026-10-24: Student-t(3) cut at -0.3 - moment fit flagged FAILED, fallback is not 0% visible"] = (
        w["stats"]["fit"] in ("reflection", "reflection-bound") and w["stats"]["visible"] >= 0.3
        and w["findings"][0]["what"].startswith("moment fit FAILED") and not w["summary"].startswith("visible 0%")
        and w["stats"]["moment_visible"] < 0.01)
    ok["fat tails: the reflection fallback lands within 0.1 of the true visible fraction"] = (
        abs(w["stats"]["visible"] - len(fat_seen) / len(fat)) < 0.1)
    hidden = apply([v for v in fat if v > 0.5], cutoff=0.5)
    ok["fat tails with the centre cut away: an upper bound (at most ~55%), not a point and never 0%"] = (
        hidden["stats"]["fit"] == "reflection-bound" and 0.5 <= hidden["stats"]["visible"] <= 0.7
        and "visible at most" in hidden["summary"])
    clear = [fat_rng.gauss(0, 1) for _ in range(6000)] + [60.0] * 6      # a few outliers wreck sd but not the ranks
    clear_seen = [v for v in clear if v > -0.84]
    cv = apply(clear_seen, cutoff=-0.84)
    ok["outliers only: the centre clearly in view gives a point estimate within 0.05 of the true ~80%"] = (
        cv["stats"]["fit"] == "reflection" and abs(cv["stats"]["visible"] - len(clear_seen) / len(clear)) < 0.05)
    items = [{"name": f"f{i}", "ret": r, "status": st} for i, (r, st) in
             enumerate([(0.12, "alive"), (0.08, "alive"), (-0.2, "dead"), (-0.1, "closed"), (0.05, "alive")])]
    st = apply(items)
    ok["status field: 3/5 visible, survivor bias +0.0933 in ret (0.0833 vs -0.01)"] = (
        st["stats"]["visible"] == 0.6 and abs(st["stats"]["bias"] - (0.25 / 3 + 0.01)) < 1e-6)
    try:
        apply([1.0, 2.0, 3.0, 4.0, 5.0], cutoff=3)
        ok["planted bad cutoff above visible values is refused"] = False
    except ValueError:
        ok["planted bad cutoff above visible values is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

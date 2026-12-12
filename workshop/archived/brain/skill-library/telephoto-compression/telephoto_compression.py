"""telephoto-compression - show how distance in time compresses differences between far items (backs telephoto-compression).

    python telephoto_compression.py --selftest
    python telephoto_compression.py <series> [--opt base=2] [--json]
The series is cut into geometric age bins counted back from the latest point (sizes 1, 2, 4, 8, ... with base 2), the
way memory and long charts show the deep past: each far bin collapses into one blob (its mean). For each bin: span,
mean, the variation it hides (within-bin range and sum of squares) and the step it shows to its nearer neighbour.
Variance decomposition: share of total variation lost inside bins for the geometric view versus an even-time view
with the same number of bins, and the share of the lost variation that sits in the far half of the bins.
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, mean, report, run_cli, view  # noqa: E402

NAME = "telephoto-compression"


def geometric_bins(n, base=2.0):
    """[(start, end)] index ranges, newest first, sizes 1, base, base^2, ..."""
    out, end, size = [], n, 1.0
    while end > 0:
        k = max(1, int(round(size)))
        out.append((max(0, end - k), end))
        end -= k
        size *= base
    return out


def _within(x, bins):
    return sum(sum((v - mean(x[a:b])) ** 2 for v in x[a:b]) for a, b in bins)


def apply(subject, kind=None, base=2.0, **opts) -> dict:
    k, x = load_subject(subject, kind)
    if k != "series":
        raise ValueError(f"telephoto-compression reads a series, not {k}")
    if len(x) < 8:
        raise ValueError("telephoto-compression needs 8+ points")
    base = float(base)
    if base <= 1:
        raise ValueError("base must be > 1")
    bins = geometric_bins(len(x), base)
    m = mean(x)
    total = sum((v - m) ** 2 for v in x) or 1e-12
    lost_geo = _within(x, bins)
    nb = len(bins)
    even = [(round(i * len(x) / nb), round((i + 1) * len(x) / nb)) for i in range(nb)]
    lost_even = _within(x, even)
    f, prev = [], None
    for j, (a, b) in enumerate(bins):
        seg = x[a:b]
        mu, hid = mean(seg), max(seg) - min(seg)
        shown = abs(mu - prev) if prev is not None else 0.0
        f.append({"what": f"ages {len(x) - b}-{len(x) - a - 1} ({b - a} pts): seen as {mu:.4g}, hides a range of {hid:.4g}"
                          + (f", shows a step of {shown:.4g} to the nearer bin" if prev is not None else ""),
                  "span": b - a, "hidden": round(hid, 6), "shown": round(shown, 6)})
        prev = mu
    far = bins[nb // 2:]
    far_share = _within(x, far) / lost_geo if lost_geo else 0.0
    summ = (f"{nb} geometric bins hide {lost_geo / total:.0%} of the variation (even-time bins: {lost_even / total:.0%}); "
            f"{far_share:.0%} of what is hidden lies in the far half")
    return view(NAME, k, f, summ, bins=nb, lost_geometric=round(lost_geo / total, 4), lost_even=round(lost_even / total, 4),
                far_share=round(far_share, 4))


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["series"])
    ok["probe series (24 pts): 5 geometric bins 1,2,4,8,9 newest first"] = p["stats"]["bins"] == 5 and [r["span"] for r in p["findings"]] == [1, 2, 4, 8, 9]
    ok["probe series: almost all hidden variation sits in the far half"] = p["stats"]["far_share"] > 0.8
    zig = [(-1.0) ** i * 5 for i in range(63)]   # 63 = 1+2+4+8+16+32: six full bins
    z = apply(zig)
    ok["planted constant-amplitude zigzag: far bins hide large ranges, the newest bin hides none"] = (
        z["findings"][0]["hidden"] == 0 and z["findings"][-1]["hidden"] == 10 and z["stats"]["lost_geometric"] > 0.9)
    ramp = [float(i) for i in range(64)]
    r = apply(ramp)
    ok["planted ramp: the geometric view hides more than the even-time view"] = r["stats"]["lost_geometric"] > r["stats"]["lost_even"]
    ok["geometric_bins covers every index exactly once"] = sorted(i for a, b in geometric_bins(37) for i in range(a, b)) == list(range(37))
    for bad, label in ((PROBES["items"], "items"), ([1.0, 2.0, 3.0], "a 3-point series")):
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

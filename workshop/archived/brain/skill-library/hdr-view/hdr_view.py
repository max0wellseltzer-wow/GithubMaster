"""hdr_view - tone-map numbers so small and large values both keep detail (backs the hdr-view skill).

A linear scale lets one huge value flatten the rest into a single shade. This lens scales the same values two ways
into `bins` shades: linear min-max, and HDR = Reinhard z/(1+|z|) on the robust z = (x - median) / (1.4826 * MAD), then
min-max (linear near the median, saturating in the tails, so one whale cannot take the whole range). It reports how many shades each scale uses, the values the
linear scale crushed together that HDR separates, and the dynamic range (max |x| over min nonzero |x|).

    python hdr_view.py --selftest
    python hdr_view.py <series.csv|items.json> [--opt attr=turnover --opt bins=10] [--json]
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, label_of, load_subject, mad, median, numeric_columns, report, run_cli, sd, view  # noqa: E402

NAME = "hdr-view"
KINDS = {"series", "items", "table"}
SHADES = " .:-=+*#%@"


def _bin(vals, bins):
    lo, hi = min(vals), max(vals)
    return [0 if hi == lo else min(bins - 1, int((v - lo) / (hi - lo) * bins)) for v in vals]


def tone_map(x):
    """Reinhard global operator z/(1+|z|) on the robust z-score: linear near the median, saturating in the tails."""
    s = 1.4826 * mad(x) or sd(x) or 1.0
    m = median(x)
    return [((v - m) / s) / (1 + abs((v - m) / s)) for v in x]


def apply(subject, kind=None, attr=None, bins=10, **opts) -> dict:
    kd, val = load_subject(subject, kind)
    if kd == "series":
        x, labels, attr = list(val), [f"#{i}" for i in range(len(val))], "value"
    elif kd in ("items", "table"):
        cols = numeric_columns(val)
        attr = attr or (cols[0] if cols else None)
        if attr not in cols:
            raise ValueError(f"attribute {attr!r} is not numeric in every row (numeric: {cols})")
        x, labels = [float(r[attr]) for r in val], [label_of(r, i) for i, r in enumerate(val)]
    else:
        raise ValueError(f"hdr-view reads a series or items, not {kd}")
    if len(x) < 3:
        raise ValueError("hdr-view needs >= 3 values")
    bins = max(2, min(len(SHADES), int(bins)))
    lin, hdr = _bin(x, bins), _bin(tone_map(x), bins)
    crushed = [i for i in range(len(x)) if any(lin[j] == lin[i] and hdr[j] != hdr[i] for j in range(len(x)))]
    nz = [abs(v) for v in x if v]
    dyn = max(nz) / min(nz) if nz else 1.0
    shade = lambda b: SHADES[b * (len(SHADES) - 1) // (bins - 1)]
    f = [{"what": f"linear strip |{''.join(shade(b) for b in lin)}|  uses {len(set(lin))} of {bins} shades"},
         {"what": f"HDR strip    |{''.join(shade(b) for b in hdr)}|  uses {len(set(hdr))} of {bins} shades"}]
    groups = {}
    for i in crushed:
        groups.setdefault(lin[i], []).append(i)
    for b, idx in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        f.append({"what": f"linear shade {b} crushes {len(idx)} values ({', '.join(f'{labels[i]}={x[i]:g}' for i in idx[:6])}); "
                          f"HDR spreads them over {len({hdr[i] for i in idx})} shades", "shade": b, "n": len(idx)})
    return view(NAME, kd, f, f"{attr}: dynamic range {dyn:.3g}x; linear uses {len(set(lin))} shades, HDR {len(set(hdr))}; "
                f"{len(crushed)} value(s) recovered from the crush", attr=attr, linear_shades=len(set(lin)),
                hdr_shades=len(set(hdr)), crushed=[labels[i] for i in crushed], dynamic_range=round(dyn, 4), linear_bins=lin, hdr_bins=hdr)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["series"])
    ok["probe series: low dynamic range (< 1.2x), linear already uses all 10 shades"] = (
        p["stats"]["dynamic_range"] < 1.2 and p["stats"]["linear_shades"] == 10)
    it = apply(PROBES["items"], attr="turnover")
    rest = lambda b: [v for v, r in zip(b, PROBES["items"]) if r["name"] != "reversion"]
    ok["probe items: reversion's 3.1 squeezes the other four into shades 0-3 linearly, HDR opens them to >= 6 shades wide"] = (
        max(rest(it["stats"]["linear_bins"])) <= 3 and max(rest(it["stats"]["hdr_bins"])) - min(rest(it["stats"]["hdr_bins"])) >= 6)
    w = apply([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 1000.0])
    ok["planted whale: linear uses 2 shades, HDR >= 5"] = w["stats"]["linear_shades"] == 2 and w["stats"]["hdr_shades"] >= 5
    ok["planted whale: dynamic range is 1000x"] = w["stats"]["dynamic_range"] == 1000
    ev = apply([float(i) for i in range(10)])
    ok["planted even ramp: nothing crushed, both scales use all 10 shades"] = (
        ev["stats"]["crushed"] == [] and ev["stats"]["linear_shades"] == 10)
    tm = tone_map([0.0, 1.0, 2.0, 3.0, 1e6])
    ok["tone_map is monotone and compresses the tail"] = tm == sorted(tm) and tm[-1] < 20
    try:
        apply(PROBES["items"], attr="name")
        ok["planted bad input (non-numeric attr) is refused"] = False
    except ValueError:
        ok["planted bad input (non-numeric attr) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

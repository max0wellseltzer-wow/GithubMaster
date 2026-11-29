"""fisheye - magnify the recent past and compress the distant past on a log-age scale (backs the fisheye skill).

Bar i of an n-bar series has age a = n-1-i (0 = newest). Under the fisheye each bar gets the width
log(a+2) - log(a+1), so the newest bar is widest and the whole view spans log(n+1). Half of the view therefore covers
only the newest sqrt(n+1)-1 bars. The lens reports the recent share of the view, the fisheye-weighted mean and
slope against the flat ones, whether the slope sign flips, and the bars a fisheye resample keeps (ages 0,1,3,7,...).

    python fisheye.py <series.csv|numbers> [--json]
    python fisheye.py --selftest
"""
from __future__ import annotations

import math
import re
import sys
import tempfile
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import as_path, PROBES, load_subject, mean, report, run_cli, sd, view  # noqa: E402

KINDS = {"series"}


def _numbers(subject, kind=None):
    """CLI values or a file of numbers split by spaces and/or commas -> list[float], else None (survey 2026-10-24:
    a space-separated file and numbers as CLI args were refused as text). A rectangular label,value (or wider) CSV
    is left to the loader, which reads a series from its last column."""
    if kind not in (None, "series") or not isinstance(subject, str):
        return None
    text = subject
    if (p := as_path(subject)) is not None and p.is_file():
        text = p.read_text(encoding="utf-8", errors="replace")
    lines = [ln for ln in text.strip().splitlines() if ln.strip()]
    if len(lines) > 1 and lines[0].count(",") >= 1 and len({ln.count(",") for ln in lines}) == 1:
        return None
    try:
        vals = [float(t) for t in re.split(r"[,\s]+", text.strip()) if t]
    except ValueError:
        return None
    return vals if len(vals) >= 2 else None


def _wslope(x, w):
    W = sum(w)
    tm = sum(wi * i for i, wi in enumerate(w)) / W
    xm = sum(wi * v for wi, v in zip(w, x)) / W
    den = sum(wi * (i - tm) ** 2 for i, wi in enumerate(w))
    return 0.0 if den == 0 else sum(wi * (i - tm) * (v - xm) for i, (wi, v) in enumerate(zip(w, x))) / den


def apply(subject, kind=None, **opts) -> dict:
    vals = _numbers(subject, kind)
    k, x = load_subject(vals if vals is not None else subject, kind)
    if k not in KINDS or len(x) < 8:
        raise ValueError(f"fisheye reads a series of 8+ values, not {k}")
    n = len(x)
    w = [math.log(n - i + 1) - math.log(n - i) for i in range(n)]          # age a = n-1-i -> log(a+2)-log(a+1)
    W = sum(w)
    tail = max(1, n // 5)
    tail_share = sum(w[-tail:]) / W
    half = next(j for j in range(1, n + 1) if sum(w[-j:]) >= W / 2)
    fm, flat = sum(a * b for a, b in zip(w, x)) / W, mean(x)
    fs, ls = _wslope(x, w), _wslope(x, [1.0] * n)
    s = sd(x) or 1.0
    keep, a = [], 0
    while a < n:
        keep.append((a, x[n - 1 - a]))
        a = 2 * a + 1
    findings = [
        {"what": f"the newest {tail} of {n} bars ({tail / n:.0%} of the time) fill {tail_share:.0%} of the fisheye view; "
                 f"half the view is the newest {half} bars", "tail_bars": tail, "tail_share": round(tail_share, 3),
         "half_view_bars": half},
        {"what": f"fisheye mean {fm:.4g} vs flat mean {flat:.4g} ({(fm - flat) / s:+.2f} sd): the view reads "
                 f"{'higher' if fm > flat else 'lower'} than the whole record", "fisheye_mean": round(fm, 6),
         "flat_mean": round(flat, 6)},
        {"what": f"fisheye slope {fs:+.4g}/bar vs flat slope {ls:+.4g}/bar"
                 + (" - SIGN FLIPS: the recent bars tell the opposite story" if fs * ls < 0 else " - same direction"),
         "fisheye_slope": round(fs, 6), "flat_slope": round(ls, 6), "flip": fs * ls < 0},
        {"what": "fisheye resample (age:value) " + ", ".join(f"{a}:{v:.4g}" for a, v in keep),
         "kept": keep},
    ]
    return view("fisheye", k, findings, f"newest {half} of {n} bars fill half the view; slope "
                + ("flips" if fs * ls < 0 else "keeps its sign") + f"; mean shifts {(fm - flat) / s:+.2f} sd",
                half_view_bars=half, flip=fs * ls < 0)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["series"])
    ok["probe: half the view is the newest sqrt(25)-1 = 4 bars"] = v["stats"]["half_view_bars"] == 4
    ok["probe: steady uptrend keeps its slope sign"] = not v["stats"]["flip"]
    jump = [100.0] * 90 + [120.0] * 5
    j = apply(jump)
    ok["planted: 5 recent high bars lift the fisheye mean far above the flat mean"] = (
        j["findings"][1]["fisheye_mean"] - j["findings"][1]["flat_mean"] > 5)
    turn = [float(i) for i in range(60)] + [59.0 - 6 * i for i in range(1, 13)]
    t = apply(turn)
    ok["planted: 60-bar rise then a 12-bar slide flips the slope sign (flat +0.44, fisheye -0.45)"] = t["stats"]["flip"]
    ok["resample keeps ages 0,1,3,7,15,31 on 40 bars"] = [a for a, _ in apply(list(range(40)))["findings"][3]["kept"]] == [0, 1, 3, 7, 15, 31]
    flat = v["findings"][1]["flat_mean"]
    spaced, comma = " ".join(f"{b:g}" for b in PROBES["series"]), ",".join(f"{b:g}" for b in PROBES["series"])
    label = ("CLI shape: space- or comma-separated numbers (args or a FILE) are the probe series; "
             "an index,value CSV still reads its value column (survey 2026-10-24)")
    try:
        with tempfile.TemporaryDirectory() as tmp:
            fp = Path(tmp) / "space.txt"
            fp.write_text(spaced + "\n", encoding="utf-8")
            from_file = apply(str(fp))["findings"][1]["flat_mean"]
        ok[label] = (apply(spaced)["stats"]["half_view_bars"] == 4 and apply(comma)["findings"][1]["flat_mean"] == flat
                     and from_file == flat
                     and apply("\n".join(f"{i},{b}" for i, b in enumerate(PROBES["series"])))["findings"][1]["flat_mean"] == flat)
    except ValueError as e:
        ok[f"{label}: {e}"] = False
    try:
        apply(PROBES["text"])
        ok["planted bad input (text) is refused"] = False
    except ValueError:
        ok["planted bad input (text) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("fisheye", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

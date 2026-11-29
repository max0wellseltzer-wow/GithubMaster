"""ascii-sketch - see a series' shape in the terminal: an ASCII sparkline and a line chart (backs ascii-sketch).

    python ascii_sketch.py --selftest
    python ascii_sketch.py <series file> [--opt width=60] [--opt height=10] [--json]
Pure ASCII (safe on a cp1252 Windows console). The series is bucketed to `width` columns (bucket mean). Sparkline:
8 levels ' .:-=+*#'. Chart: `height` rows with y labels; each column's value is '*', the vertical path between
neighbouring columns is '|', and the overall high, low and last bucket are marked '^', 'v' and 'o'.
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, mean, report, run_cli, view  # noqa: E402

NAME = "ascii-sketch"
LEVELS = " .:-=+*#"


def bucket(x, width):
    if len(x) <= width:
        return list(x)
    edges = [round(i * len(x) / width) for i in range(width + 1)]
    return [mean(x[a:b]) for a, b in zip(edges, edges[1:])]


def sparkline(x):
    lo, hi = min(x), max(x)
    return "".join(LEVELS[0 if hi == lo else min(7, int((v - lo) / (hi - lo) * 8))] for v in x)


def chart(x, height):
    lo, hi = min(x), max(x)
    row = lambda v: 0 if hi == lo else round((v - lo) / (hi - lo) * (height - 1))
    rows = [row(v) for v in x]
    grid = [[" "] * len(x) for _ in range(height)]
    for c, r in enumerate(rows):
        if c:
            a, b = sorted((rows[c - 1], r))
            for rr in range(a + 1, b):
                grid[rr][c] = "|"
        grid[r][c] = "*"
    imax, imin = rows.index(max(rows)), rows.index(min(rows))
    grid[rows[imax]][imax], grid[rows[imin]][imin], grid[rows[-1]][len(x) - 1] = "^", "v", "o"
    lab = lambda r: f"{lo + (hi - lo) * r / max(1, height - 1):>10.4g} |"
    return [lab(r) + "".join(grid[r]) for r in range(height - 1, -1, -1)] + [" " * 11 + "+" + "-" * len(x)]


def apply(subject, kind=None, width: float = 60, height: float = 10, **opts) -> dict:
    k, x = load_subject(subject, kind)
    if k != "series":
        raise ValueError(f"{NAME} reads a series, not {k}")
    if len(x) < 2 or int(width) < 2 or int(height) < 2:
        raise ValueError(f"{NAME} needs >= 2 points, width >= 2 and height >= 2")
    b = bucket(x, int(width))
    lines = chart(b, int(height))
    spark = sparkline(b)
    pos = 0.0 if max(x) == min(x) else (x[-1] - min(x)) / (max(x) - min(x))
    f = [{"what": f"sparkline [{spark}]", "sparkline": spark}] + [{"what": ln, "chart_row": i} for i, ln in enumerate(lines)]
    return view(NAME, "series", f, f"{len(x)} points in {len(b)} columns; low {min(x):g} (v), high {max(x):g} (^), "
                f"last {x[-1]:g} (o) sits at {pos:.0%} of the range", sparkline=spark, last_pct=round(pos, 3), columns=len(b))


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["series"])
    sp = p["stats"]["sparkline"]
    ok["probe: sparkline has one char per point and the crash dips to the bottom level"] = (
        len(sp) == 24 and sp[9] == " " and sp[22] == "#")
    rows = [d["what"] for d in p["findings"] if "chart_row" in d]
    ok["probe: chart has 10 rows plus an axis, the high '^' on the top row and the low 'v' on the bottom"] = (
        len(rows) == 11 and "^" in rows[0] and "v" in rows[9])
    ok["probe: last close 109.8 sits at 97% of the range"] = abs(p["stats"]["last_pct"] - 0.969) < 0.01
    up = apply(list(range(100)), width=10, height=5)
    ok["planted 100-point ramp buckets to 10 rising columns"] = up["stats"]["columns"] == 10 and up["stats"]["sparkline"] == "".join(
        sorted(up["stats"]["sparkline"], key=LEVELS.index))
    v = apply([5, 1, 5], width=3, height=5)
    ok["planted V draws the vertical path with '|'"] = any("|" in d["what"][12:] for d in v["findings"] if "chart_row" in d)
    ok["output is pure ASCII"] = all(ord(c) < 128 for d in p["findings"] for c in d["what"])
    try:
        apply("no numbers here", kind="text")
        ok["planted bad input (text) is refused"] = False
    except ValueError:
        ok["planted bad input (text) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

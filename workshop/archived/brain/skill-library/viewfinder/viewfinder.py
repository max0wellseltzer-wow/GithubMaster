"""viewfinder - state the frame of an analysis: what was kept in view and what was cropped out first (backs viewfinder).

Text: pulls frame clauses by heuristic regex into five frame edges - time (years, since, last N days), universe (only,
top N, named markets), threshold (at least, above, >), source (data from / via X) and sample (N trades / bars / rows)
- and separately the crop clauses (excluding, except, without, dropped, filtered out, delisted). Edges with no
clause at all are reported as UNSTATED: the frame exists but nobody said where it is. Table: the frame is the row
count, each numeric column's range and each text column's levels; crops are gaps in an evenly stepped index
column, constant columns and values piled on a hard floor or ceiling (clipped / censored).

    python viewfinder.py --selftest
    python viewfinder.py <note.md|table.csv> [--json]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, diff, load_subject, median, numeric_columns, report, run_cli, sentences, view  # noqa: E402

NAME = "viewfinder"
KINDS = {"text", "table", "items"}
EDGES = {
    "time": r"\b(?:19|20)\d\d\b|\bsince\b|\blast \d+ \w+|\bnext week\b|\bfrom \w+ to \w+|\bbetween \w+ and\b|\bdaily\b|\bnightly\b|\bhourly\b",
    "universe": r"\bonly\b|\btop \d+\b|\bS&P\b|\bcrypto\b|\bstocks?\b|\bequit(?:y|ies)\b|\bETFs?\b|\bfutures\b|\buniverse\b",
    "threshold": r"\bat least\b|\babove\b|\bbelow\b|\bminimum\b|\bmax(?:imum)?\b \d|[<>]=?\s*\d|\bunder \d|\bover \d",
    "source": r"\bdata (?:came )?from\b|\bvia\b|\bfrom (?:TradingView|Alpaca|Kalshi|Polymarket|Yahoo|[A-Z][a-zA-Z]+)\b",
    "sample": r"\b\d[\d,]*\s*(?:trades?|bars?|rows?|days?|symbols?|tickers?|markets?|samples?)\b",
}
CROP = r"\bexclud\w*|\bexcept\b|\bwithout\b|\bdropped\b|\bremoved?\b|\bfiltered out\b|\bdelisted\b|\bskip\w*"


def _text(t):
    f, hit = [], {e: [] for e in EDGES}
    crops = []
    for s in sentences(t):
        for e, pat in EDGES.items():
            m = re.search(pat, s, re.I if e != "source" else 0)
            if m:
                hit[e].append(m.group(0))
                f.append({"what": f"inside the frame [{e}] '{m.group(0)}' in: {s[:90]}", "edge": e})
        if re.search(CROP, s, re.I):
            crops.append(s)
            f.append({"what": f"cropped out: {s[:110]}", "edge": "crop"})
    unstated = [e for e in EDGES if not hit[e]]
    for e in unstated:
        f.append({"what": f"UNSTATED edge [{e}]: no clause says where the frame's {e} boundary sits", "edge": e})
    return f, (f"frame: {len(EDGES) - len(unstated)} of {len(EDGES)} edges stated, {len(crops)} explicit crop(s), "
               f"unstated: {', '.join(unstated) or 'none'}"), dict(stated={e: v for e, v in hit.items() if v},
                                                                unstated=unstated, crops=len(crops))


def _table(rows):
    if not rows:
        raise ValueError("empty table")
    cols, f, crops = numeric_columns(rows), [], []
    f.append({"what": f"frame holds {len(rows)} rows x {len(rows[0])} columns", "edge": "size"})
    for c in rows[0]:
        vals = [r.get(c) for r in rows]
        if c in cols:
            lo, hi = min(vals), max(vals)
            f.append({"what": f"inside: {c} spans {lo:g}..{hi:g}", "edge": "range"})
            if lo == hi:
                crops.append(f"{c} constant")
                f.append({"what": f"cropped: {c} never varies ({lo:g}) - its variation was framed out", "edge": "crop"})
                continue
            d = diff(vals)
            if len(vals) >= 4 and all(x > 0 for x in d):
                step = median(d)
                gaps = [(vals[i], vals[i + 1]) for i, x in enumerate(d) if x > 1.5 * step]
                for a, b in gaps:
                    crops.append(f"{c} gap {a:g}->{b:g}")
                    f.append({"what": f"cropped: index {c} steps {step:g} but jumps {a:g} -> {b:g} "
                                      f"(~{round((b - a) / step) - 1} missing)", "edge": "crop"})
            for side, edge in (("floor", lo), ("ceiling", hi)):
                k = sum(v == edge for v in vals)
                if len(vals) >= 6 and k >= max(3, len(vals) * 0.2):
                    crops.append(f"{c} {side}")
                    f.append({"what": f"cropped: {k} of {len(vals)} {c} values sit exactly on the {side} {edge:g} "
                                      f"(clipped or censored)", "edge": "crop"})
        else:
            lv = sorted({str(v) for v in vals})
            f.append({"what": f"inside: {c} has {len(lv)} level(s): {', '.join(lv[:8])}", "edge": "levels"})
            if len(lv) == 1 and len(rows) > 1:
                crops.append(f"{c} single level")
                f.append({"what": f"cropped: every row has {c}={lv[0]} - all other {c} values were framed out", "edge": "crop"})
    return f, f"frame: {len(rows)} rows, {len(cols)} numeric ranges; {len(crops)} crop sign(s)", dict(crops=crops)


def apply(subject, kind=None, **opts) -> dict:
    kd, val = load_subject(subject, kind)
    if kd == "text":
        f, s, st = _text(val)
    elif kd in ("table", "items"):
        f, s, st = _table(val)
    else:
        raise ValueError(f"viewfinder reads a text or a table, not {kd}")
    return view(NAME, kd, f, s, **st)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"])
    ok["probe text: source (TradingView) and time (next week / nightly) edges stated"] = (
        "source" in p["stats"]["stated"] and "time" in p["stats"]["stated"])
    ok["probe text: universe and sample edges are UNSTATED"] = {"universe", "sample"} <= set(p["stats"]["unstated"])
    pl = apply("We tested only S&P 500 stocks since 2015, excluding delisted names. Data from Alpaca, 1,200 trades.")
    ok["planted text: all five edges stated except threshold, one crop"] = (
        pl["stats"]["unstated"] == ["threshold"] and pl["stats"]["crops"] == 1)
    tab = [{"day": float(d), "pnl": p, "venue": "x", "fee": 1.0} for d, p in
           zip([1, 2, 3, 4, 8, 9, 10, 11, 12, 13], [-5.0, -5.0, 1.0, 2.0, -5.0, -1.0, 3.0, 0.5, -5.0, 4.0])]
    t = apply(tab, kind="table")
    ok["planted table: day gap 4->8 found"] = "day gap 4->8" in t["stats"]["crops"]
    ok["planted table: constant fee, single venue and floor-clipped pnl found"] = (
        {"fee constant", "venue single level", "pnl floor"} <= set(t["stats"]["crops"]))
    ok["probe items: no crops in the clean probe table"] = apply(PROBES["items"])["stats"]["crops"] == []
    try:
        apply(PROBES["series"])
        ok["planted bad input (series) is refused"] = False
    except ValueError:
        ok["planted bad input (series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

"""freeze-frame - the cross-section of data as known at time t, with no future rows (backs the freeze-frame skill).

Takes a table/items subject with a time column (date, time, timestamp, ts, asof, t) and, if present, a known-at
column (known_at, published, available, reported, revised, settled). Rows stamped after t are FUTURE; rows stamped
on or before t but only known after t are LOOK-AHEAD traps (the classic backtest leak). The frozen view keeps the
rest. For every numeric column the lens compares the frozen mean with the full mean, and for each entity (name,
symbol, ticker, id) it compares its last value as of t with its final value. With no time column, row order is the
clock and t defaults to the middle row. ISO dates compare as text.

    python freeze_frame.py rows.csv --opt t=2026-10-01
    python freeze_frame.py --selftest
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import load_subject, view, run_cli, report, PROBES, mean  # noqa: E402

KINDS = {"table", "items"}
TIME_KEYS = ("date", "time", "timestamp", "ts", "asof", "as_of", "t", "day")
KNOWN_KEYS = ("known_at", "published", "available", "reported", "revised", "settled", "known")
ENTITY_KEYS = ("name", "symbol", "ticker", "id", "entity", "market")


def _key(row, names):
    low = {k.lower(): k for k in row}
    return next((low[n] for n in names if n in low), None)


def _cmp(v):
    return (0, float(v)) if isinstance(v, (int, float)) else (1, str(v))


def apply(subject, kind=None, t=None, **opts) -> dict:
    forced = kind
    kind, rows = load_subject(subject, kind)
    if kind == "series" and forced is None and isinstance(subject, str) and (
            "," in subject or subject.lower().endswith(".csv")):
        kind, rows = load_subject(subject, "table")          # a dated CSV whose last column is numeric
    if kind not in KINDS or not isinstance(rows, list) or not rows or not isinstance(rows[0], dict):
        raise ValueError(f"freeze-frame reads a table or items, not {kind}")
    tk, kk, ek = _key(rows[0], TIME_KEYS), _key(rows[0], KNOWN_KEYS), _key(rows[0], ENTITY_KEYS)
    stamp = (lambda i, r: r[tk]) if tk else (lambda i, r: i)
    if t is None:
        t = sorted((stamp(i, r) for i, r in enumerate(rows)), key=_cmp)[(len(rows) - 1) // 2]
    tc = _cmp(t)
    frozen, future, leak = [], [], []
    for i, r in enumerate(rows):
        if _cmp(stamp(i, r)) > tc:
            future.append(i)
        elif kk and r.get(kk) not in (None, "") and _cmp(r[kk]) > tc:
            leak.append(i)
        else:
            frozen.append(i)
    findings = [{"what": f"LOOK-AHEAD row {i}: stamped {stamp(i, rows[i])} but known only at {rows[i][kk]} - "
                         f"invisible at t", "row": i, "kind": "leak"} for i in leak]
    if not frozen:
        # A t before anything was known is a finding, not a crash (the 2026-10-24 survey hit ValueError here):
        # the view still reports 0 visible, the future rows and the look-ahead leaks.
        findings.append({"what": f"nothing was known at t={t}: 0/{len(rows)} rows visible ({len(future)} future, "
                                 f"{len(leak)} look-ahead leak(s))", "kind": "empty"})
    nums = [k for k in rows[0] if k not in (tk, kk) and all(isinstance(r.get(k), (int, float)) for r in rows)]
    for k in nums:
        am = mean(r[k] for r in rows)
        if not frozen:
            findings.append({"what": f"column {k}: no value visible as of t (full mean {am:.4g})",
                             "column": k, "kind": "column", "shift": None})
            continue
        fm = mean(rows[i][k] for i in frozen)
        rel = (fm - am) / abs(am) if am else 0.0
        findings.append({"what": f"column {k}: mean as of t {fm:.4g} vs full {am:.4g} ({rel:+.0%} hindsight shift)",
                         "column": k, "kind": "column", "shift": round(rel, 4)})
    if ek and nums:
        k = nums[0]
        for ent in dict.fromkeys(r.get(ek) for r in rows):
            fr = [i for i in frozen if rows[i].get(ek) == ent]
            last = [i for i, r in enumerate(rows) if r.get(ek) == ent][-1]
            seen = f"{rows[fr[-1]][k]:.4g}" if fr else "NOT YET VISIBLE"
            if not fr or fr[-1] != last:
                findings.append({"what": f"entity {ent}: {k} as of t {seen}, final {rows[last][k]:.4g}",
                                 "entity": ent, "kind": "entity"})
    findings.sort(key=lambda f: {"empty": 0, "leak": 1, "entity": 2, "column": 3}[f["kind"]])
    clock = f"column '{tk}'" if tk else "row order"
    summary = (f"frozen at t={t} ({clock}): {len(frozen)}/{len(rows)} rows visible, {len(future)} future, "
               f"{len(leak)} look-ahead leak(s)" + ("" if kk else "; no known-at column, so leaks cannot be seen"))
    return view("freeze-frame", kind, findings, summary, t=t, visible=len(frozen), future=len(future),
                leaks=len(leak), clock=clock)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["items"])
    ok["probe items: row order is the clock, t = middle row 2, 3 rows visible"] = (
        v["stats"]["clock"] == "row order" and v["stats"]["visible"] == 3 and v["stats"]["future"] == 2)
    ok["probe items: hidden rows shift the sharpe mean"] = any(
        f.get("column") == "sharpe" and f["shift"] != 0 for f in v["findings"])
    rows = [{"date": "2026-10-01", "known_at": "2026-10-01", "symbol": "SPY", "close": 100.0},
            {"date": "2026-10-02", "known_at": "2026-10-05", "symbol": "SPY", "close": 90.0},
            {"date": "2026-10-03", "known_at": "2026-10-03", "symbol": "QQQ", "close": 50.0},
            {"date": "2026-10-06", "known_at": "2026-10-06", "symbol": "SPY", "close": 120.0}]
    p = apply(rows, kind="table", t="2026-10-03")
    ok["planted: the 10-02 bar known on 10-05 is a look-ahead leak"] = p["stats"]["leaks"] == 1 and p["findings"][0]["row"] == 1
    ok["planted: the 10-06 row is future"] = p["stats"]["future"] == 1 and p["stats"]["visible"] == 2
    ok["planted: SPY as of t is 100, final 120"] = any(
        f.get("entity") == "SPY" and "100" in f["what"] and "120" in f["what"] for f in p["findings"])
    ok["CSV text with a date column parses as a table"] = apply(
        "date,close\n2026-01-01,1\n2026-01-02,2\n2026-01-03,3", t="2026-01-02")["stats"]["visible"] == 2
    late = [{"date": "2026-10-09", "known_at": "2026-10-12", "symbol": "SPY", "close": 101.5},
            {"date": "2026-10-10", "known_at": "2026-10-11", "symbol": "QQQ", "close": 50.25},
            {"date": "2026-10-13", "known_at": "2026-10-13", "symbol": "SPY", "close": 103.0}]
    e = apply(late, kind="table", t="2026-10-10")
    ok["survey 2026-10-24: a t before anything was known reports 0 visible, 1 future, 2 leaks instead of crashing"] = (
        (e["stats"]["visible"], e["stats"]["future"], e["stats"]["leaks"]) == (0, 1, 2)
        and "0/3 rows visible" in e["summary"] and e["findings"][0]["kind"] == "empty")
    try:
        apply(PROBES["series"])
        ok["planted bad input (series) refused"] = False
    except ValueError:
        ok["planted bad input (series) refused"] = True
    return report(ok)


def main(argv):
    return run_cli("freeze-frame", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

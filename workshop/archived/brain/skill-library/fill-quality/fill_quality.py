"""fill_quality - realized slippage of every fill against the quote tv-exec saw at decision time (backs fill-quality).

    python fill_quality.py CHAIN [--assumed-bps 5] [--fee-bps 0] [--by symbol|side|order_type|strategy] [--json]
    python fill_quality.py --csv fills.csv [--assumed-bps 5]     # columns: symbol,side,order_type,bid,ask,fill_price,qty,decision_time,fill_time
    python fill_quality.py --selftest

For each fill: cost vs MID in basis points (+ = paid more than the mid for a buy / got less for a sell), cost
BEYOND THE TOUCH (vs the ask for a buy, the bid for a sell; + = worse than the quoted side), the half-spread the
quote implied, and the time from decision to fill. Groups by symbol (default), side, order type or strategy: n,
mean, median, p90, worst, share adverse. Against the per-side cost the backtest assumed (--assumed-bps, plus
--fee-bps) it says COSTS_OK, COSTS_UNDERSTATED or INCONCLUSIVE with a normal-approximation 90% interval of the mean,
and TOO_FEW under 20 fills (the figures are still printed). Read-only.
"""
from __future__ import annotations

import csv
import json
import math
import statistics
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "exec-daybook"))
from execchain import F, fills, read_chain, roundtrip_rows, synth_chain  # noqa: E402

MIN_N = 20


def _t(s):
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return None


def measure(rows: list[dict]) -> tuple[list[dict], int]:
    """Per-fill measurements; rows without a usable quote are counted, not measured."""
    out, skipped = [], 0
    for r in rows:
        bid, ask, px = r.get("bid"), r.get("ask"), r.get("price")
        if bid is None or ask is None or px is None or bid <= 0 or ask <= 0 or bid > ask:
            skipped += 1
            continue
        sign = 1 if r["side"] == "buy" else -1
        mid = (bid + ask) / 2
        touch = ask if sign == 1 else bid
        t0, t1 = _t(r.get("decision_time") or r.get("quote_time")), _t(r.get("time"))
        out.append({"symbol": r["symbol"], "side": r["side"], "order_type": r.get("order_type", "?"),
                    "strategy": r.get("strategy", "?"), "qty": r.get("qty"), "price": px,
                    "vs_mid_bps": float(sign * (px - mid) / mid * 10000),
                    "beyond_touch_bps": float(sign * (px - touch) / touch * 10000),
                    "half_spread_bps": float((ask - bid) / 2 / mid * 10000),
                    "seconds_to_fill": None if (t0 is None or t1 is None) else (t1 - t0).total_seconds()})
    return out, skipped


def _stats(xs: list[float]) -> dict:
    if not xs:
        return {"n": 0}
    s = sorted(xs)
    p90 = s[min(len(s) - 1, math.ceil(0.9 * len(s)) - 1)]
    return {"n": len(s), "mean": statistics.fmean(s), "median": statistics.median(s), "p90": p90, "worst": s[-1],
            "share_adverse": sum(1 for x in s if x > 0) / len(s)}


def group(meas: list[dict], by: str = "symbol") -> dict:
    keys = sorted({m[by] for m in meas})
    out = {}
    for k in keys:
        g = [m for m in meas if m[by] == k]
        out[k] = {"vs_mid": _stats([m["vs_mid_bps"] for m in g]),
                  "beyond_touch": _stats([m["beyond_touch_bps"] for m in g]),
                  "half_spread": _stats([m["half_spread_bps"] for m in g]),
                  "seconds_to_fill": _stats([m["seconds_to_fill"] for m in g if m["seconds_to_fill"] is not None])}
    return out


def verdict(meas: list[dict], assumed_bps: float, fee_bps: float = 0.0) -> dict:
    xs = [m["vs_mid_bps"] + fee_bps for m in meas]
    n = len(xs)
    if n == 0:
        return {"verdict": "NO_FILLS", "n": 0, "assumed_bps": assumed_bps}
    mean = statistics.fmean(xs)
    se = (statistics.stdev(xs) / math.sqrt(n)) if n > 1 else float("inf")
    lo, hi = mean - 1.645 * se, mean + 1.645 * se
    if n < MIN_N:
        v = "TOO_FEW"
    elif lo > assumed_bps:
        v = "COSTS_UNDERSTATED"
    elif hi < assumed_bps:
        v = "COSTS_OK"
    else:
        v = "INCONCLUSIVE"
    return {"verdict": v, "n": n, "assumed_bps": assumed_bps, "fee_bps": fee_bps, "realized_mean_bps": mean,
            "ci90": [lo, hi], "excess_bps": mean - assumed_bps}


def from_csv(path: Path) -> list[dict]:
    rows = []
    with path.open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            rows.append({"symbol": r["symbol"], "side": r["side"].lower(), "order_type": r.get("order_type", "?"),
                         "strategy": r.get("strategy", "?"), "bid": F(r["bid"]) if r.get("bid") else None,
                         "ask": F(r["ask"]) if r.get("ask") else None, "price": F(r["fill_price"]),
                         "qty": F(r["qty"]) if r.get("qty") else None, "decision_time": r.get("decision_time"),
                         "time": r.get("fill_time"), "orphan": False})
    return rows


def render(groups: dict, v: dict, skipped: int, by: str) -> str:
    L = [f"FILL QUALITY  ({v['n']} fills measured, {skipped} without a usable quote)  grouped by {by}",
         f"  {by:<14} {'n':>4} {'vs mid bps':>22} {'beyond touch':>14} {'half-spread':>12} {'adverse':>8} {'fill s':>8}"]
    for k, g in groups.items():
        a, b, h, t = g["vs_mid"], g["beyond_touch"], g["half_spread"], g["seconds_to_fill"]
        if not a["n"]:
            continue
        L.append(f"  {str(k):<14} {a['n']:>4} mean {a['mean']:>6.1f} med {a['median']:>6.1f} p90 {a['p90']:>6.1f}"
                 f" {b['mean']:>14.1f} {h['mean']:>12.1f} {a['share_adverse']:>8.0%}"
                 f" {(t['median'] if t.get('n') else float('nan')):>8.1f}")
    if v["verdict"] == "NO_FILLS":
        L.append("  VERDICT NO_FILLS")
        return "\n".join(L)
    lo, hi = v["ci90"]
    L.append(f"  realized mean cost vs mid {v['realized_mean_bps']:.1f} bps (+fees {v['fee_bps']:g}); 90% interval "
             f"[{lo:.1f}, {hi:.1f}]; backtest assumed {v['assumed_bps']:g} bps per side")
    L.append(f"  VERDICT {v['verdict']}" + {"TOO_FEW": f" (under {MIN_N} fills: the figures are early)",
                                            "COSTS_UNDERSTATED": " - redo the net-of-cost verdicts with the realized cost",
                                            "COSTS_OK": "", "INCONCLUSIVE": " - more fills before the cost model is judged"}[v["verdict"]])
    return "\n".join(L)


def _selftest() -> bool:
    import tempfile
    ok = {}
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "chain.jsonl"
        rows = []
        for i in range(25):           # buys fill at the ask (+1 tick on 5 of them), sells fill at the bid
            t0, t1 = f"2026-10-21T10:{i:02d}:00+00:00", f"2026-10-21T10:{i:02d}:02+00:00"
            if i % 2 == 0:
                px = "100.06" if i % 10 == 0 else "100.05"
                rows += roundtrip_rows(f"b{i}", "s", f"d{i}", "F", "buy", 1, "99.95", "100.05", px, t0, t1)
            else:
                rows += roundtrip_rows(f"s{i}", "s", f"d{i}", "G", "sell", 1, "49.98", "50.02", "49.98", t0, t1)
        rows += roundtrip_rows("x", "s", "dx", "H", "buy", 1, "0", "0", "1", "2026-10-21T11:00:00+00:00",
                               "2026-10-21T11:00:01+00:00")            # unusable quote
        synth_chain(p, rows)
        fs = fills(read_chain(p)[0])
        meas, skipped = measure(fs)
        ok["25 measured, 1 skipped for a bad quote"] = len(meas) == 25 and skipped == 1
        g = group(meas, "symbol")
        ok["a sell at the bid costs the half-spread vs mid (4 bps) and 0 beyond the touch"] = (
            abs(g["G"]["vs_mid"]["mean"] - 4.0) < 1e-6 and abs(g["G"]["beyond_touch"]["mean"]) < 1e-9)
        ok["buys: 5 bps at the ask, 3 of 13 one tick beyond"] = (
            g["F"]["beyond_touch"]["share_adverse"] == 3 / 13 and abs(g["F"]["half_spread"]["mean"] - 5.0) < 1e-6)
        ok["time to fill 2 s"] = g["F"]["seconds_to_fill"]["median"] == 2.0
        v1 = verdict(meas, assumed_bps=1.0)
        ok["assumed 1 bps vs realized ~4.7: COSTS_UNDERSTATED"] = v1["verdict"] == "COSTS_UNDERSTATED"
        v2 = verdict(meas, assumed_bps=8.0)
        ok["assumed 8 bps: COSTS_OK"] = v2["verdict"] == "COSTS_OK"
        v3 = verdict(meas[:10], assumed_bps=1.0)
        ok["10 fills: TOO_FEW"] = v3["verdict"] == "TOO_FEW"
        ok["fees are added to the realized cost"] = verdict(meas, 8.0, fee_bps=10)["verdict"] == "COSTS_UNDERSTATED"
        c = Path(td) / "f.csv"
        c.write_text("symbol,side,order_type,bid,ask,fill_price,qty,decision_time,fill_time\n"
                     "F,BUY,market,10,10.10,10.10,1,2026-10-21T10:00:00+00:00,2026-10-21T10:00:03+00:00\n", encoding="utf-8")
        m2, _ = measure(from_csv(c))
        ok["csv input measures the same way"] = len(m2) == 1 and abs(m2[0]["vs_mid_bps"] - 49.75) < 0.01
        ok["render names the verdict"] = "VERDICT COSTS_UNDERSTATED" in render(g, v1, skipped, "symbol")
    for k, v in ok.items():
        print(("PASS" if v else "FAIL"), k)
    return all(ok.values())


def _arg(argv, flag, default=None):
    return argv[argv.index(flag) + 1] if flag in argv else default


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if "--csv" in argv:
        rows = from_csv(Path(_arg(argv, "--csv")))
    else:
        path = Path(argv[0])
        if not path.exists():
            print(f"no chain at {path}")
            return 2
        rows = [r for r in fills(read_chain(path)[0]) if not r["orphan"]]
    by = _arg(argv, "--by", "symbol")
    meas, skipped = measure(rows)
    g = group(meas, by)
    v = verdict(meas, float(_arg(argv, "--assumed-bps", "5")), float(_arg(argv, "--fee-bps", "0")))
    if "--json" in argv:
        print(json.dumps({"groups": g, "verdict": v, "skipped": skipped}, indent=2, default=str))
    else:
        print(render(g, v, skipped, by))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

"""gated-divergence: cross-venue price divergence for CONFIRMED pairs only.

pairs.csv : pair_id,venue_a,market_a,venue_b,market_b,status   (status CONFIRMED / anything else is gated out)
quotes.csv: venue,market,ts,price                               (ts = epoch seconds or ISO 8601)

python gated_divergence.py pairs.csv quotes.csv [--fee 0.01] [--max-skew 300] [--json]
python gated_divergence.py --selftest
Paper only: it measures, it never trades.
"""
import argparse, csv, json, math, sys, tempfile
from bisect import bisect_right
from datetime import datetime, timezone
from pathlib import Path


def parse_ts(s):
    s = str(s).strip()
    try:
        return float(s)
    except ValueError:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.timestamp()


def load_quotes(rows):
    q = {}
    for r in rows:
        q.setdefault((r["venue"].strip(), r["market"].strip()), []).append((parse_ts(r["ts"]), float(r["price"])))
    for k in q:
        q[k].sort()
    return q


def asof(series, t):
    """latest (ts, price) at or before t, else None"""
    i = bisect_right([s[0] for s in series], t)
    return series[i - 1] if i else None


def align(a, b, max_skew):
    """as-of join on the union of both legs' timestamps; keep points where both legs are within max_skew"""
    out = []
    for t in sorted({s[0] for s in a} | {s[0] for s in b}):
        qa, qb = asof(a, t), asof(b, t)
        if qa and qb and t - qa[0] <= max_skew and t - qb[0] <= max_skew:
            out.append((t, qa[1] - qb[1]))
    return out


def evaluate(pairs, quotes, fee=0.01, max_skew=300.0):
    res, legs = [], {}
    for p in pairs:
        if p["status"].strip().upper() == "CONFIRMED":
            for leg in ((p["venue_a"], p["market_a"]), (p["venue_b"], p["market_b"])):
                legs.setdefault((leg[0].strip(), leg[1].strip()), []).append(p["pair_id"])
    for p in pairs:
        pid, st = p["pair_id"], p["status"].strip().upper()
        if st != "CONFIRMED":
            res.append({"pair": pid, "label": "GATED-OUT", "status": st})
            continue
        ka = (p["venue_a"].strip(), p["market_a"].strip())
        kb = (p["venue_b"].strip(), p["market_b"].strip())
        dup = sorted({x for k in (ka, kb) for x in legs[k] if x != pid})
        a, b = quotes.get(ka, []), quotes.get(kb, [])
        r = {"pair": pid, "dup_legs": dup}
        if not a or not b:
            r.update(label="NO-DATA")
            res.append(r)
            continue
        al = align(a, b, max_skew)
        now = max(a[-1][0], b[-1][0])
        if not al or al[-1][0] < now:
            r.update(label="STALE", n=len(al))
            res.append(r)
            continue
        d = al[-1][1]
        hist = [x[1] for x in al[:-1]]
        z = None
        if len(hist) >= 3:
            m = sum(hist) / len(hist)
            sd = math.sqrt(sum((h - m) ** 2 for h in hist) / (len(hist) - 1))
            z = (d - m) / sd if sd > 0 else None
        net = abs(d) - 2 * fee
        r.update(n=len(al), divergence=round(d, 6), net_after_fees=round(net, 6),
                 z=None if z is None else round(z, 3),
                 direction="buy B / sell A" if d > 0 else "buy A / sell B",
                 label=("DUPLICATE-LEG " if dup else "") + ("OPEN" if net > 0 else "INSIDE-FEES"))
        res.append(r)
    return res


def read_csv(p):
    with open(p, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def render(res):
    lines = []
    for r in res:
        if r["label"] == "GATED-OUT":
            lines.append(f"{r['pair']:<14} GATED-OUT (status {r['status']} - not computed)")
        elif "divergence" in r:
            lines.append(f"{r['pair']:<14} {r['label']:<12} div {r['divergence']:+.4f} net {r['net_after_fees']:+.4f} "
                         f"z {r['z']} n {r['n']} ({r['direction']})" + (f" shares a leg with {r['dup_legs']}" if r["dup_legs"] else ""))
        else:
            lines.append(f"{r['pair']:<14} {r['label']}")
    return "\n".join(lines)


def _selftest():
    ok = True

    def check(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    pairs = [
        dict(pair_id="P1", venue_a="K", market_a="m1", venue_b="P", market_b="x1", status="CONFIRMED"),
        dict(pair_id="P2", venue_a="K", market_a="m2", venue_b="P", market_b="x2", status="CANDIDATE"),
        dict(pair_id="P3", venue_a="K", market_a="m3", venue_b="P", market_b="x3", status="confirmed"),
        dict(pair_id="P4", venue_a="K", market_a="m4", venue_b="P", market_b="x4", status="CONFIRMED"),
    ]
    rows = []
    for i in range(6):
        rows += [dict(venue="K", market="m1", ts=str(1000 + 60 * i), price=str(0.50 + 0.001 * (i % 2))),
                 dict(venue="P", market="x1", ts=str(1010 + 60 * i), price="0.50")]
    rows.append(dict(venue="K", market="m1", ts="1400", price="0.60"))      # final jump -> OPEN
    rows += [dict(venue="K", market="m2", ts="1000", price="0.9"), dict(venue="P", market="x2", ts="1000", price="0.1")]
    rows += [dict(venue="K", market="m3", ts="1000", price="0.505"), dict(venue="P", market="x3", ts="1000", price="0.50")]
    rows += [dict(venue="K", market="m4", ts="1000", price="0.5"), dict(venue="P", market="x4", ts="5000", price="0.5")]
    res = {r["pair"]: r for r in evaluate(pairs, load_quotes(rows), fee=0.01, max_skew=300)}
    check("confirmed pair with jump is OPEN", res["P1"]["label"] == "OPEN" and abs(res["P1"]["divergence"] - 0.10) < 1e-9)
    check("z-score is large on the jump", res["P1"]["z"] is not None and res["P1"]["z"] > 5)
    check("candidate pair is GATED-OUT even with huge gap", res["P2"]["label"] == "GATED-OUT")
    check("small gap is INSIDE-FEES (status case-insensitive)", res["P3"]["label"] == "INSIDE-FEES")
    check("leg quoted 4000s apart is STALE", res["P4"]["label"] == "STALE")
    check("ISO timestamps parse", parse_ts("1970-01-01T00:16:40Z") == 1000.0)
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "pairs.csv"
        with open(p, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(pairs[0]))
            w.writeheader()
            w.writerows(pairs)
        check("csv round trip", len(read_csv(p)) == 4)
    return ok


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pairs", nargs="?")
    ap.add_argument("quotes", nargs="?")
    ap.add_argument("--fee", type=float, default=0.01, help="cost per side in price units")
    ap.add_argument("--max-skew", type=float, default=300.0, help="seconds a quote may lag")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if not (a.pairs and a.quotes):
        ap.error("pairs and quotes are required")
    res = evaluate(read_csv(a.pairs), load_quotes(read_csv(a.quotes)), a.fee, a.max_skew)
    print(json.dumps(res, indent=1) if a.json else render(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())

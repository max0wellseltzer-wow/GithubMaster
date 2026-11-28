"""Check a daily price/volume bar series against the data-hygiene checklist before any analysis trusts it.

Mechanizes the checklist items that can be read off the data itself: (1) granularity - the median spacing must
match the declared bar size (quarterly bars labelled daily are refused); (2) duplicate dates refuse, missing
weekdays are counted and listed; out-of-order dates refuse; (3) the forming bar - a bar dated on/after the as-of
day is not a closed bar; (4) breaks - an open-to-open move of 5x or 1/5 in one bar is a data break, not a price;
plus non-positive prices, high<low, and negative volume; (7) Windows device names (PRN, CON, ...) as file stems;
(9) provenance - sha256 of the stored bytes; (11) staleness - a last bar older than max_age_days is dead, not
quiet. Items 5, 6, 8 and 10 (adjustments, survivorship, revision window, terms) need a human answer and are
listed as `ask` so the report cannot pretend they were checked. In-repo `harvest/us_stocks.py` and
`experiments/stock_scan.py` remain the Autotrade enforcement; this is the portable checker.

Usage:
    from bar_hygiene import check_bars
    report = check_bars(bars, declared_days=1, as_of="2026-10-15")   # bars: [{"date","open","high","low","close","volume"}]
    report["refuse"]  -> list of blocking defects; report["warn"] -> counted issues; report["ask"] -> human items
    python bar_hygiene.py path/to/AAPL.csv [--as-of YYYY-MM-DD] [--crypto]
    python bar_hygiene.py --selftest
"""
import csv
import datetime as _dt
import hashlib
import os
import statistics
import sys

WINDOWS_DEVICE_NAMES = {"CON", "PRN", "AUX", "NUL"} | {"COM%d" % i for i in range(1, 10)} | {"LPT%d" % i for i in range(1, 10)}
ASK_ITEMS = ["adjustments: split/dividend/neither?", "survivorship: are delisted names missing?",
             "revision: is the source inside a revision window (TradingView ~52 h)?", "terms: read before bulk use?"]


def _d(x):
    return x if isinstance(x, _dt.date) else _dt.date.fromisoformat(str(x)[:10])


def safe_stem(symbol):
    """Store device-named symbols as PRN_ etc. (item 7)."""
    return symbol + "_" if symbol.upper().split(".")[0] in WINDOWS_DEVICE_NAMES else symbol


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def check_bars(bars, declared_days=1, as_of=None, max_age_days=7, crypto=False, break_ratio=5.0, symbol=None):
    refuse, warn = [], []
    if not bars:
        return {"refuse": ["no bars"], "warn": [], "ask": list(ASK_ITEMS), "ok": False}
    dates = [_d(b["date"]) for b in bars]

    # 2. order and duplicates
    seen, dups = set(), []
    for d in dates:
        if d in seen:
            dups.append(d.isoformat())
        seen.add(d)
    if dups:
        refuse.append("duplicate dates: %s" % ", ".join(sorted(set(dups))[:5]))
    if any(b < a for a, b in zip(dates, dates[1:])):
        refuse.append("dates out of order")

    # 1. granularity
    uniq = sorted(seen)
    if len(uniq) >= 3:
        spacing = statistics.median((b - a).days for a, b in zip(uniq, uniq[1:]))
        limit = declared_days * (1.5 if crypto else 2.0)  # weekends push daily stock spacing to 1, Mondays to 3
        if spacing > limit:
            refuse.append("granularity: median spacing %.1f days but declared %d-day bars" % (spacing, declared_days))

    # 2b. gaps (daily only)
    if declared_days == 1 and len(uniq) >= 2:
        missing, d = [], uniq[0] + _dt.timedelta(days=1)
        while d < uniq[-1]:
            if d not in seen and (crypto or d.weekday() < 5):
                missing.append(d.isoformat())
            d += _dt.timedelta(days=1)
        if missing:
            warn.append("%d missing %s (first: %s) - holidays or holes, say which" %
                        (len(missing), "days" if crypto else "weekdays", ", ".join(missing[:3])))

    # 4. prices: non-positive, inconsistent, breaks
    for i, b in enumerate(bars):
        o, h, l, c = (float(b[k]) for k in ("open", "high", "low", "close"))
        if min(o, h, l, c) <= 0:
            refuse.append("non-positive price on %s" % dates[i])
        elif h < l or not (l <= o <= h and l <= c <= h):
            refuse.append("OHLC inconsistent on %s" % dates[i])
        if b.get("volume") not in (None, "") and float(b["volume"]) < 0:
            refuse.append("negative volume on %s" % dates[i])
    for i in range(1, len(bars)):
        a, b = float(bars[i - 1]["open"]), float(bars[i]["open"])
        if a > 0 and b > 0 and (b / a >= break_ratio or b / a <= 1.0 / break_ratio):
            refuse.append("break: open %g -> %g on %s (x%.2f); no return or baseline may span it" % (a, b, dates[i], b / a))

    # 3, 11. forming bar and staleness
    if as_of is not None:
        ref = _d(as_of)
        if dates[-1] >= ref:
            refuse.append("forming bar: last bar %s is not before as-of %s" % (dates[-1], ref))
        age = (ref - max(dates)).days
        if age > max_age_days:
            refuse.append("stale: last bar %s is %d days old - dead, not quiet" % (max(dates), age))

    # 7. device names
    if symbol and safe_stem(symbol) != symbol:
        warn.append("device name %s: store as %s.csv" % (symbol, safe_stem(symbol)))

    return {"refuse": refuse, "warn": warn, "ask": list(ASK_ITEMS), "ok": not refuse}


def load_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    out = []
    for r in rows:
        low = {k.strip().lower(): v for k, v in r.items() if k}
        key = "date" if "date" in low else ("time" if "time" in low else "timestamp")
        out.append({"date": low[key], "open": low["open"], "high": low["high"], "low": low["low"],
                    "close": low["close"], "volume": low.get("volume")})
    return out


def _selftest():
    ok = True

    def check(cond, desc):
        nonlocal ok
        print(("PASS " if cond else "FAIL ") + desc)
        ok = ok and bool(cond)

    def series(n, start="2026-09-01", step=1, weekdays=True, px=100.0):
        out, d = [], _dt.date.fromisoformat(start)
        while len(out) < n:
            if not weekdays or d.weekday() < 5:
                p = px + len(out) * 0.5
                out.append({"date": d.isoformat(), "open": p, "high": p + 1, "low": p - 1, "close": p + 0.2, "volume": 1000})
            d += _dt.timedelta(days=step)
        return out

    clean = series(20)
    r = check_bars(clean, as_of="2026-10-01")
    check(r["ok"] and r["warn"] == [] and len(r["ask"]) == 4, "clean weekday series passes with human items still listed as ask")

    dup = clean[:5] + [dict(clean[4])] + clean[5:]
    check(any("duplicate" in x for x in check_bars(dup)["refuse"]), "planted duplicate date is REFUSED")

    holed = clean[:7] + clean[9:]
    check(check_bars(holed)["ok"] and any("2 missing weekdays" in w for w in check_bars(holed)["warn"]), "gap counted as a warning (2 missing weekdays)")

    brk = [dict(b) for b in clean]
    for b in brk[10:]:
        for k in ("open", "high", "low", "close"):
            b[k] = b[k] * 6
    check(any(x.startswith("break") for x in check_bars(brk)["refuse"]), "planted 6x one-bar jump flagged as a break")
    check(not any(x.startswith("break") for x in check_bars(clean, break_ratio=5)["refuse"]), "ordinary moves are not breaks")

    neg = [dict(b) for b in clean]
    neg[3]["low"] = 0
    check(any("non-positive" in x for x in check_bars(neg)["refuse"]), "zero price refused")

    quarterly = series(8, step=91, weekdays=False)
    check(any(x.startswith("granularity") for x in check_bars(quarterly, declared_days=1)["refuse"]),
          "quarterly bars labelled daily are refused")

    check(any(x.startswith("forming") for x in check_bars(clean, as_of=clean[-1]["date"])["refuse"]), "today's bar flagged as forming")
    check(any(x.startswith("stale") for x in check_bars(clean, as_of="2026-12-01")["refuse"]), "old last bar flagged stale")
    check(safe_stem("PRN") == "PRN_" and safe_stem("CON.A") == "CON.A_" and safe_stem("AAPL") == "AAPL", "device names get an underscore")

    crypto = series(10, weekdays=False)
    check(check_bars(crypto, crypto=True)["ok"] and check_bars(crypto, crypto=True)["warn"] == [], "7-day crypto series has no false gaps")
    return ok


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    path = argv[0]
    as_of = argv[argv.index("--as-of") + 1] if "--as-of" in argv else None
    sym = os.path.splitext(os.path.basename(path))[0].rstrip("_")
    rep = check_bars(load_csv(path), as_of=as_of, crypto="--crypto" in argv, symbol=sym)
    print("sha256 %s" % sha256_file(path))
    for k in ("refuse", "warn", "ask"):
        for x in rep[k]:
            print("%-6s %s" % (k.upper(), x))
    print("VERDICT " + ("USABLE (answer the ask items)" if rep["ok"] else "REFUSED"))
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

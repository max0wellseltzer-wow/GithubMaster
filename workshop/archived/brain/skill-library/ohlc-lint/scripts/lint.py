"""Lint OHLC CSV. Usage: lint.py FILE [JUMP] | lint.py selftest"""
import csv, datetime as dt, os, statistics as st, sys, tempfile
def lint(path, jump=5.0):
    rows = list(csv.DictReader(open(path, encoding="utf8")))
    rows = [{k.strip().lower(): v for k, v in r.items()} for r in rows]
    dcol = next(c for c in ("date", "time", "timestamp") if c in rows[0])
    days = [dt.datetime.fromtimestamp(float(r[dcol]), dt.timezone.utc).date() if r[dcol].replace(".", "").isdigit() else dt.date.fromisoformat(r[dcol][:10]) for r in rows]
    out = {"bars": len(rows), "duplicates": len(days) - len(set(days)), "not_sorted": int(days != sorted(days))}
    c = [float(r["close"]) for r in rows]
    out["jumps"] = [str(days[i]) for i in range(1, len(c)) if c[i - 1] > 0 and c[i] > 0 and max(c[i] / c[i - 1], c[i - 1] / c[i]) >= jump][:10]
    out["high_below_low"] = sum(float(r["high"]) < float(r["low"]) for r in rows)
    gaps = [(b - a).days for a, b in zip(days, days[1:])]
    out["median_gap_days"] = st.median(gaps) if gaps else None
    out["last_bar_is_today_or_later"] = days[-1] >= dt.date.today()
    return out
a = sys.argv[1:]
if a == ["selftest"]:
    p = os.path.join(tempfile.mkdtemp(), "x.csv")
    with open(p, "w", encoding="utf8") as f:
        f.write("Date,High,Low,Close\n2020-01-01,2,1,1\n2020-01-01,2,1,1\n2020-04-01,90,80,85\n2020-07-01,1,2,1\n")
    r = lint(p)
    assert r["duplicates"] == 1 and len(r["jumps"]) == 2 and r["high_below_low"] == 1 and r["median_gap_days"] == 91
    print("selftest passed")
else:
    print(lint(a[0], float(a[1]) if len(a) > 1 else 5.0))

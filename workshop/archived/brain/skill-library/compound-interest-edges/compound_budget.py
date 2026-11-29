"""compound-interest-edges: the next research-test budget compounds from CONFIRMED edges' forward paper returns.

ledger.csv: date,edge,status,ret      status CONFIRMED counts; anything else (CANDIDATE, RETIRED ...) is UNCOUNTED
            ret = that period's forward PAPER return as a fraction (0.01 = +1%)

Per date: confirmed edges are equal-weighted, equity E *= (1 + mean ret).
budget = clamp(base * (1 + reinvest * (E - 1)), floor, cap); drawdown of E from its peak >= halt-dd -> HALT (budget = floor)
until E makes a new peak. No confirmed edge on a date -> E unchanged.

python compound_budget.py ledger.csv [--base 10] [--reinvest 0.5] [--floor 2] [--cap 40] [--halt-dd 0.2]
python compound_budget.py --selftest
Paper only - budget units are tests / compute hours / alpha you choose, never money to trade.
"""
import argparse, csv, sys, tempfile
from pathlib import Path


def schedule(rows, base=10.0, reinvest=0.5, floor=2.0, cap=40.0, halt_dd=0.2):
    by = {}
    uncounted = 0
    for r in rows:
        if r["status"].strip().upper() == "CONFIRMED":
            by.setdefault(r["date"].strip(), []).append(float(r["ret"]))
        else:
            uncounted += 1
            by.setdefault(r["date"].strip(), [])
    E, peak, halted, out = 1.0, 1.0, False, []
    for d in sorted(by):
        rs = by[d]
        if rs:
            E *= 1 + sum(rs) / len(rs)
        if E > peak:
            peak, halted = E, False
        dd = 1 - E / peak
        if dd >= halt_dd:
            halted = True
        b = floor if halted else min(cap, max(floor, base * (1 + reinvest * (E - 1))))
        out.append({"date": d, "n_confirmed": len(rs), "equity": round(E, 6), "drawdown": round(dd, 6),
                    "budget": round(b, 3), "state": "HALT" if halted else "RUN"})
    return out, uncounted


def read_csv(p):
    with open(p, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _selftest():
    ok = True

    def check(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    rows = [dict(date=f"2026-10-{i:02d}", edge="trend", status="CONFIRMED", ret="0.02") for i in range(1, 11)]
    rows += [dict(date=f"2026-10-{i:02d}", edge="moonshot", status="CANDIDATE", ret="0.50") for i in range(1, 11)]
    s, unc = schedule(rows)
    check("candidate returns are UNCOUNTED", unc == 10 and abs(s[-1]["equity"] - 1.02 ** 10) < 1e-6)
    check("confirmed gains raise the budget", s[-1]["budget"] > s[0]["budget"] > 10)
    big = [dict(date=f"d{i:03d}", edge="e", status="CONFIRMED", ret="0.10") for i in range(100)]
    check("budget clamps at cap", schedule(big)[0][-1]["budget"] == 40)
    crash = rows[:10] + [dict(date="2026-10-11", edge="trend", status="CONFIRMED", ret="-0.25")]
    s2, _ = schedule(crash)
    check("25% loss trips HALT at floor", s2[-1]["state"] == "HALT" and s2[-1]["budget"] == 2)
    rec = crash + [dict(date=f"2026-10-{i}", edge="trend", status="CONFIRMED", ret="0.10") for i in range(12, 20)]
    check("new equity peak lifts the HALT", schedule(rec)[0][-1]["state"] == "RUN")
    check("no confirmed edges keeps base budget", schedule([dict(date="a", edge="x", status="RETIRED", ret="0.3")])[0][0]["budget"] == 10)
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "l.csv"
        p.write_text("date,edge,status,ret\r\n2026-10-01,a,CONFIRMED,0.01\r\n", encoding="utf-8")
        check("CRLF csv reads", schedule(read_csv(p))[0][0]["equity"] == 1.01)
    return ok


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ledger", nargs="?")
    for k, v in (("base", 10.0), ("reinvest", 0.5), ("floor", 2.0), ("cap", 40.0), ("halt-dd", 0.2)):
        ap.add_argument("--" + k, type=float, default=v)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if not a.ledger:
        ap.error("ledger.csv is required")
    s, unc = schedule(read_csv(a.ledger), a.base, a.reinvest, a.floor, a.cap, a.halt_dd)
    print(f"{'date':<12} {'n':>3} {'equity':>10} {'dd':>7} {'budget':>8} state")
    for x in s:
        print(f"{x['date']:<12} {x['n_confirmed']:>3} {x['equity']:>10.4f} {x['drawdown']:>7.3f} {x['budget']:>8.2f} {x['state']}")
    print(f"next budget {s[-1]['budget'] if s else a.base} ({unc} unconfirmed rows not counted)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

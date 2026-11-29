"""bid-ask-trade: a PAPER trade ledger where both sides are pre-registered and the spread is charged.

PAPER ONLY. This tool never places an order, never imports a network module and never calls a broker. It writes
one append-only JSONL ledger that you name. Every row carries the sha256 of the previous line, so an edit shows.

  register  trade id, side (long/short), qty, and TWO thesis files - why enter and when/why exit - hashed now.
  open      the quote you saw (bid, ask). Long fills at the ask, short at the bid. Must come strictly after register.
  close     the quote you saw, plus the exit thesis file again: its hash must equal the registered one (the exit rule
            was not edited after the fact). Long exits at the bid, short at the ask.
  report    per trade: gross (mid to mid), spread paid, fees, net; totals; open trades; chain check.
Refuses: crossed or non-positive quotes, qty <= 0, a time earlier than the last row (backdating), opening an
unregistered or already-open trade, closing with an edited exit thesis.
Exit 0 ok, 1 report found a broken chain, 2 refused.
"""
import argparse
import hashlib
import json
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path


class Refused(ValueError):
    pass


def to_epoch(v):
    s = str(v).strip()
    try:
        return float(s)
    except ValueError:
        pass
    d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d.timestamp()


def thesis_hash(path):
    b = Path(path).read_bytes().replace(b"\r\n", b"\n").strip()
    if not b:
        raise Refused(f"thesis {path} is empty")
    return hashlib.sha256(b).hexdigest()


class Ledger:
    def __init__(self, path):
        self.path = Path(path)

    def lines(self):
        if not self.path.exists():
            return []
        return [l for l in self.path.read_text(encoding="utf-8").splitlines() if l.strip()]

    def rows(self):
        return [json.loads(l) for l in self.lines()]

    def chain_ok(self):
        prev = "genesis"
        for i, l in enumerate(self.lines()):
            if json.loads(l).get("prev") != prev:
                return False, i + 1
            prev = hashlib.sha256(l.encode("utf-8")).hexdigest()
        return True, None

    def _append(self, row):
        ls = self.lines()
        if ls and row["t"] < json.loads(ls[-1])["t"]:
            raise Refused("time earlier than the last ledger row - no backdating")
        row["prev"] = hashlib.sha256(ls[-1].encode("utf-8")).hexdigest() if ls else "genesis"
        with self.path.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(row, sort_keys=True) + "\n")
        return row

    def state(self, trade):
        st = {}
        for r in self.rows():
            if r.get("trade") == trade:
                st[r["kind"]] = r
        return st

    def register(self, trade, side, qty, entry_thesis, exit_thesis, t):
        if side not in ("long", "short"):
            raise Refused("side must be long or short")
        if qty <= 0:
            raise Refused("qty must be > 0")
        if self.state(trade):
            raise Refused(f"trade {trade} already exists")
        return self._append({"kind": "register", "trade": trade, "side": side, "qty": qty, "t": t,
                             "entry_thesis": thesis_hash(entry_thesis), "exit_thesis": thesis_hash(exit_thesis)})

    @staticmethod
    def _quote(bid, ask):
        if not (bid > 0 and ask > 0):
            raise Refused("quotes must be positive")
        if bid > ask:
            raise Refused(f"crossed quote bid {bid} > ask {ask}")

    def open(self, trade, bid, ask, t):
        self._quote(bid, ask)
        st = self.state(trade)
        if "register" not in st:
            raise Refused(f"trade {trade} was never registered - both sides must be pre-registered")
        if "open" in st:
            raise Refused(f"trade {trade} is already open")
        if t <= st["register"]["t"]:
            raise Refused("open must come strictly after register")
        fill = ask if st["register"]["side"] == "long" else bid
        return self._append({"kind": "open", "trade": trade, "bid": bid, "ask": ask, "fill": fill, "t": t})

    def close(self, trade, bid, ask, exit_thesis, t):
        self._quote(bid, ask)
        st = self.state(trade)
        if "open" not in st:
            raise Refused(f"trade {trade} is not open")
        if "close" in st:
            raise Refused(f"trade {trade} is already closed")
        if thesis_hash(exit_thesis) != st["register"]["exit_thesis"]:
            raise Refused("exit thesis differs from the one registered - the exit rule was edited")
        fill = bid if st["register"]["side"] == "long" else ask
        return self._append({"kind": "close", "trade": trade, "bid": bid, "ask": ask, "fill": fill, "t": t})


def report(ledger, fee_bps=0.0):
    by = {}
    for r in ledger.rows():
        by.setdefault(r["trade"], {})[r["kind"]] = r
    trades, tot = [], {"gross": 0.0, "spread": 0.0, "fees": 0.0, "net": 0.0}
    for tid, st in by.items():
        reg = st["register"]
        if "close" not in st:
            trades.append({"trade": tid, "status": "OPEN" if "open" in st else "REGISTERED"})
            continue
        o, c, q = st["open"], st["close"], reg["qty"]
        sgn = 1 if reg["side"] == "long" else -1
        mid_o, mid_c = (o["bid"] + o["ask"]) / 2, (c["bid"] + c["ask"]) / 2
        gross = sgn * (mid_c - mid_o) * q
        raw = sgn * (c["fill"] - o["fill"]) * q
        fees = fee_bps / 1e4 * (o["fill"] + c["fill"]) * q
        x = {"trade": tid, "status": "CLOSED", "side": reg["side"], "gross": gross, "spread": gross - raw,
             "fees": fees, "net": raw - fees}
        trades.append(x)
        for k in tot:
            tot[k] += x[k]
    ok, bad = ledger.chain_ok()
    return {"trades": trades, "totals": tot, "chain_ok": ok, "chain_break_line": bad}


def render(rep):
    out = ["bid-ask-trade (PAPER): " + ("chain OK" if rep["chain_ok"] else
                                         f"CHAIN BROKEN at line {rep['chain_break_line']} - ledger was edited")]
    for x in rep["trades"]:
        if x["status"] != "CLOSED":
            out.append(f"  {x['trade']:<12} {x['status']}")
        else:
            out.append(f"  {x['trade']:<12} {x['side']:<5} gross {x['gross']:+.4f}  spread -{x['spread']:.4f}"
                       f"  fees -{x['fees']:.4f}  net {x['net']:+.4f}")
    t = rep["totals"]
    out.append(f"  TOTAL        gross {t['gross']:+.4f}  spread -{t['spread']:.4f}  fees -{t['fees']:.4f}"
               f"  net {t['net']:+.4f}")
    return "\n".join(out)


def _selftest():
    ok = True

    def check(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    def refused(fn):
        try:
            fn()
            return False
        except Refused:
            return True

    d = Path(tempfile.mkdtemp())
    (d / "in.txt").write_text("trend up, 50d breakout\n", encoding="utf-8")
    (d / "out.txt").write_bytes(b"exit on close\r\nbelow 20d low\r\n")
    L = Ledger(d / "paper.jsonl")
    L.register("t1", "long", 10, d / "in.txt", d / "out.txt", 100)
    check("open before/at register time refused", refused(lambda: L.open("t1", 99, 101, 100)))
    L.open("t1", 99.0, 101.0, 110)
    (d / "out.txt").write_bytes(b"exit on close\nbelow 20d low\n")   # CRLF->LF only: same hash
    L.close("t1", 109.0, 111.0, d / "out.txt", 120)
    rep = report(L)
    x = rep["trades"][0]
    check("long: gross mid-to-mid 100, spread 20, net 80", (x["gross"], x["spread"], x["net"]) == (100.0, 20.0, 80.0))
    L.register("t2", "short", 1, d / "in.txt", d / "out.txt", 130)
    L.open("t2", 50.0, 50.5, 140)
    L.close("t2", 49.0, 49.5, d / "out.txt", 150)
    x = report(L, fee_bps=10)["trades"][1]
    check("short: fills at bid then ask, gross 1.0, net 0.5 less 10 bps fees", abs(x["gross"] - 1.0) < 1e-12
          and abs(x["spread"] - 0.5) < 1e-12 and abs(x["net"] - (0.5 - 0.001 * 99.5)) < 1e-9)
    L.register("t3", "long", 1, d / "in.txt", d / "out.txt", 160)
    L.open("t3", 10, 10.2, 170)
    (d / "out.txt").write_text("exit on close below 10d low\n", encoding="utf-8")
    check("close with an edited exit thesis refused", refused(lambda: L.close("t3", 11, 11.2, d / "out.txt", 180)))
    check("open of an unregistered trade refused", refused(lambda: L.open("zz", 1, 2, 200)))
    check("double open refused", refused(lambda: L.open("t3", 10, 10.2, 200)))
    L.register("t5", "long", 1, d / "in.txt", d / "in.txt", 190)
    check("crossed quote refused", refused(lambda: L.open("t5", 11.3, 11.2, 200)))
    check("backdated row refused", refused(lambda: L.register("t4", "long", 1, d / "in.txt", d / "in.txt", 5)))
    check("open trade reported as OPEN", report(L)["trades"][2]["status"] == "OPEN")
    check("intact chain verifies", L.chain_ok()[0])
    text = L.path.read_text(encoding="utf-8").replace('"fill": 101.0', '"fill": 100.0')
    L.path.write_text(text, encoding="utf-8")
    check("edited fill breaks the hash chain", report(L)["chain_ok"] is False)
    src = Path(__file__).read_text(encoding="utf-8").splitlines()
    imports = {w.strip(",") for l in src if l.startswith(("import ", "from ")) for w in l.split()[1:2]}
    banned = {"socket", "urllib", "http", "requests", "ssl", "ftplib", "smtplib", "subprocess"}
    check("PAPER ONLY: no network or process module imported", not (imports & banned))
    print("SELFTEST OK" if ok else "SELFTEST FAILED")
    return ok


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--selftest", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    for name in ("register", "open", "close", "report"):
        p = sub.add_parser(name)
        p.add_argument("--ledger", required=True)
        if name != "report":
            p.add_argument("--trade", required=True)
            p.add_argument("--now", help="ISO or epoch; default is the clock")
        if name == "register":
            p.add_argument("--side", required=True, choices=["long", "short"])
            p.add_argument("--qty", type=float, required=True)
            p.add_argument("--entry-thesis", required=True)
            p.add_argument("--exit-thesis", required=True)
        if name in ("open", "close"):
            p.add_argument("--bid", type=float, required=True)
            p.add_argument("--ask", type=float, required=True)
        if name == "close":
            p.add_argument("--exit-thesis", required=True)
        if name == "report":
            p.add_argument("--fee-bps", type=float, default=0.0)
            p.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if not a.cmd:
        ap.error("a command or --selftest is required")
    L = Ledger(a.ledger)
    try:
        if a.cmd == "report":
            rep = report(L, a.fee_bps)
            print(json.dumps(rep, indent=1) if a.json else render(rep))
            return 0 if rep["chain_ok"] else 1
        t = to_epoch(a.now) if a.now else time.time()
        if a.cmd == "register":
            row = L.register(a.trade, a.side, a.qty, a.entry_thesis, a.exit_thesis, t)
        elif a.cmd == "open":
            row = L.open(a.trade, a.bid, a.ask, t)
        else:
            row = L.close(a.trade, a.bid, a.ask, a.exit_thesis, t)
    except (Refused, OSError, ValueError) as e:
        print(f"REFUSED: {e}")
        return 2
    print(f"PAPER {a.cmd}: " + json.dumps(row, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""execchain - read tv-exec's audit chain (data/audit.chain.jsonl) and replay its fills into a book.

Shared by exec-daybook, limit-headroom, fill-quality and paper-live-drift (they import this file as a sibling).
Pure stdlib. The chain is read as JSON lines; hashes are NOT verified here (tv_core.chain does that - run
`python -m exec status` or Chain.verify() for the proof). A torn last line is skipped and reported.

The book arithmetic mirrors tv-exec's exec/book.py (average cost, realized on reductions, marks, day roll). When
C:/Autotrade/tv-exec is on this machine the real Book class is imported instead, so the numbers are tv-exec's own.

    python execchain.py --selftest
"""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path

TV_EXEC = Path("C:/Autotrade/tv-exec")
KINDS = ("INTENT", "ORDER", "BROKER", "EVENT", "HALT", "RESTART", "KILL", "RECONCILE", "NOTE")


@dataclass
class MiniBook:
    """A faithful copy of exec.book.Book (2026-10-23) used only when tv-exec is not importable."""
    qty: dict = field(default_factory=dict)
    cost: dict = field(default_factory=dict)
    mark: dict = field(default_factory=dict)
    mult: dict = field(default_factory=dict)
    realized: Fraction = Fraction(0)
    day: str = ""
    day_start_pnl: Fraction = Fraction(0)

    def _roll(self, day):
        if day != self.day:
            self.day, self.day_start_pnl = day, self.pnl()

    def m(self, s):
        return self.mult.get(s, Fraction(1))

    def fill(self, symbol, signed_qty, price, day, multiplier=Fraction(1)):
        self._roll(day)
        self.mult[symbol] = multiplier
        q0, c0 = self.qty.get(symbol, Fraction(0)), self.cost.get(symbol, Fraction(0))
        q1 = q0 + signed_qty
        if q0 == 0 or (q0 > 0) == (signed_qty > 0):
            self.cost[symbol] = (q0 * c0 + signed_qty * price) / q1 if q1 else Fraction(0)
        else:
            closed = min(abs(signed_qty), abs(q0))
            self.realized += closed * (price - c0) * (1 if q0 > 0 else -1) * multiplier
            if q1 == 0:
                self.cost[symbol] = Fraction(0)
            elif (q1 > 0) != (q0 > 0):
                self.cost[symbol] = price
        self.qty[symbol] = q1
        self.mark.setdefault(symbol, price)

    def set_mark(self, symbol, price, day):
        self._roll(day)
        self.mark[symbol] = price

    def unrealized(self):
        return sum(((self.mark.get(s, self.cost.get(s, 0)) - self.cost.get(s, 0)) * q * self.m(s)
                    for s, q in self.qty.items()), Fraction(0))

    def pnl(self):
        return self.realized + self.unrealized()

    def day_loss(self):
        return max(Fraction(0), self.day_start_pnl - self.pnl())

    def total_loss(self):
        return max(Fraction(0), -self.pnl())

    def notional(self, symbol, qty=None):
        q = self.qty.get(symbol, Fraction(0)) if qty is None else qty
        return abs(q) * self.mark.get(symbol, self.cost.get(symbol, Fraction(0))) * self.m(symbol)

    def gross(self):
        return sum((self.notional(s) for s in self.qty), Fraction(0))


def book_class():
    """tv-exec's own Book when it is on this machine, else the copy above."""
    if TV_EXEC.exists():
        if str(TV_EXEC) not in sys.path:
            sys.path.insert(0, str(TV_EXEC))
        try:
            from exec.book import Book  # type: ignore
            return Book
        except Exception:  # noqa: BLE001 - the copy is the fallback by design
            pass
    return MiniBook


def read_chain(path: Path) -> tuple[list[dict], list[str]]:
    """Entries in file order plus notes (torn tail, unknown kinds). Never raises on a bad line."""
    entries, notes = [], []
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if not line.strip():
            continue
        try:
            e = json.loads(line)
        except json.JSONDecodeError:
            notes.append(f"line {i + 1}: not JSON" + (" (torn tail, skipped)" if i == len(lines) - 1 else " (skipped)"))
            continue
        if not isinstance(e, dict) or "kind" not in e or "body" not in e:
            notes.append(f"line {i + 1}: not a chain entry (skipped)")
            continue
        if e["kind"] not in KINDS:
            notes.append(f"line {i + 1}: unknown kind {e['kind']!r}")
        entries.append(e)
    return entries, notes


def day_of(entry: dict) -> str:
    return str(entry.get("time_utc", ""))[:10]


def F(x) -> Fraction:
    return Fraction(str(x))


def fills(entries: list[dict]) -> list[dict]:
    """Every fill/partial EVENT joined with its ORDER's intent and its INTENT's quote (by idempotency key).

    Each row: key, time, day, symbol, side, order_type, strategy, plan, qty (this event's quantity), price,
    multiplier, bid, ask, quote_time, decision_time, orphan.
    """
    intents: dict[str, dict] = {}
    orders: dict[str, dict] = {}
    cum: dict[str, Fraction] = {}
    out = []
    for e in entries:
        k, b = e["kind"], e["body"]
        if k == "INTENT" and b.get("verdict") == "PASS":
            intents[b["key"]] = {"quote": b.get("quote"), "time": e.get("time_utc", "")}
        elif k == "ORDER":
            orders[b["key"]] = b["intent"]
        elif k == "EVENT" and b.get("type") in ("fill", "partial"):
            key = b["key"]
            it = orders.get(key)
            if b.get("qty") is not None:
                q = F(b["qty"])
            elif b.get("cum_qty") is not None:
                q = F(b["cum_qty"]) - cum.get(key, Fraction(0))
            else:
                q = Fraction(0)
            cum[key] = cum.get(key, Fraction(0)) + q
            if b.get("price") is None or q == 0:
                continue
            qt = (intents.get(key) or {}).get("quote") or {}
            out.append({"key": key, "time": str(b.get("time") or e.get("time_utc", "")), "day": str(b.get("time") or e.get("time_utc", ""))[:10],
                        "symbol": it["symbol"] if it else "?", "side": it["side"] if it else "?",
                        "order_type": it.get("order_type", "?") if it else "?",
                        "strategy": it.get("strategy", "?") if it else "?", "plan": it.get("plan", "") if it else "",
                        "qty": q, "price": F(b["price"]), "multiplier": F(it.get("multiplier", "1")) if it else Fraction(1),
                        "bid": F(qt["bid"]) if qt.get("bid") else None, "ask": F(qt["ask"]) if qt.get("ask") else None,
                        "quote_time": qt.get("time"), "decision_time": (intents.get(key) or {}).get("time"),
                        "orphan": it is None or bool(b.get("orphan"))})
    return out


def replay(entries: list[dict], upto_day: str | None = None):
    """Replay fills into a book (the real exec Book when available). Returns (book, plan_books)."""
    Book = book_class()
    book, plan_books = Book(), {}
    for f in fills(entries):
        if f["orphan"]:
            continue
        if upto_day and f["day"] > upto_day:
            break
        sign = 1 if f["side"] == "buy" else -1
        book.fill(f["symbol"], sign * f["qty"], f["price"], f["day"], f["multiplier"])
        if f["plan"]:
            plan_books.setdefault(f["plan"], Book()).fill(f["symbol"], sign * f["qty"], f["price"], f["day"], f["multiplier"])
    return book, plan_books


def money(x: Fraction) -> str:
    return f"${float(x):,.2f}"


# ---- a synthetic chain for selftests (same shapes tv-exec writes) ------------------------------------------------
def synth_entry(kind: str, body: dict, t: str, seq: int) -> dict:
    return {"body": body, "hash": "0" * 64, "kind": kind, "prev": "0" * 64, "seq": seq, "time_utc": t}


def synth_chain(path: Path, rows: list[tuple[str, dict, str]]) -> None:
    lines = [json.dumps(synth_entry(k, b, t, i), sort_keys=True) for i, (k, b, t) in enumerate(rows)]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def intent_doc(strategy, decision_id, symbol, side, qty, order_type="market", limit_price=None, plan=""):
    d = {"strategy": strategy, "decision_id": decision_id, "symbol": symbol, "side": side, "qty": str(qty),
         "order_type": order_type, "limit_price": None if limit_price is None else str(limit_price), "tif": "day"}
    if plan:
        d["plan"] = plan
    return d


def roundtrip_rows(key: str, strategy: str, decision: str, symbol: str, side: str, qty, bid, ask, fill_px, t0: str,
                   t1: str, plan: str = "", verdict: str = "PASS") -> list[tuple[str, dict, str]]:
    """INTENT + (ORDER + BROKER + EVENT fill) rows for one decision, in tv-exec's shapes."""
    doc = intent_doc(strategy, decision, symbol, side, qty, plan=plan)
    rows = [("INTENT", {"key": key, "intent": doc, "verdict": verdict, "tier": "paper", "broker": "sim",
                        "quote": {"bid": str(bid), "ask": str(ask), "time": t0}, "certificate": None}, t0)]
    if verdict != "PASS":
        return rows
    rows.append(("ORDER", {"key": key, "intent": doc}, t0))
    rows.append(("BROKER", {"key": key, "status": "accepted", "broker_id": f"sim-{key[:4]}"}, t0))
    rows.append(("EVENT", {"key": key, "type": "fill", "qty": str(qty), "price": str(fill_px), "time": t1}, t1))
    return rows


def _selftest() -> bool:
    import tempfile
    ok = {}
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "audit.chain.jsonl"
        rows = roundtrip_rows("k1", "s", "d1", "F", "buy", 10, "10", "10.10", "10.10", "2026-10-21T10:00:00+00:00",
                              "2026-10-21T10:00:05+00:00")
        rows += roundtrip_rows("k2", "s", "d2", "F", "sell", 10, "11", "11.10", "11", "2026-10-22T10:00:00+00:00",
                               "2026-10-22T10:00:05+00:00")
        rows += [("HALT", {"code": "RECON_DRIFT: F", "day": None}, "2026-10-22T11:00:00+00:00")]
        synth_chain(p, rows)
        p.write_text(p.read_text(encoding="utf-8") + '{"torn', encoding="utf-8")
        entries, notes = read_chain(p)
        ok["reads every whole entry and reports the torn tail"] = len(entries) == 9 and any("torn" in n for n in notes)
        fs = fills(entries)
        ok["joins fills with the intent's quote"] = len(fs) == 2 and fs[0]["ask"] == Fraction("10.10") and fs[1]["bid"] == 11
        book, _ = replay(entries)
        ok["replays to a flat position with realized 10 x (11 - 10.10) = 9"] = book.qty["F"] == 0 and book.realized == 9
        book1, _ = replay(entries, upto_day="2026-10-21")
        ok["upto_day stops the replay"] = book1.qty["F"] == 10 and book1.realized == 0
        mb = MiniBook()
        mb.fill("X", Fraction(2), Fraction(5), "d")
        mb.fill("X", Fraction(-3), Fraction(7), "d")
        ok["MiniBook flips: realized 4, new cost 7"] = mb.realized == 4 and mb.qty["X"] == -1 and mb.cost["X"] == 7
    for k, v in ok.items():
        print(("PASS" if v else "FAIL"), k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    entries, notes = read_chain(Path(argv[0]))
    book, plans = replay(entries)
    print(f"{len(entries)} entries; positions {dict((s, str(q)) for s, q in book.qty.items() if q)}; pnl {book.pnl()}")
    for n in notes:
        print("NOTE", n)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

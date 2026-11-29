"""daybook - one page per trading day from tv-exec's audit chain (backs the exec-daybook skill).

    python daybook.py CHAIN [--day YYYY-MM-DD] [--json]      # default: the last day with any activity
    python daybook.py CHAIN --all                            # one short block per day
    python daybook.py --selftest

Reads data/audit.chain.jsonl (every INTENT, ORDER, BROKER, EVENT, HALT, RESTART, KILL, RECONCILE, NOTE tv-exec
wrote), replays every fill into the book with tv-exec's own arithmetic, and prints for the chosen day:
intents by verdict (refusal codes grouped by family), orders sent / rejected / filled / partial / cancelled,
halts, kills, restarts and reconciliation drift with their times, exact P&L (realized, unrealized, today's loss,
total loss) and how much of each signed limit the day used (largest order, peak gross, today's loss, total loss)
against the caps the certificates carried. Nothing is written.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from execchain import F, day_of, fills, money, read_chain, replay, roundtrip_rows, synth_chain  # noqa: E402

LIMIT_TERMS = ("order", "position", "gross", "daily_loss", "total_loss")


def family(code: str) -> str:
    return code.split(":", 1)[0].strip()


def days(entries: list[dict]) -> list[str]:
    return sorted({day_of(e) for e in entries if day_of(e)})


def summarize(entries: list[dict], day: str) -> dict:
    todays = [e for e in entries if day_of(e) == day]
    verdicts: Counter[str] = Counter()
    refusals: Counter[str] = Counter()
    strategies, plans_seen, symbols = set(), set(), set()
    orders = sent = rejected = 0
    events: Counter[str] = Counter()
    switches = []
    largest_order = peak_gross = Fraction(0)
    caps: dict[str, Fraction] = {}
    first = last = None
    for e in todays:
        k, b, t = e["kind"], e["body"], str(e.get("time_utc", ""))
        first, last = first or t, t
        if k == "INTENT":
            v = b.get("verdict", "?")
            it = b.get("intent", {})
            strategies.add(it.get("strategy", "?"))
            symbols.add(it.get("symbol", "?"))
            if it.get("plan"):
                plans_seen.add(it["plan"])
            if v == "PASS":
                verdicts["PASS"] += 1
            elif v == "DUPLICATE":
                verdicts["DUPLICATE"] += 1
            else:
                verdicts["REFUSED"] += 1
                refusals[family(v)] += 1
            cert = b.get("certificate") or {}
            for term, val in (cert.get("figures") or {}).items():
                if term == "order":
                    largest_order = max(largest_order, F(val))
                if term == "gross":
                    peak_gross = max(peak_gross, F(val))
            for term, val in (cert.get("caps") or {}).items():
                if val not in (None, "None"):
                    caps[term] = F(val)
        elif k == "ORDER":
            orders += 1
        elif k == "BROKER":
            if b.get("status") == "accepted":
                sent += 1
            else:
                rejected += 1
        elif k == "EVENT":
            events[b.get("type", "?") + (" (orphan)" if b.get("orphan") else "")] += 1
        elif k in ("HALT", "RESTART", "KILL", "RECONCILE", "NOTE"):
            if k == "RECONCILE" and not b.get("drift"):
                events["reconcile ok"] += 1
                continue
            what = {"HALT": b.get("code"), "RESTART": f"note: {b.get('note')} (was {b.get('was')})",
                    "KILL": ("ON " if b.get("on") else "OFF ") + str(b.get("note", "")),
                    "RECONCILE": "DRIFT " + "; ".join(b.get("drift", [])), "NOTE": json.dumps(b)[:120]}[k]
            switches.append((t[11:19], k, what))
    book, plan_books = replay(entries, upto_day=day)
    book_start, _ = replay(entries, upto_day=_prev_day(day, entries))
    realized_today = book.realized - book_start.realized
    fs = [f for f in fills(todays) if not f["orphan"]]
    volume = sum((f["qty"] * f["price"] * f["multiplier"] for f in fs), Fraction(0))
    usage = {}
    for term, used in (("order", largest_order), ("gross", peak_gross), ("daily_loss", book.day_loss()),
                       ("total_loss", book.total_loss())):
        cap = caps.get(term)
        usage[term] = {"used": used, "cap": cap, "share": (used / cap if cap else None)}
    return {"day": day, "first": first, "last": last, "verdicts": dict(verdicts), "refusals": dict(refusals),
            "orders": orders, "sent": sent, "broker_rejected": rejected, "events": dict(events),
            "fills": len(fs), "traded_notional": volume, "switches": switches,
            "strategies": sorted(strategies), "plans": sorted(plans_seen), "symbols": sorted(symbols),
            "positions": {s: q for s, q in book.qty.items() if q}, "realized_today": realized_today,
            "realized_total": book.realized, "unrealized": book.unrealized(), "pnl": book.pnl(),
            "day_loss": book.day_loss(), "total_loss": book.total_loss(), "gross_now": book.gross(),
            "plan_pnl": {p: pb.pnl() for p, pb in plan_books.items()}, "usage": usage}


def _prev_day(day: str, entries: list[dict]) -> str | None:
    before = [d for d in days(entries) if d < day]
    return before[-1] if before else "0000-00-00"


def render(s: dict) -> str:
    L = [f"TV-EXEC DAYBOOK  {s['day']}   activity {str(s['first'])[11:19]} .. {str(s['last'])[11:19]} UTC",
         f"  strategies {', '.join(s['strategies']) or '-'}; plans {', '.join(s['plans']) or '-'}; "
         f"symbols {', '.join(s['symbols']) or '-'}"]
    v = s["verdicts"]
    L.append(f"  intents   PASS {v.get('PASS', 0)}  REFUSED {v.get('REFUSED', 0)}  DUPLICATE {v.get('DUPLICATE', 0)}")
    for code, n in sorted(s["refusals"].items(), key=lambda x: -x[1]):
        L.append(f"            refused {n:>3}  {code}")
    L.append(f"  orders    created {s['orders']}  broker accepted {s['sent']}  broker rejected {s['broker_rejected']}")
    ev = ", ".join(f"{k} {n}" for k, n in sorted(s["events"].items())) or "none"
    L.append(f"  events    {ev}")
    L.append(f"  fills     {s['fills']} for {money(s['traded_notional'])} traded")
    for t, k, what in s["switches"]:
        L.append(f"  {t} {k:<9} {what}")
    pos = ", ".join(f"{sym} {q}" for sym, q in sorted(s["positions"].items())) or "flat"
    L.append(f"  book      positions {pos}; gross now {money(s['gross_now'])}")
    L.append(f"  P&L       realized today {money(s['realized_today'])}; realized total {money(s['realized_total'])}; "
             f"unrealized {money(s['unrealized'])}; total {money(s['pnl'])}")
    for p, v in sorted(s["plan_pnl"].items()):
        L.append(f"            plan {p}: {money(v)}")
    L.append("  SIGNED LIMITS USED (D173)")
    names = {"order": "largest order", "gross": "peak gross", "daily_loss": "today's loss", "total_loss": "total loss"}
    for term, u in s["usage"].items():
        cap = "no cap seen" if u["cap"] is None else f"of {money(u['cap'])}"
        share = "" if u["share"] is None else f"  ({float(u['share']):.0%})"
        flag = "  <-- AT OR OVER" if u["cap"] is not None and u["used"] >= u["cap"] and u["used"] > 0 else ""
        L.append(f"    {names[term]:<14} {money(u['used']):>10} {cap}{share}{flag}")
    return "\n".join(L)


def _jsonable(s: dict):
    if isinstance(s, dict):
        return {k: _jsonable(v) for k, v in s.items()}
    if isinstance(s, (list, tuple)):
        return [_jsonable(v) for v in s]
    if isinstance(s, Fraction):
        return str(s)
    return s


def _selftest() -> bool:
    import tempfile
    ok = {}
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "audit.chain.jsonl"
        d1, d2 = "2026-10-21", "2026-10-22"
        rows = roundtrip_rows("a1", "trend", "d1", "F", "buy", 4, "12", "12.10", "12.10", f"{d1}T14:00:00+00:00",
                              f"{d1}T14:00:03+00:00", plan="paper-spread")
        rows[0][1]["certificate"] = {"figures": {"order": "48.4", "gross": "48.4", "position": "48.4", "daily_loss": "0",
                                                 "total_loss": "0"},
                                     "caps": {"order": "50", "gross": "500", "position": "200", "daily_loss": "25",
                                              "total_loss": "100"}}
        rows += roundtrip_rows("a2", "trend", "d2", "F", "buy", 100, "12", "12.10", "12.10", f"{d2}T09:00:00+00:00",
                               f"{d2}T09:00:03+00:00", plan="paper-spread", verdict="LIMIT_CERT_FAILED: order 1210 over its cap 50")
        rows += roundtrip_rows("a3", "trend", "d3", "F", "sell", 4, "11", "11.05", "11", f"{d2}T15:00:00+00:00",
                               f"{d2}T15:00:03+00:00", plan="paper-spread")
        rows += [("INTENT", {"key": "a3", "intent": rows[-1][1]["intent"] if False else rows[-4][1]["intent"],
                             "verdict": "DUPLICATE"}, f"{d2}T15:00:10+00:00"),
                 ("RECONCILE", {"drift": []}, f"{d2}T16:00:00+00:00"),
                 ("HALT", {"code": "DAILY_LOSS_HALT: today's loss 4.4 reached 4", "day": d2}, f"{d2}T16:00:01+00:00"),
                 ("RESTART", {"note": "Max: limits were a test", "was": "DAILY_LOSS_HALT"}, f"{d2}T17:00:00+00:00")]
        synth_chain(p, rows)
        entries, _ = read_chain(p)
        s1, s2 = summarize(entries, d1), summarize(entries, d2)
        ok["day 1: one PASS, one fill, position 4, largest order 48.4 of 50"] = (
            s1["verdicts"] == {"PASS": 1} and s1["fills"] == 1 and s1["positions"] == {"F": Fraction(4)}
            and s1["usage"]["order"]["used"] == Fraction("48.4") and s1["usage"]["order"]["cap"] == 50)
        ok["day 2: refusal grouped by family, duplicate counted"] = (
            s2["refusals"] == {"LIMIT_CERT_FAILED": 1} and s2["verdicts"].get("DUPLICATE") == 1)
        ok["day 2: realized today = 4 x (11 - 12.10) = -4.4, flat after"] = (
            s2["realized_today"] == Fraction("-4.4") and s2["positions"] == {} and s2["day_loss"] == Fraction("4.4"))
        ok["day 2: halt and restart listed in order, reconcile ok counted as an event"] = (
            [k for _, k, _ in s2["switches"]] == ["HALT", "RESTART"] and s2["events"].get("reconcile ok") == 1)
        text = render(s2)
        ok["render names the plan's P&L and the signed limits"] = "plan paper-spread" in text and "SIGNED LIMITS" in text
        ok["days() lists both days"] = days(entries) == [d1, d2]
    for k, v in ok.items():
        print(("PASS" if v else "FAIL"), k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    path = Path(argv[0])
    if not path.exists():
        print(f"no chain at {path}")
        return 2
    entries, notes = read_chain(path)
    if not entries:
        print("the chain is empty")
        return 0
    want = argv[argv.index("--day") + 1] if "--day" in argv else None
    ds = days(entries)
    if "--all" in argv:
        for d in ds:
            print(render(summarize(entries, d)))
            print()
    else:
        d = want or ds[-1]
        if d not in ds:
            print(f"no activity on {d}; days with activity: {', '.join(ds)}")
            return 1
        s = summarize(entries, d)
        print(json.dumps(_jsonable(s), indent=2) if "--json" in argv else render(s))
    for n in notes:
        print("NOTE", n)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

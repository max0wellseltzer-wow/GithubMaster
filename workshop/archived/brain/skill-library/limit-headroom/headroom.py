"""headroom - room left under Max's signed money limits right now (backs the limit-headroom skill).

    python headroom.py                                   # tv-exec's limits.toml, audit chain and Max's plan book
    python headroom.py --mark F=11.96 --mark MES=5800 --live
    python headroom.py --propose F buy 3 11.96 [--mult 1] [--plan paper-spread]
    python headroom.py --limits L.toml --chain C.jsonl --plans P.toml [--adverse-pct 10] [--json]
    python headroom.py --selftest

Replays the chain into the book (tv-exec's own Book when it is on this machine), then prints for every signed term -
order, position per asset, gross, today's loss, total loss (PLAN.md section 16, D173) - the cap, what is used and
the room left, the largest quantity sendable per symbol at its mark, how many max-size orders at an assumed adverse
move would reach today's stop, and each plan's slice: used, room, drawdown-halt distance, per-position share cap.
With --propose it prices one order the way tv-exec's certificate does (exposures may sit at the cap, losses must stay
below it) and names the BINDING term. Read-only; it sends nothing and writes nothing.
"""
from __future__ import annotations

import json
import sys
import tomllib
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "exec-daybook"))
from execchain import F, money, read_chain, replay, roundtrip_rows, synth_chain  # noqa: E402

TV_EXEC = Path("C:/Autotrade/tv-exec")
DEFAULT_LIMITS = TV_EXEC / "limits.toml"
DEFAULT_CHAIN = TV_EXEC / "data" / "audit.chain.jsonl"
DEFAULT_PLANS = Path("C:/Autotrade/trading_plans.toml")
MONEY = ("max_order", "max_position", "max_gross", "max_daily_loss", "max_total_loss")


def load_limits(path: Path, live: bool = False) -> dict:
    """The top-level law for a live broker (D191); for paper, the [paper] table (D189, the $100,000 budget) when present."""
    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    src = raw["paper"] if (not live and isinstance(raw.get("paper"), dict)) else raw
    out = {k: (None if src.get(k) in (None, "") else F(src[k])) for k in MONEY}
    out["live_capital"] = None if raw.get("live_capital") in (None, "") else F(raw["live_capital"])
    out["source"] = str(src.get("source", ""))
    return out


def plan_dollars(allocation: str, total: Fraction) -> Fraction:
    a = allocation.strip()
    if a.startswith("$"):
        return F(a[1:].strip())
    if a.endswith("%"):
        return total * F(a[:-1].strip()) / 100
    raise ValueError(f"allocation {allocation!r} is neither '$<amount>' nor '<n>%'")


def plan_rails(spread: int, overrides: dict) -> dict:
    s = Fraction(spread, 100)
    out = {"max_share_per_position": 1 - Fraction(9, 10) * s, "min_independent_bets": 1 + round(9 * s),
           "drawdown_halt": 1 - Fraction(3, 4) * s}
    for k in list(out):
        if k in overrides:
            out[k] = overrides[k] if k == "min_independent_bets" else F(overrides[k])
    return out


DEFAULT_LEVELS = {"max_share_per_position": "suggestion", "min_independent_bets": "hint", "drawdown_halt": "rule"}


def load_plans(path: Path) -> dict:
    """{name: {slice, tier, class, spread, rails, levels, markets}}. Uses tv_core.tradeplan itself when tv-core is on the
    machine (so mods and D186 levels are read exactly as tv-exec reads them); otherwise a light reading of the file."""
    core = Path("C:/Autotrade/tv-core")
    if core.exists():
        if str(core) not in sys.path:
            sys.path.insert(0, str(core))
        try:
            from tv_core import tradeplan  # type: ignore
            book = tradeplan.load(path)
            out = {}
            for p in book.plans:
                rails = tradeplan.guardrails(p)
                out[p.name] = {"slice": tradeplan.dollars(p, book.total), "tier": p.tier, "class": p.cls, "spread": p.spread,
                               "rails": {"max_share_per_position": F(rails["max_share_per_position"]),
                                         "min_independent_bets": int(rails["min_independent_bets"]),
                                         "drawdown_halt": F(rails["drawdown_halt"])},
                               "levels": {g: tradeplan.level(p, g) for g in tradeplan.GUARDRAILS}, "markets": p.markets}
            return {"total": book.total, "plans": out, "sha256": book.sha256}
        except Exception:  # noqa: BLE001 - fall back to the light reading
            pass
    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    total = F(raw.get("book", {}).get("total_usd", "0"))
    out = {}
    for p in raw.get("plan", []):
        out[str(p["name"])] = {"slice": plan_dollars(str(p["allocation"]), total), "tier": str(p.get("tier", "research")),
                               "class": str(p.get("class", "?")), "spread": int(p.get("spread", 50)),
                               "rails": plan_rails(int(p.get("spread", 50)), dict(p.get("overrides", {}))),
                               "levels": dict(DEFAULT_LEVELS, **{str(k): str(v) for k, v in dict(p.get("levels", {})).items()}),
                               "markets": tuple(p.get("markets", []))}
    return {"total": total, "plans": out, "sha256": ""}


def report(limits: dict, book, plan_books: dict, plans: dict | None, marks: dict[str, Fraction], live: bool,
           adverse_pct: Fraction = Fraction(10)) -> dict:
    for s, px in marks.items():
        book.set_mark(s, px, book.day or "0000-00-00")
    unset = [k for k in MONEY if limits.get(k) is None]
    gross_cap = limits["max_gross"]
    if live and gross_cap is not None and limits.get("live_capital") is not None:
        gross_cap = min(gross_cap, limits["live_capital"])
    terms = {}
    terms["gross"] = {"cap": gross_cap, "used": book.gross(), "kind": "exposure"}
    terms["daily_loss"] = {"cap": limits["max_daily_loss"], "used": book.day_loss(), "kind": "loss"}
    terms["total_loss"] = {"cap": limits["max_total_loss"], "used": book.total_loss(), "kind": "loss"}
    for t in terms.values():
        t["room"] = None if t["cap"] is None else max(Fraction(0), t["cap"] - t["used"])
    symbols = sorted(set(book.qty) | set(marks))
    per_symbol = {}
    for s in symbols:
        px = book.mark.get(s, book.cost.get(s, Fraction(0)))
        m = book.m(s)
        held = book.notional(s)
        pos_room = None if limits["max_position"] is None else max(Fraction(0), limits["max_position"] - held)
        order_qty = None if (limits["max_order"] is None or px <= 0) else (limits["max_order"] / (px * m)).__floor__()
        pos_qty = None if (pos_room is None or px <= 0) else (pos_room / (px * m)).__floor__()
        gross_qty = None if (terms["gross"]["room"] is None or px <= 0) else (terms["gross"]["room"] / (px * m)).__floor__()
        sendable = min(x for x in (order_qty, pos_qty, gross_qty) if x is not None) if any(
            x is not None for x in (order_qty, pos_qty, gross_qty)) else None
        per_symbol[s] = {"qty": book.qty.get(s, Fraction(0)), "mark": px, "notional": held, "position_room": pos_room,
                         "max_order_qty": order_qty, "max_add_qty_position": pos_qty, "max_add_qty_gross": gross_qty,
                         "sendable_now": sendable}
    stops = {}
    if limits["max_order"] is not None and terms["daily_loss"]["room"] is not None:
        loss_per = limits["max_order"] * adverse_pct / 100
        stops = {"adverse_pct": adverse_pct, "loss_per_max_order": loss_per,
                 "max_orders_until_daily_stop": (terms["daily_loss"]["room"] / loss_per).__floor__() if loss_per else None,
                 "max_orders_until_total_stop": (terms["total_loss"]["room"] / loss_per).__floor__()
                 if (loss_per and terms["total_loss"]["room"] is not None) else None}
    plan_rows = {}
    if plans:
        for name, p in plans["plans"].items():
            pb = plan_books.get(name)
            used = pb.gross() if pb else Fraction(0)
            lost = pb.total_loss() if pb else Fraction(0)
            halt_at = p["rails"]["drawdown_halt"] * p["slice"]
            plan_rows[name] = {"tier": p["tier"], "class": p["class"], "spread": p["spread"], "slice": p["slice"],
                               "used": used, "room": max(Fraction(0), p["slice"] - used), "lost": lost,
                               "halt_at_loss": halt_at, "loss_room": max(Fraction(0), halt_at - lost),
                               "per_position_cap": p["rails"]["max_share_per_position"] * p["slice"],
                               "halted": p["slice"] > 0 and lost >= halt_at}
    return {"unset": unset, "live": live, "terms": terms, "symbols": per_symbol, "stops": stops, "plans": plan_rows,
            "book": {"positions": {s: q for s, q in book.qty.items() if q}, "pnl": book.pnl()}}


def propose(limits: dict, book, plan_books: dict, plans: dict | None, symbol: str, side: str, qty: Fraction,
            price: Fraction, mult: Fraction = Fraction(1), plan: str = "", live: bool = False) -> dict:
    """The five certificate terms (exec/certificate.py) plus the plan terms (exec/plans.py), and the binding one."""
    sign = 1 if side == "buy" else -1
    q_after = book.qty.get(symbol, Fraction(0)) + sign * qty
    others = sum((book.notional(s) for s in book.qty if s != symbol), Fraction(0))
    pos_after = abs(q_after) * price * mult
    gross_cap = limits["max_gross"]
    if live and gross_cap is not None and limits.get("live_capital") is not None:
        gross_cap = min(gross_cap, limits["live_capital"])
    figs = {"order": (qty * price * mult, limits["max_order"], "exposure"),
            "position": (pos_after, limits["max_position"], "exposure"),
            "gross": (others + pos_after, gross_cap, "exposure"),
            "daily_loss": (book.day_loss(), limits["max_daily_loss"], "loss"),
            "total_loss": (book.total_loss(), limits["max_total_loss"], "loss")}
    rows, verdict = {}, "PASS"
    for k, (v, cap, kind) in figs.items():
        if cap is None:
            rows[k] = {"figure": v, "cap": None, "ok": False, "ratio": None}
            verdict = "REFUSE"
            continue
        over = (v >= cap) if kind == "loss" else (v > cap)
        rows[k] = {"figure": v, "cap": cap, "ok": not over, "ratio": (v / cap if cap else None)}
        if over:
            verdict = "REFUSE"
    if plans is not None:
        p = plans["plans"].get(plan)
        if not plan:
            rows["plan"] = {"figure": None, "cap": None, "ok": False, "ratio": None, "note": "NO_PLAN: every order names a plan"}
            verdict = "REFUSE"
        elif p is None:
            rows["plan"] = {"figure": None, "cap": None, "ok": False, "ratio": None, "note": f"NO_PLAN: no plan named {plan!r}"}
            verdict = "REFUSE"
        else:
            pb = plan_books.get(plan)
            p_others = sum((pb.notional(s) for s in pb.qty if s != symbol), Fraction(0)) if pb else Fraction(0)
            p_q_after = (pb.qty.get(symbol, Fraction(0)) if pb else Fraction(0)) + sign * qty
            p_pos = abs(p_q_after) * price * mult
            share_cap = p["rails"]["max_share_per_position"] * p["slice"]
            rows["plan_slice"] = {"figure": p_others + p_pos, "cap": p["slice"], "ok": p_others + p_pos <= p["slice"],
                                  "ratio": (p_others + p_pos) / p["slice"] if p["slice"] else None}
            lvl = p.get("levels", DEFAULT_LEVELS).get("max_share_per_position", "suggestion")
            rows["plan_position_share"] = {"figure": p_pos, "cap": share_cap, "ok": p_pos <= share_cap or lvl != "rule",
                                           "ratio": p_pos / share_cap if share_cap else None, "level": lvl,
                                           "advice": p_pos > share_cap and lvl == "suggestion"}
            if p["markets"] and symbol not in p["markets"]:
                rows["plan_market"] = {"figure": None, "cap": None, "ok": False, "ratio": None,
                                       "note": f"PLAN_MARKET: plan trades {', '.join(p['markets'])}"}
            for r in ("plan_slice", "plan_position_share", "plan_market"):
                if r in rows and not rows[r]["ok"]:
                    verdict = "REFUSE"
    ratios = {k: r["ratio"] for k, r in rows.items() if r.get("ratio") is not None}
    binding = max(ratios, key=ratios.get) if ratios else None
    return {"verdict": verdict, "terms": rows, "binding": binding,
            "order": {"symbol": symbol, "side": side, "qty": qty, "price": price, "mult": mult, "plan": plan}}


def render(r: dict) -> str:
    L = [f"LIMIT HEADROOM  ({'LIVE gross ceiling' if r['live'] else 'paper'}; D173 limits)"]
    if r["unset"]:
        L.append(f"  LIMITS_UNSET: {', '.join(r['unset'])} - tv-exec refuses every send until Max sets them")
    pos = ", ".join(f"{s} {q}" for s, q in sorted(r["book"]["positions"].items())) or "flat"
    L.append(f"  book: {pos}; P&L {money(r['book']['pnl'])}")
    L.append(f"  {'term':<12} {'cap':>10} {'used':>10} {'room':>10}")
    for k, t in r["terms"].items():
        cap = "unset" if t["cap"] is None else money(t["cap"])
        room = "-" if t["room"] is None else money(t["room"])
        flag = "  <-- NO ROOM" if t["room"] == 0 and t["cap"] is not None else ""
        L.append(f"  {k:<12} {cap:>10} {money(t['used']):>10} {room:>10}{flag}")
    if r["symbols"]:
        L.append("  per symbol (at its mark): position room, and the largest quantity sendable in ONE order now")
        for s, d in r["symbols"].items():
            L.append(f"    {s:<8} held {str(d['qty']):>6} @ {money(d['mark'])} = {money(d['notional']):>9}; "
                     f"position room {('-' if d['position_room'] is None else money(d['position_room']))}; "
                     f"one order <= {d['max_order_qty']} ; add <= {d['max_add_qty_position']} (position), "
                     f"<= {d['max_add_qty_gross']} (gross) -> sendable now {d['sendable_now']}")
    st = r["stops"]
    if st:
        L.append(f"  stops: a max-size order losing {float(st['adverse_pct']):g}% costs {money(st['loss_per_max_order'])}; "
                 f"{st['max_orders_until_daily_stop']} such losses reach today's stop, "
                 f"{st['max_orders_until_total_stop']} reach the total stop")
    if r["plans"]:
        L.append("  plans (slice from Max's book; used from the chain's fills that named the plan)")
        for n, p in r["plans"].items():
            L.append(f"    {n:<20} {p['tier']:<9} slice {money(p['slice']):>8} used {money(p['used']):>8} room {money(p['room']):>8}; "
                     f"lost {money(p['lost'])} of {money(p['halt_at_loss'])} halt; per-position cap {money(p['per_position_cap'])}"
                     + ("  <-- PLAN HALTED" if p["halted"] else ""))
    return "\n".join(L)


def render_propose(p: dict) -> str:
    o = p["order"]
    L = [f"PROPOSE {o['side']} {o['qty']} {o['symbol']} @ {money(o['price'])} x{o['mult']} plan {o['plan'] or '-'}: {p['verdict']}"]
    for k, t in p["terms"].items():
        if t.get("note"):
            L.append(f"  {k:<20} {t['note']}")
            continue
        cap = "unset" if t["cap"] is None else money(t["cap"])
        ratio = "" if t["ratio"] is None else f" ({float(t['ratio']):.0%})"
        L.append(f"  {k:<20} {money(t['figure']):>10} vs {cap:>10}{ratio}  {'ok' if t['ok'] else 'OVER'}"
                 + ("  <-- BINDING" if k == p["binding"] else ""))
    return "\n".join(L)


def _jsonable(x):
    if isinstance(x, dict):
        return {k: _jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_jsonable(v) for v in x]
    if isinstance(x, Fraction):
        return str(x)
    return x


def _selftest() -> bool:
    import tempfile
    ok = {}
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        (d / "limits.toml").write_text('source="D173"\nmax_order="50"\nmax_position="200"\nmax_gross="500"\n'
                                       'max_daily_loss="25"\nmax_total_loss="100"\nlive_capital="100"\n',
                                       encoding="utf-8")
        (d / "plans.toml").write_text('[book]\ntotal_usd="100"\n[[plan]]\nname="ps"\nclass="diverse"\nspread=75\n'
                                      'allocation="$60"\ntier="paper"\n[[plan]]\nname="pe"\nclass="experimental"\n'
                                      'spread=30\nallocation="20%"\ntier="paper"\n', encoding="utf-8")
        rows = roundtrip_rows("k1", "s", "d1", "F", "buy", 4, "12", "12.10", "12.10", "2026-10-21T10:00:00+00:00",
                              "2026-10-21T10:00:05+00:00", plan="ps")
        synth_chain(d / "chain.jsonl", rows)
        limits = load_limits(d / "limits.toml")
        plans = load_plans(d / "plans.toml")
        ok["plan slices: $60 and 20% of 100 = $20"] = plans["plans"]["ps"]["slice"] == 60 and plans["plans"]["pe"]["slice"] == 20
        entries, _ = read_chain(d / "chain.jsonl")
        book, pbs = replay(entries)
        r = report(limits, book, pbs, plans, {"F": F("12.10")}, live=False)
        ok["gross used 48.4, room 451.6"] = r["terms"]["gross"]["used"] == F("48.4") and r["terms"]["gross"]["room"] == F("451.6")
        sym = r["symbols"]["F"]
        ok["one order <= 4 shares at 12.10 (50/12.10); position add <= 12"] = sym["max_order_qty"] == 4 and sym["max_add_qty_position"] == 12
        ok["sendable now is the smallest of the three"] = sym["sendable_now"] == 4
        ok["stops: $5 per max order at 10% -> 5 to the daily stop, 20 to the total"] = (
            r["stops"]["max_orders_until_daily_stop"] == 5 and r["stops"]["max_orders_until_total_stop"] == 20)
        ok["plan ps used 48.4 of 60; halt at (1 - 0.75 x 0.75) x 60 = 26.25"] = (r["plans"]["ps"]["used"] == F("48.4")
                                                                              and r["plans"]["ps"]["halt_at_loss"] == F("26.25"))
        book, pbs = replay(entries)
        r_live = report(limits, book, pbs, plans, {}, live=True)
        ok["live gross ceiling is min(500, 100)"] = r_live["terms"]["gross"]["cap"] == 100
        book, pbs = replay(entries)
        p = propose(limits, book, pbs, plans, "F", "buy", Fraction(1), F("12.10"), plan="ps")
        ok["propose 1 more in ps: 5 x 12.10 = 60.5 over the $60 slice; the 32.5% share cap ($19.50) binds hardest"] = (
            p["verdict"] == "REFUSE" and p["binding"] == "plan_position_share" and p["terms"]["plan_slice"]["figure"] == F("60.5"))
        p2 = propose(limits, book, pbs, plans, "F", "buy", Fraction(5), F("12.10"), plan="pe")
        ok["propose 5 in plan pe: order 60.5 over 50 refuses; the share cap (73% of 20) is advice at its default level (D186)"] = (
            p2["verdict"] == "REFUSE" and not p2["terms"]["order"]["ok"] and p2["terms"]["plan_position_share"]["ok"]
            and p2["terms"]["plan_position_share"]["advice"] and p2["terms"]["plan_position_share"]["level"] == "suggestion")
        p3 = propose(limits, book, pbs, plans, "F", "sell", Fraction(4), F("12.10"), plan="ps")
        ok["closing the position passes; no plan named refuses"] = p3["verdict"] == "PASS" and propose(
            limits, book, pbs, plans, "F", "sell", Fraction(1), F("12.10"))["verdict"] == "REFUSE"
        text = render(r) + render_propose(p)
        ok["renders the BINDING marker and the plan rows"] = "BINDING" in text and "ps " in text
        unset = dict(limits, max_order=None)
        ok["an unset limit is named"] = report(unset, replay(entries)[0], {}, None, {}, False)["unset"] == ["max_order"]
    for k, v in ok.items():
        print(("PASS" if v else "FAIL"), k)
    return all(ok.values())


def _arg(argv, flag, default=None):
    return argv[argv.index(flag) + 1] if flag in argv else default


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    lim_p, chain_p, plans_p = Path(_arg(argv, "--limits", DEFAULT_LIMITS)), Path(_arg(argv, "--chain", DEFAULT_CHAIN)), \
        Path(_arg(argv, "--plans", DEFAULT_PLANS))
    if not lim_p.exists():
        print(f"no limits file at {lim_p}")
        return 2
    limits = load_limits(lim_p, live="--live" in argv)
    entries = read_chain(chain_p)[0] if chain_p.exists() else []
    book, pbs = replay(entries)
    plans = load_plans(plans_p) if plans_p.exists() else None
    marks = {}
    for i, a in enumerate(argv):
        if a == "--mark":
            s, px = argv[i + 1].split("=")
            marks[s] = F(px)
    live = "--live" in argv
    adverse = F(_arg(argv, "--adverse-pct", "10"))
    if "--propose" in argv:
        i = argv.index("--propose")
        sym, side, qty, px = argv[i + 1], argv[i + 2], F(argv[i + 3]), F(argv[i + 4])
        for s, m in marks.items():
            book.set_mark(s, m, book.day or "0000-00-00")
        p = propose(limits, book, pbs, plans, sym, side, qty, px, F(_arg(argv, "--mult", "1")), _arg(argv, "--plan", ""), live)
        print(json.dumps(_jsonable(p), indent=2) if "--json" in argv else render_propose(p))
        return 0 if p["verdict"] == "PASS" else 1
    r = report(limits, book, pbs, plans, marks, live, adverse)
    print(json.dumps(_jsonable(r), indent=2) if "--json" in argv else render(r))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

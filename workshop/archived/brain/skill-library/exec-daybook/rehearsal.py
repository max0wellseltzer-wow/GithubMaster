"""rehearsal - a dress rehearsal of the whole §16 paper-to-live path on a synthetic four-week campaign.

    python rehearsal.py                      # run the rehearsal, print every instrument's page and the cross-checks
    python rehearsal.py --out DIR            # also write the paper and live chains + exec dir there to play with
    python rehearsal.py --seed 7 --json
    python rehearsal.py --selftest

The five tv-exec instruments (exec-daybook, limit-headroom, fill-quality, paper-live-drift, live-preflight) were each
built and run on a chain holding ONE paper fill. This script manufactures what the chain will look like when the
paper month is over - 4 weeks, several strategies and symbols, refusals of every family, a halt and a restart, a
reconcile - plus a live chain that drifts from it in planted, known ways, then runs all five instruments on those
chains and checks that they agree with each other and with the plants:

  daybook      the sum of every day's realized P&L equals the book's realized P&L (one arithmetic, many pages)
  headroom     the same book under the D173 limits names the binding term for a max-size order
  fill-quality the planted slippage is seen as COSTS_UNDERSTATED against the backtest's assumed bps
  drift        the planted gaps and worse fills come out DRIFTING with the planted largest cause
  preflight    GO when the machine side is clean; the paper weeks are reported from the first FILL (not the first
               intent - a seed whose first day was all refusals taught that), never a gate (D191); the Max-hand
               items (the code lock, the keys) are the only difference between the rehearsal's GO and a NO-GO

Nothing here touches C:/Autotrade. Every number is synthetic and labelled so. The point is the integration: five
read-only tools sharing one reader must tell one story about one chain.
"""
from __future__ import annotations

import json
import random
import sys
import tempfile
from datetime import date, timedelta
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
for sib in ("exec-daybook", "limit-headroom", "fill-quality", "paper-live-drift", "live-preflight"):
    p = str(HERE.parent / sib)
    if p not in sys.path:
        sys.path.insert(0, p)

import daybook  # noqa: E402
import drift  # noqa: E402
import fill_quality  # noqa: E402
import headroom  # noqa: E402
import preflight  # noqa: E402
from execchain import F, book_class, fills, read_chain, replay, roundtrip_rows, synth_chain  # noqa: E402

CAPS = {"order": "50", "position": "200", "gross": "500", "daily_loss": "25", "total_loss": "100"}
SYMBOLS = {"F": "12.40", "SOFI": "9.80", "PLTR": "27.50", "NIO": "6.10", "AAL": "14.20"}
STRATEGIES = ("trend-2h", "breakout-6h")
ASSUMED_BPS = 5.0          # what the backtests assumed per side
PLANT_SLIP_BPS = 3.0       # market fills land this far beyond the touch, on average
LIVE_WORSE_BPS = 8.0       # live fills are this much worse than paper's
LIVE_GAP_EVERY = 9         # every 9th decision is missing on live (a process gap)

LIMITS_TOML = ('source = "D173 (rehearsal copy)"\nmax_order = "50"\nmax_position = "200"\nmax_gross = "500"\n'
               'max_daily_loss = "25"\nmax_total_loss = "100"\nlive_capital = "100"\n')
EXEC_TOML = 'tier = "paper"\nbroker = "alpaca-live"\n'
PLANS_TOML = ('[book]\ntotal_usd = "100"\n\n[[plan]]\nname = "paper-spread"\nclass = "diverse"\nspread = 75\n'
              'allocation = "$60"\ntier = "paper"\nlevels = { max_share_per_position = "rule" }\n\n'
              '[[plan]]\nname = "paper-experiment"\nclass = "experimental"\n'
              'spread = 30\nallocation = "$20"\ntier = "paper"\n')


def _q(x: Fraction) -> str:
    return f"{float(x):.4f}"


REFUSAL_CODE = {"order": "LIMIT_CERT_FAILED: order over its cap", "position": "LIMIT_CERT_FAILED: position over its cap",
                "gross": "LIMIT_CERT_FAILED: gross over its cap", "daily_loss": "LIMIT_CERT_FAILED: daily loss at its cap",
                "total_loss": "LIMIT_CERT_FAILED: total loss at its cap", "plan_slice": "PLAN_SLICE: slice full",
                "plan_position_share": "PLAN_POSITION_SHARE: position over the plan's per-position share",
                "plan_market": "PLAN_MARKET: not in the plan's markets"}
TERMS = ("order", "position", "gross", "daily_loss", "total_loss", "plan_slice", "plan_position_share", "plan_market")


def campaign(seed: int, start: date, limits: dict, plans: dict, weeks: int = 4):
    """(paper_rows, live_rows, plants) in tv-exec's shapes, deterministic for a seed.

    Every synthetic decision is priced through limit-headroom's propose() - the same certificate and plan arithmetic
    tv-exec applies - so the chain holds only orders tv-exec would have sent and refusals it would have written.
    """
    Book = book_class()
    rng = random.Random(seed)
    px = {s: F(v) for s, v in SYMBOLS.items()}
    book, plan_books = Book(), {}
    paper, live = [], []
    plants = {"refused": 0, "refused_by": {}, "decisions": 0, "live_missing": 0, "live_gate_diff": 0, "fills": 0}
    n = 0
    for d in range(weeks * 7):
        day = start + timedelta(days=d)
        if day.weekday() >= 5:
            continue
        for s in SYMBOLS:                                   # the day's drift, 0.6% sd
            px[s] = max(F("1"), px[s] * (1 + F(str(round(rng.gauss(0, 0.006), 5)))))
            book.set_mark(s, px[s], day.isoformat())
        for k in range(rng.randint(2, 4)):
            n += 1
            strat = STRATEGIES[n % 2]
            sym = rng.choice(list(SYMBOLS))
            held = book.qty.get(sym, Fraction(0))
            side = "sell" if held > 0 and rng.random() < 0.5 else "buy"
            t0 = f"{day.isoformat()}T{14 + k:02d}:{rng.randint(0, 59):02d}:00+00:00"
            t1 = t0[:17] + f"{rng.randint(1, 9):02d}+00:00"
            half = px[sym] * F(str(round(rng.uniform(0.0004, 0.0012), 6)))   # half-spread 4..12 bps
            bid, ask = px[sym] - half, px[sym] + half
            if side == "buy":
                qty = Fraction(rng.randint(1, 3)) if n % 11 else Fraction(12)      # every 11th buy is oversize on purpose
            else:
                qty = held
            key, did = f"p{n:03d}", f"d{n:03d}"
            plants["decisions"] += 1
            prop = None
            if n == 17:                                                              # one feed problem on paper
                verdict = "STALE_FEED: quote 40s old"
            else:
                prop = headroom.propose(limits, book, plan_books, plans, sym, side, qty, ask if side == "buy" else bid,
                                        plan="paper-spread")
                bad = [t for t in TERMS if t in prop["terms"] and not prop["terms"][t]["ok"]]
                verdict = "PASS" if prop["verdict"] == "PASS" else REFUSAL_CODE[bad[0]]
            if verdict != "PASS":
                rows = roundtrip_rows(key, strat, did, sym, side, qty, _q(bid), _q(ask), "0", t0, t1, plan="paper-spread",
                                      verdict=verdict)
                paper += rows
                live += _relabel(rows, "l")
                plants["refused"] += 1
                fam = verdict.split(":")[0]
                plants["refused_by"][fam] = plants["refused_by"].get(fam, 0) + 1
                continue
            slip = (ask if side == "buy" else bid) * F(str(round(rng.gauss(PLANT_SLIP_BPS, 1.5) / 10000, 7)))
            fill = F(_q((ask + slip) if side == "buy" else (bid - slip)))
            rows = roundtrip_rows(key, strat, did, sym, side, qty, _q(bid), _q(ask), _q(fill), t0, t1, plan="paper-spread")
            rows[0][1]["certificate"] = {"figures": {t: str(prop["terms"][t]["figure"]) for t in CAPS}, "caps": CAPS}
            paper += rows
            plants["fills"] += 1
            sgn = qty if side == "buy" else -qty
            book.fill(sym, sgn, fill, day.isoformat())
            plan_books.setdefault("paper-spread", Book()).fill(sym, sgn, fill, day.isoformat())
            if n % LIVE_GAP_EVERY == 0:
                plants["live_missing"] += 1
                continue
            if n == 5:                                            # one gate diff: live's feed was stale
                lrows = roundtrip_rows("l" + key, strat, did, sym, side, qty, _q(bid), _q(ask), "0", t0, t1, plan="paper-spread",
                                       verdict="STALE_FEED: quote 31s old")
                plants["live_gate_diff"] += 1
            else:
                worse = fill * F(str(LIVE_WORSE_BPS / 10000))
                lfill = fill + (worse if side == "buy" else -worse)
                lrows = roundtrip_rows("l" + key, strat, did, sym, side, qty, _q(bid), _q(ask), _q(lfill), t0, t1, plan="paper-spread")
                lrows[0][1]["certificate"] = rows[0][1]["certificate"]
            for r in lrows:
                r[1]["tier"] = "paper"                           # D191: a live broker takes any tier but research
                r[1]["broker"] = "alpaca-live"
            live += lrows
        if d == 9:                                                # one reconcile drift -> halt, restarted next morning
            paper += [("RECONCILE", {"drift": ["NIO: broker 3, book 2"]}, f"{day.isoformat()}T20:00:00+00:00"),
                      ("HALT", {"code": "RECON_DRIFT: NIO broker 3, book 2", "day": day.isoformat()}, f"{day.isoformat()}T20:00:01+00:00")]
        if d == 10:
            paper.append(("RESTART", {"note": "Max: broker fill was late, books agree now", "was": "RECON_DRIFT"},
                          f"{day.isoformat()}T13:00:00+00:00"))
    return paper, live, plants


def _relabel(rows, prefix):
    out = []
    for k, b, t in rows:
        b2 = json.loads(json.dumps(b))
        b2["key"] = prefix + b2["key"]
        out.append((k, b2, t))
    return out


def run(seed: int = 1, start: date = date(2026, 10, 26), out: Path | None = None) -> dict:
    with tempfile.TemporaryDirectory() as td:
        root = out or Path(td)
        ex = root / "tv-exec"
        (ex / "data").mkdir(parents=True, exist_ok=True)
        (ex / "limits.toml").write_text(LIMITS_TOML, encoding="utf-8")
        (ex / "exec.toml").write_text(EXEC_TOML, encoding="utf-8")
        plans_p = root / "trading_plans.toml"
        plans_p.write_text(PLANS_TOML, encoding="utf-8")
        limits = headroom.load_limits(ex / "limits.toml")
        plans = headroom.load_plans(plans_p)
        paper_rows, live_rows, plants = campaign(seed, start, limits, plans)
        paper_p, live_p = ex / "data" / "audit.chain.jsonl", root / "live.audit.chain.jsonl"
        synth_chain(paper_p, paper_rows)
        synth_chain(live_p, live_rows)
        paper, _ = read_chain(paper_p)
        live, _ = read_chain(live_p)
        pages, checks = {}, {}

        # 1 daybook: every day, and the sum of the days equals the book
        ds = daybook.days(paper)
        summaries = [daybook.summarize(paper, d) for d in ds]
        book, plan_books = replay(paper)
        realized_sum = sum((s["realized_today"] for s in summaries), Fraction(0))
        checks["daybook: sum of daily realized == book realized"] = realized_sum == book.realized
        checks["daybook: fills over all days == fills on the chain"] = sum(s["fills"] for s in summaries) == plants["fills"]
        checks["daybook: reconcile drift, halt and restart appear in that order"] = [k for s in summaries for _, k, _ in s["switches"]] == ["RECONCILE", "HALT", "RESTART"]
        checks["daybook: every refusal the gate wrote is counted, by family"] = (
            sum(n for s in summaries for n in s["refusals"].values()) == plants["refused"] > 0)
        busiest = max(summaries, key=lambda s: s["fills"] + s["verdicts"].get("REFUSED", 0))
        pages["daybook"] = daybook.render(busiest)
        pages["month"] = _month_strip(summaries)

        # 2 headroom: the same book; a max-size buy names its binding term
        marks = dict(book.mark)
        rep = headroom.report(limits, book, plan_books, plans, marks, live=True)
        checks["headroom: book P&L == daybook's total P&L on the last day"] = rep["book"]["pnl"] == summaries[-1]["pnl"]
        checks["headroom: paper-spread's used gross never left its $60 slice"] = rep["plans"]["paper-spread"]["used"] <= Fraction(60)
        prop = headroom.propose(limits, book, plan_books, plans, "PLTR", "buy", Fraction(1), F(SYMBOLS["PLTR"]), plan="paper-spread", live=True)
        checks["headroom: ONE share of PLTR ($27.50) is REFUSED by the plan's $19.50 per-position share"] = (
            prop["verdict"] == "REFUSE" and prop["binding"] == "plan_position_share")
        pages["headroom"] = headroom.render(rep) + "\n" + headroom.render_propose(prop)

        # 3 fill quality: the planted slippage against the assumed bps
        meas, skipped = fill_quality.measure([f for f in fills(paper) if not f["orphan"]])
        v = fill_quality.verdict(meas, ASSUMED_BPS)
        checks["fill-quality: every fill measured, none skipped"] = len(meas) == plants["fills"] and skipped == 0
        checks["fill-quality: planted touch+3 bps on 4-12 bps half-spreads reads COSTS_UNDERSTATED vs 5 assumed"] = v["verdict"] == "COSTS_UNDERSTATED"
        pages["fill_quality"] = fill_quality.render(fill_quality.group(meas, "side"), v, skipped, "side")

        # 4 drift: the planted gaps and worse fills
        cmp_ = drift.compare(drift.decisions(paper), drift.decisions(live), max_bps=5.0)
        c = cmp_["causes"]
        checks["drift: every planted live gap is ONLY_PAPER"] = c.get("ONLY_PAPER", 0) == plants["live_missing"]
        checks["drift: the one planted stale-feed refusal is a GATE_DIFF"] = sum(v for k, v in c.items() if k.startswith("GATE_DIFF")) == plants["live_gate_diff"]
        checks["drift: live-worse mean within 1 bps of the planted 8"] = abs(cmp_["live_worse_bps_mean"] - LIVE_WORSE_BPS) < 1.0
        checks["drift: verdict DRIFTING"] = cmp_["verdict"] == "DRIFTING"
        pages["drift"] = drift.render(cmp_)

        # 5 preflight: machine side clean, 4.0 weeks on, the lock lifted and the keys set -> GO; today's hands -> NO-GO
        first_fill = date.fromisoformat(min(f["day"] for f in fills(paper)))   # the paper clock starts at the first FILL
        as_of = first_fill + timedelta(days=28)
        granted = {"plans": preflight.light_plans, "capability": lambda r: (True, "rehearsal: lock assumed lifted"),
                   "keys": lambda: {k: True for k in preflight.LIVE_KEYS},
                   "verify": lambda r, ch: (True, "rehearsal: synthetic hashes, not verified")}
        today = dict(granted, capability=lambda r: (False, "rehearsal: lock on, as today"),
                     keys=lambda: {k: False for k in preflight.LIVE_KEYS})
        go = preflight.check(ex, plans_p, "paper-spread", root, as_of, granted)
        nogo = preflight.check(ex, plans_p, "paper-spread", root, as_of, today)
        checks["preflight: GO once the code lock is lifted and the keys exist"] = go["verdict"] == "GO"
        checks["preflight: with today's hands (lock on, no keys) the ONLY NO-GO items are CODE LOCK and KEYS"] = (
            nogo["verdict"] == "NO-GO" and sorted(i["area"] for i in nogo["items"] if i["status"] == "NO-GO") == ["CODE LOCK", "KEYS"])
        pages["preflight"] = preflight.render(go)

        res = {"seed": seed, "start": start.isoformat(), "as_of": as_of.isoformat(), "plants": plants,
               "paper_entries": len(paper), "live_entries": len(live), "days": len(ds),
               "book": {"realized": str(book.realized), "pnl": str(book.pnl()), "positions": {s: str(q) for s, q in book.qty.items() if q}},
               "fill_quality": {"verdict": v["verdict"], "n": v["n"], "mean_bps": v.get("mean_bps")},
               "drift": {"verdict": cmp_["verdict"], "top_cause": cmp_["top_cause"], "causes": dict(c),
                         "live_worse_bps_mean": cmp_["live_worse_bps_mean"]},
               "preflight_granted": go["verdict"], "preflight_today": nogo["verdict"],
               "checks": checks, "pages": pages, "out": str(root) if out else None}
        return res


def _month_strip(summaries: list[dict]) -> str:
    """One line per week, one cell per trading day: fills, refusals and the day's realized P&L."""
    L = ["PAPER MONTH  (synthetic)  day: fills/refused  realized"]
    week, cur = [], None
    for s in summaries:
        d = date.fromisoformat(s["day"])
        wk = d.isocalendar()[1]
        if cur is not None and wk != cur:
            L.append("  " + "   ".join(week))
            week = []
        cur = wk
        r = s["realized_today"]
        mark = "+" if r > 0 else ("-" if r < 0 else "=")
        week.append(f"{s['day'][5:]} {s['fills']}/{s['verdicts'].get('REFUSED', 0)} {mark}{abs(float(r)):5.2f}")
    if week:
        L.append("  " + "   ".join(week))
    return "\n".join(L)


def render(res: dict) -> str:
    p = res["plants"]
    L = [f"§16 DRESS REHEARSAL  seed {res['seed']}  paper {res['start']} .. {res['as_of']} (4 weeks, {res['days']} trading days)",
         f"  synthetic chain: {res['paper_entries']} paper entries, {res['live_entries']} live entries; {p['decisions']} decisions, "
         f"{p['fills']} fills, {p['refused']} refusals ({', '.join(f'{k} {v}' for k, v in sorted(p['refused_by'].items()))}), "
         f"1 reconcile drift -> halt -> restart",
         f"  planted drift: {p['live_missing']} decisions missing on live, {p['live_gate_diff']} stale-feed refusal, fills {LIVE_WORSE_BPS:.0f} bps worse",
         "", res["pages"]["month"], "", res["pages"]["daybook"], "", res["pages"]["headroom"], "", res["pages"]["fill_quality"], "",
         res["pages"]["drift"], "", res["pages"]["preflight"], "", "CROSS-CHECKS (the five instruments against each other and the plants)"]
    for k, v in res["checks"].items():
        L.append(f"  {'PASS' if v else 'FAIL'} {k}")
    n_ok = sum(res["checks"].values())
    L.append(f"  {n_ok}/{len(res['checks'])} agree" + ("" if n_ok == len(res["checks"]) else "  <-- the instruments disagree; read the FAIL lines"))
    if res["out"]:
        L.append(f"  chains and exec dir written under {res['out']}")
    return "\n".join(L)


def _selftest() -> bool:
    ok = {}
    for seed in (1, 2, 3):
        res = run(seed=seed)
        ok[f"seed {seed}: every cross-check passes ({sum(res['checks'].values())}/{len(res['checks'])})"] = all(res["checks"].values())
    r1, r1b = run(seed=1), run(seed=1)
    ok["deterministic: the same seed gives the same book"] = r1["book"] == r1b["book"]
    ok["different seeds give different books"] = run(seed=1)["book"] != run(seed=2)["book"]
    for k, v in ok.items():
        print(("PASS" if v else "FAIL"), k)
    return all(ok.values())


def main(argv) -> int:
    if argv and argv[0] == "--selftest":
        return 0 if _selftest() else 1
    seed = int(argv[argv.index("--seed") + 1]) if "--seed" in argv else 1
    out = Path(argv[argv.index("--out") + 1]) if "--out" in argv else None
    if out:
        out.mkdir(parents=True, exist_ok=True)
    res = run(seed=seed, out=out)
    if "--json" in argv:
        res = dict(res)
        res.pop("pages")
        print(json.dumps(res, indent=2, default=str))
    else:
        print(render(res))
    return 0 if all(res["checks"].values()) else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

"""drift - match the paper run and the live (or shadow) run of a strategy decision by decision (backs paper-live-drift).

    python drift.py PAPER_CHAIN LIVE_CHAIN [--strategy NAME] [--max-bps 10] [--json]
    python drift.py --selftest

Both chains are tv-exec audit chains (data/audit.chain.jsonl of two tv-exec instances, or one instance over two
periods copied apart). Decisions are matched by (strategy, decision_id) - the id a strategy gives its own decision,
which is the same whatever tier or plan it runs under. For each matched pair it classifies where the runs part:
INTENT_DIFF (different symbol, side, quantity or type), GATE_DIFF (one passed, the other was refused - the live
refusal family named), UNFILLED_LIVE / UNFILLED_PAPER (passed but no fill), PRICE (both filled; live-worse bps,
sign aware), SAME. Decisions seen on one side only are ONLY_PAPER / ONLY_LIVE. The verdict is TRACKING or DRIFTING
with the largest cause named, and the dollars live gave up against paper on the matched fills. Read-only.
"""
from __future__ import annotations

import json
import statistics
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "exec-daybook"))
from execchain import F, fills, money, read_chain, roundtrip_rows, synth_chain  # noqa: E402


def decisions(entries: list[dict], strategy: str | None = None) -> dict[tuple[str, str], dict]:
    """(strategy, decision_id) -> {intent, verdict, sent, shadow, fill_qty, vwap, fill_time, rejected}."""
    out: dict[tuple[str, str], dict] = {}
    by_key: dict[str, tuple[str, str]] = {}
    for e in entries:
        k, b = e["kind"], e["body"]
        if k == "INTENT":
            it = b.get("intent", {})
            if strategy and it.get("strategy") != strategy:
                continue
            did = (it.get("strategy", "?"), it.get("decision_id", "?"))
            by_key[b["key"]] = did
            if did in out and b.get("verdict") == "DUPLICATE":
                out[did]["duplicates"] += 1
                continue
            d = out.setdefault(did, {"intent": {x: it.get(x) for x in ("symbol", "side", "qty", "order_type", "limit_price")},
                                     "verdict": None, "tier": b.get("tier"), "sent": False, "fill_qty": Fraction(0),
                                     "notional": Fraction(0), "fill_time": None, "rejected": False, "duplicates": 0,
                                     "time": e.get("time_utc")})
            if d["verdict"] is None or d["verdict"] != "PASS":
                d["verdict"] = b.get("verdict")
        elif k == "ORDER" and b["key"] in by_key:
            out[by_key[b["key"]]]["sent"] = True
        elif k == "BROKER" and b["key"] in by_key and b.get("status") != "accepted":
            out[by_key[b["key"]]]["rejected"] = True
    for f in fills(entries):
        did = by_key.get(f["key"])
        if did is None or did not in out or f["orphan"]:
            continue
        d = out[did]
        d["fill_qty"] += f["qty"]
        d["notional"] += f["qty"] * f["price"]
        d["fill_time"] = d["fill_time"] or f["time"]
    for d in out.values():
        d["vwap"] = d["notional"] / d["fill_qty"] if d["fill_qty"] else None
    return out


def compare(paper: dict, live: dict, max_bps: float = 10.0) -> dict:
    rows, causes = [], Counter()
    live_worse_bps, slip_dollars = [], Fraction(0)
    for did in sorted(set(paper) | set(live), key=lambda x: (x[0], x[1])):
        p, lr = paper.get(did), live.get(did)
        if p is None or lr is None:
            cause = "ONLY_PAPER" if lr is None else "ONLY_LIVE"
            rows.append({"decision": did, "cause": cause})
            causes[cause] += 1
            continue
        if p["intent"] != lr["intent"]:
            rows.append({"decision": did, "cause": "INTENT_DIFF", "paper": p["intent"], "live": lr["intent"]})
            causes["INTENT_DIFF"] += 1
            continue
        pv, lv = p["verdict"], lr["verdict"]
        if (pv == "PASS") != (lv == "PASS"):
            fam = (lv if lv != "PASS" else pv).split(":")[0]
            rows.append({"decision": did, "cause": "GATE_DIFF", "paper": pv, "live": lv})
            causes[f"GATE_DIFF {fam}" + ("" if lv != "PASS" else " (paper refused)")] += 1
            continue
        if pv != "PASS":
            rows.append({"decision": did, "cause": "SAME", "note": "both refused"})
            causes["SAME"] += 1
            continue
        if lr["tier"] == "shadow" and not lr["sent"]:
            rows.append({"decision": did, "cause": "SAME", "note": "shadow: verdicts agree"})
            causes["SAME (shadow)"] += 1
            continue
        pf, lf = p["fill_qty"] > 0, lr["fill_qty"] > 0
        if pf and not lf:
            rows.append({"decision": did, "cause": "UNFILLED_LIVE", "live_rejected": lr["rejected"]})
            causes["UNFILLED_LIVE" + (" (broker rejected)" if lr["rejected"] else "")] += 1
            continue
        if lf and not pf:
            rows.append({"decision": did, "cause": "UNFILLED_PAPER"})
            causes["UNFILLED_PAPER"] += 1
            continue
        if not pf and not lf:
            rows.append({"decision": did, "cause": "SAME", "note": "neither filled"})
            causes["SAME"] += 1
            continue
        sign = 1 if p["intent"]["side"] == "buy" else -1
        bps = float(sign * (lr["vwap"] - p["vwap"]) / p["vwap"] * 10000)
        qty = min(p["fill_qty"], lr["fill_qty"])
        slip_dollars += sign * (lr["vwap"] - p["vwap"]) * qty
        live_worse_bps.append(bps)
        partial = p["fill_qty"] != lr["fill_qty"]
        cause = "PRICE" if abs(bps) > 1e-9 or partial else "SAME"
        rows.append({"decision": did, "cause": cause, "live_worse_bps": bps, "paper_qty": p["fill_qty"], "live_qty": lr["fill_qty"]})
        causes[cause + (" (qty differs)" if partial else "")] += 1
    n_p, n_l = len(paper), len(live)
    matched = sum(1 for r in rows if r["cause"] not in ("ONLY_PAPER", "ONLY_LIVE"))
    bad = {c: n for c, n in causes.items() if not c.startswith("SAME")}
    # PRICE rows count as drift only when the mean live-worse cost passes max_bps
    mean_bps = statistics.fmean(live_worse_bps) if live_worse_bps else 0.0
    price_drift = mean_bps > max_bps
    serious = {c: n for c, n in bad.items() if not c.startswith("PRICE")}
    if price_drift:
        serious[f"PRICE mean {mean_bps:.1f} bps > {max_bps:g}"] = sum(n for c, n in bad.items() if c.startswith("PRICE"))
    total = max(1, len(rows))
    share_serious = sum(serious.values()) / total
    verdict = "TRACKING" if share_serious <= 0.05 else "DRIFTING"
    top = max(serious, key=serious.get) if serious else None
    return {"paper_decisions": n_p, "live_decisions": n_l, "matched": matched, "causes": dict(causes),
            "live_worse_bps_mean": mean_bps, "live_worse_bps_median": statistics.median(live_worse_bps) if live_worse_bps else 0.0,
            "priced_pairs": len(live_worse_bps), "slippage_dollars_live_vs_paper": slip_dollars,
            "share_serious": share_serious, "verdict": verdict, "top_cause": top, "rows": rows}


def render(c: dict) -> str:
    L = [f"PAPER vs LIVE DRIFT   paper {c['paper_decisions']} decisions, live {c['live_decisions']}, matched {c['matched']}"]
    for cause, n in sorted(c["causes"].items(), key=lambda x: (-x[1], x[0])):
        L.append(f"  {n:>5}  {cause}")
    if c["priced_pairs"]:
        L.append(f"  fills priced on both sides: {c['priced_pairs']}; live worse by mean {c['live_worse_bps_mean']:.1f} bps, "
                 f"median {c['live_worse_bps_median']:.1f}; live gave up {money(c['slippage_dollars_live_vs_paper'])} vs paper")
    L.append(f"  VERDICT {c['verdict']}" + (f" - largest cause: {c['top_cause']}" if c["top_cause"] else "")
             + f"  ({c['share_serious']:.0%} of decisions part seriously; TRACKING allows 5%)")
    return "\n".join(L)


def _jsonable(x):
    if isinstance(x, dict):
        return {str(k): _jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_jsonable(v) for v in x]
    if isinstance(x, Fraction):
        return str(x)
    return x


def _selftest() -> bool:
    import tempfile
    ok = {}
    with tempfile.TemporaryDirectory() as td:
        pp, lp = Path(td) / "paper.jsonl", Path(td) / "live.jsonl"
        P, Lr = [], []
        for i in range(20):
            t0, t1 = f"2026-10-21T10:{i:02d}:00+00:00", f"2026-10-21T10:{i:02d}:03+00:00"
            P += roundtrip_rows(f"p{i}", "trend", f"d{i}", "F", "buy", 2, "10", "10.02", "10.02", t0, t1, plan="ps")
            if i == 0:
                continue                                                   # ONLY_PAPER
            if i == 1:
                Lr += roundtrip_rows(f"l{i}", "trend", f"d{i}", "F", "buy", 2, "10", "10.02", "10.02", t0, t1, plan="ps",
                                     verdict="STALE_FEED: quote 40.0 s old")      # GATE_DIFF
                continue
            if i == 2:
                rows = roundtrip_rows(f"l{i}", "trend", f"d{i}", "F", "buy", 2, "10", "10.02", "10.02", t0, t1, plan="ps")
                Lr += rows[:3]                                             # sent, never filled -> UNFILLED_LIVE
                continue
            px = "10.03" if i % 2 else "10.02"                            # half the fills 1 cent worse (~10 bps)
            Lr += roundtrip_rows(f"l{i}", "trend", f"d{i}", "F", "buy", 2, "10", "10.02", px, t0, t1, plan="ps")
        Lr += roundtrip_rows("lx", "trend", "dx", "G", "sell", 1, "5", "5.01", "5", "2026-10-21T11:00:00+00:00",
                             "2026-10-21T11:00:01+00:00")                   # ONLY_LIVE
        synth_chain(pp, P)
        synth_chain(lp, Lr)
        paper, live = decisions(read_chain(pp)[0]), decisions(read_chain(lp)[0])
        ok["20 paper decisions, 20 live (19 shared + one only-live)"] = len(paper) == 20 and len(live) == 20
        c = compare(paper, live, max_bps=10)
        cs = c["causes"]
        ok["causes: 1 ONLY_PAPER, 1 ONLY_LIVE, 1 GATE_DIFF STALE_FEED, 1 UNFILLED_LIVE"] = (
            cs.get("ONLY_PAPER") == 1 and cs.get("ONLY_LIVE") == 1 and cs.get("GATE_DIFF STALE_FEED") == 1
            and cs.get("UNFILLED_LIVE") == 1)
        ok["17 priced pairs, 9 PRICE (odd i) and 8 SAME"] = c["priced_pairs"] == 17 and cs.get("PRICE") == 9 and cs.get("SAME") == 8
        ok["live gave up 9 x 2 x $0.01 = $0.18"] = c["slippage_dollars_live_vs_paper"] == F("0.18")
        ok["mean live-worse ~5.3 bps under 10: price is not drift; 4 serious of 21 -> DRIFTING"] = (
            abs(c["live_worse_bps_mean"] - (9 * 9.98) / 17) < 0.1 and c["verdict"] == "DRIFTING")
        c2 = compare(paper, live, max_bps=1)
        ok["with max 1 bps the PRICE rows become the largest cause"] = c2["top_cause"].startswith("PRICE")
        same = compare(paper, paper)
        ok["a chain against itself is TRACKING with every row SAME"] = (
            same["verdict"] == "TRACKING" and set(same["causes"]) == {"SAME"})
        ok["--strategy filters"] = len(decisions(read_chain(lp)[0], strategy="nobody")) == 0
        ok["render names the verdict and the largest cause"] = "VERDICT DRIFTING - largest cause" in render(c)
    for k, v in ok.items():
        print(("PASS" if v else "FAIL"), k)
    return all(ok.values())


def _arg(argv, flag, default=None):
    return argv[argv.index(flag) + 1] if flag in argv else default


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if len(argv) < 2:
        print(__doc__)
        return 2
    pp, lp = Path(argv[0]), Path(argv[1])
    for p in (pp, lp):
        if not p.exists():
            print(f"no chain at {p}")
            return 2
    strat = _arg(argv, "--strategy")
    paper, live = decisions(read_chain(pp)[0], strat), decisions(read_chain(lp)[0], strat)
    c = compare(paper, live, float(_arg(argv, "--max-bps", "10")))
    print(json.dumps(_jsonable(c), indent=2) if "--json" in argv else render(c))
    return 0 if c["verdict"] == "TRACKING" else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

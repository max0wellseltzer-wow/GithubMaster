"""counterparty_view - every trade has another side. For each strategy item name who is taking the other side, why they
would, what the turnover pays market makers in spread, and whether the other side might be the informed one; for a
text, rewrite each trade or market claim as the claim its counterparty is betting on (backs the counterparty-view
skill). Paper-only: archetypes are textbook heuristics, not market data.

    python counterparty_view.py <items.json|table.csv|text> [--opt spread_bps=10] [--json]
    python counterparty_view.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, median, report, run_cli, sentences, view  # noqa: E402

KINDS = {"items", "table", "text"}
ARCHETYPE = [   # (name keywords, who is on the other side, why they take it)
    (("trend", "momentum", "breakout"), "late sellers, mean-reversion traders and hedgers",
     "they need liquidity now or believe the move is over"),
    (("reversion", "mean", "contrarian", "dip"), "momentum traders and forced sellers (margin calls, rebalancers)",
     "they must trade now - you are paid for supplying liquidity"),
    (("carry", "premium", "short-vol", "theta"), "hedgers buying insurance from you",
     "they fear the crash you are short; you earn until it comes"),
    (("calibration", "prediction", "pm", "bet", "longshot"), "overconfident and entertainment bettors",
     "they pay for hope on long shots and favourites they love"),
    (("value", "fundamental"), "growth chasers and index flows", "they buy the story, not the price"),
    (("arb", "pairs", "spread"), "slower arbitrageurs and constrained holders", "they cannot hold the spread as long"),
]
FLIP = {"buy": "sell", "sell": "buy", "long": "short", "short": "long", "rise": "fall", "fall": "rise", "up": "down",
        "down": "up", "win": "lose", "lose": "win", "never": "at least once", "always": "not always", "will": "will not",
        "wrong": "right", "right": "wrong", "better": "worse", "worse": "better", "bull": "bear", "bear": "bull"}
CLAIM = re.compile(r"\b(buy|sell|long|short|bet|rise|fall|win|lose|never|always|will|wrong|beat|launch|better)\b", re.I)


def items_view(rows, spread_bps):
    key = next((k for k in rows[0] if isinstance(rows[0][k], str)), None)
    score = lambda r: float(r.get("sharpe", 0)) / max(1e-9, float(r.get("drawdown", 1) or 1))
    med = median([score(r) for r in rows])
    f = []
    for r in rows:
        nm = str(r.get(key, "?")) if key else "?"
        hit = next((a for a in ARCHETYPE if any(k in nm.lower() for k in a[0])), None)
        who, why = (hit[1], hit[2]) if hit else ("UNKNOWN", "if you cannot name who pays you, you may be the one paying")
        cost = float(r.get("turnover", 0)) * spread_bps
        informed = score(r) < med
        f.append({"what": f"{nm}: other side = {who}; why: {why}; turnover pays market makers ~{cost:.0f} bps/yr"
                          + ("; weak return/drawdown - the other side may be the informed one" if informed else ""),
                  "item": nm, "counterparty": who, "spread_cost_bps": round(cost, 1), "suspect": informed})
    return f


def text_view(text):
    f = []
    for s in sentences(text):
        if not CLAIM.search(s):
            continue
        opp = re.sub(r"\b(\w+)\b", lambda m: FLIP.get(m.group(1).lower(), m.group(1)), s)
        crowd = "the crowd" if re.search(r"\bcrowd|everyone|they say\b", s, re.I) else "whoever prices the opposite"
        f.append({"what": f"claim: {s} | the other side bets: {opp} | taken by {crowd}, who would if the base rate "
                          f"or the price already says so", "claim": s, "opposite": opp, "counterparty": crowd})
    return f


def apply(subject, kind=None, spread_bps=10, **opts) -> dict:
    kind, value = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"counterparty-view reads {sorted(KINDS)}, not {kind}")
    if kind == "text":
        f = text_view(value)
        summary = f"{len(f)} trade or market claim(s), each restated as the bet the other side is making"
        return view("counterparty-view", kind, f, summary, claims=len(f))
    if not value:
        raise ValueError("no items")
    f = items_view(value, float(spread_bps))
    unknown = [x["item"] for x in f if x["counterparty"] == "UNKNOWN"]
    dear = max(f, key=lambda x: x["spread_cost_bps"])
    summary = (f"{len(f)} position(s): {len(unknown)} with no nameable counterparty {unknown or ''}; "
               f"{dear['item']} pays the most spread (~{dear['spread_cost_bps']:.0f} bps/yr at {spread_bps} bps a turn)")
    return view("counterparty-view", kind, f, summary, unknown=unknown, spread_bps=float(spread_bps),
                suspects=[x["item"] for x in f if x["suspect"]])


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["items"])
    ok["probe items: every strategy gets a named counterparty"] = (
        len(v["findings"]) == 5 and not v["stats"]["unknown"])
    ok["probe items: reversion pays the most spread (turnover 3.1 -> 31 bps)"] = (
        max(v["findings"], key=lambda x: x["spread_cost_bps"])["item"] == "reversion"
        and abs(v["findings"][1]["spread_cost_bps"] - 31.0) < 1e-9)
    ok["probe items: carry's counterparty is a hedger buying insurance"] = "hedgers" in v["findings"][2]["counterparty"]
    mystery = apply([{"name": "secret-sauce", "sharpe": 2.0, "turnover": 1.0, "drawdown": 0.1},
                     {"name": "trend", "sharpe": 1.0, "turnover": 0.2, "drawdown": 0.2}])
    ok["planted unnameable strategy is flagged UNKNOWN"] = mystery["stats"]["unknown"] == ["secret-sauce"]
    t = apply("We buy BTC because it will rise.")
    ok["planted trade claim flips to sell / will not / fall"] = (
        t["findings"][0]["opposite"] == "We sell BTC because it will not fall.")
    pt = apply(PROBES["text"])
    ok["probe text: 'the crowd is always wrong' is taken by the crowd"] = any(
        f["counterparty"] == "the crowd" and "not always right" in f["opposite"] for f in pt["findings"])
    try:
        apply(PROBES["series"])
        ok["planted bad input (a series) is refused"] = False
    except ValueError:
        ok["planted bad input (a series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("counterparty-view", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

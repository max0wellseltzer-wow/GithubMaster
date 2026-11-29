"""smell-test - flag too-good-to-be-true markers in a claim or a results table (backs smell-test).

    python smell_test.py --selftest
    python smell_test.py <file|text|items.json> [--json]
Text: Sharpe/Sortino above 3, win/hit rate or accuracy of 80%+, profit factor above 3, annual return above 100%,
'100%' anything, never lost / no losing month / zero drawdown, guaranteed / risk-free / can't lose, a straight-line
equity curve. Items/table: the same thresholds on columns named like sharpe, win(_rate), hit, accuracy, profit_factor,
return/cagr, and a drawdown of 0 next to a positive return. Each flag names the usual cause (overfitting, look-ahead,
survivorship, missing costs, tiny sample) and carries smell points (3 = almost never real, 2 = rare, 1 = check).
Paper-only: it reads claims, it never trades.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, label_of, load_subject, numeric_columns, report, run_cli, sentences, view  # noqa: E402

NAME = "smell-test"
NUM = r"\s*(?:(?:ratio|was|is|of|=|:|at|~|around|near|above)\s*){0,2}(\d+(?:\.\d+)?)\s*(%)?"
TEXT_RULES = [  # (name, regex, test(value, pct) -> points or 0, cause)
    ("sharpe", r"\b(?:sharpe|sortino)" + NUM, lambda v, p: 3 if v > 3 else 1 if v > 2 else 0, "overfitting or look-ahead; live Sharpe above 2 is rare"),
    ("win rate", r"\b(?:win(?:ning)? rate|hit rate|accuracy|win%)" + NUM, lambda v, p: 3 if v >= 90 else 2 if v >= 80 else 0, "look-ahead or tiny sample"),
    ("win rate", r"(?<![\d.])(\d+(?:\.\d+)?)\s*(%)\s*(?:win(?:ning)?|hit)(?: rate)?\b", lambda v, p: 3 if v >= 90 else 2 if v >= 80 else 0, "look-ahead or tiny sample"),
    ("profit factor", r"\bprofit factor" + NUM, lambda v, p: 2 if v > 3 else 0, "missing costs or survivorship"),
    ("annual return", r"\b(?:annual(?:ized)? return|cagr|per year|a year)" + NUM, lambda v, p: 2 if p and v > 100 else 0, "leverage hidden or survivorship"),
]
PHRASES = [("100 percent", r"\b100\s*%|\b100 percent\b", 2, "a perfect rate means the test could not fail"),
           ("never lost", r"\bnever (?:lost|loses|had a losing)\b|\bno losing (?:trades?|months?|years?)\b", 3, "look-ahead, or the losers were dropped"),
           ("zero drawdown", r"\b(?:zero|no|0%?) drawdowns?\b", 3, "marked-to-model or look-ahead"),
           ("guaranteed", r"\bguarantee[ds]?\b|\brisk[- ]free\b|\bcan(?:'|no)t lose\b|\bsure thing\b", 3, "no trading result is guaranteed"),
           ("straight line", r"\bstraight[- ]line\b|\bsmooth equity\b", 2, "smoothed or stale prices")]
COLS = [(r"sharpe|sortino", lambda v: 3 if v > 3 else 1 if v > 2 else 0, "overfitting or look-ahead"),
        (r"win|hit|accuracy", lambda v: (3 if v >= 0.9 else 2 if v >= 0.8 else 0) if v <= 1 else (3 if v >= 90 else 2 if v >= 80 else 0), "look-ahead or tiny sample"),
        (r"profit_?factor", lambda v: 2 if v > 3 else 0, "missing costs"),
        (r"return|cagr", lambda v: 2 if v > 1.0 and v < 5 or v > 100 else 0, "leverage or survivorship")]


def apply(subject, kind=None, **opts) -> dict:
    k, val = load_subject(subject, kind or (None if isinstance(subject, (list, tuple)) else "text"))
    f = []
    if k in ("items", "table"):
        cols = numeric_columns(val)
        if not cols:
            raise ValueError(f"{NAME} needs numeric columns in items")
        for i, it in enumerate(val):
            for c in cols:
                for pat, test, cause in COLS:
                    if re.search(pat, c, re.I) and test(float(it[c])):
                        f.append({"what": f"[{test(float(it[c]))}] {label_of(it, i)}: {c} = {it[c]:g} - {cause}",
                                  "points": test(float(it[c])), "marker": c, "where": label_of(it, i)})
            dd = next((c for c in cols if "drawdown" in c.lower()), None)
            ret = next((c for c in cols if re.search(r"return|cagr|sharpe", c, re.I)), None)
            if dd and ret and float(it[dd]) == 0 and float(it[ret]) > 0:
                f.append({"what": f"[3] {label_of(it, i)}: zero {dd} with positive {ret} - marked-to-model or look-ahead",
                          "points": 3, "marker": "zero drawdown", "where": label_of(it, i)})
    elif k in ("text", "plan"):
        text = val if k == "text" else ". ".join(val)
        for si, s in enumerate(sentences(text)):
            for name, pat, test, cause in TEXT_RULES:
                for m in re.finditer(pat, s, re.I):
                    pts = test(float(m.group(1)), m.group(2))
                    if pts:
                        f.append({"what": f"[{pts}] {name} {m.group(1)}{m.group(2) or ''} in \"{s[:60]}\" - {cause}",
                                  "points": pts, "marker": name, "where": si})
            for name, pat, pts, cause in PHRASES:
                if re.search(pat, s, re.I):
                    f.append({"what": f"[{pts}] '{name}' in \"{s[:60]}\" - {cause}", "points": pts, "marker": name, "where": si})
    else:
        raise ValueError(f"{NAME} reads claims (text) or a results table, not {k}")
    f.sort(key=lambda d: -d["points"])
    total = sum(d["points"] for d in f)
    verdict = "SMELLS" if total >= 5 else "check it" if total >= 2 else "no smell"
    return view(NAME, k, f, f"{verdict}: {len(f)} too-good markers, {total} smell points", smell_points=total, verdict=verdict)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"], kind="text")
    marks = {d["marker"] for d in p["findings"]}
    ok["probe text: Sharpe 3.4 and 'never lost' both smell"] = {"sharpe", "never lost"} <= marks and p["stats"]["verdict"] == "SMELLS"
    it = apply(PROBES["items"])
    ok["probe items: ordinary Sharpes (<= 1.1) raise no flag"] = it["findings"] == []
    q = apply("Win rate 94% over 30 trades, profit factor 4.2, zero drawdown. It is risk-free.")
    qm = [d["marker"] for d in q["findings"]]
    ok["planted pitch: win rate, profit factor, zero drawdown and guaranteed all flagged"] = {
        "win rate", "profit factor", "zero drawdown", "guaranteed"} <= set(qm)
    t = apply([{"name": "a", "sharpe": 4.1, "drawdown": 0.0}, {"name": "b", "sharpe": 0.7, "drawdown": 0.2}])
    ok["planted table: Sharpe 4.1 with zero drawdown smells, the honest row does not"] = (
        {d["where"] for d in t["findings"]} == {"a"} and t["stats"]["smell_points"] == 6)
    ok["a modest claim does not smell"] = apply("Sharpe 0.6 after costs, 52% hit rate over 400 trades.")["stats"]["verdict"] == "no smell"
    try:
        apply([1.0, 2.0])
        ok["planted bad input (series) is refused"] = False
    except ValueError:
        ok["planted bad input (series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

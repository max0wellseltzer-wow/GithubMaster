"""clv - closing line value of a bet log, paper-only research (backs the closing-line-value skill).

Per bet: CLV = p_close - p_taken, where p_taken = 1 / decimal odds taken (the raw implied probability of the price you
got, vig included) and p_close = the devigged closing probability of the same selection (shin-devig on the full
closing book, or a fair closing probability given directly). Positive CLV = you beat the close. Also reported:
EV at close = odds_taken * p_close - 1 (expected return per unit staked if the close is the truth).
Summary: mean CLV with a bootstrap-ci interval, a sign (hit) test - share of bets with CLV > 0, exact two-sided
binomial p against 0.5 - and a per-market breakdown. Results (won/lost) are NOT needed; CLV needs only prices.

Input CSV columns: market, odds_taken, then EITHER close_book ("2.10;3.40;3.60" decimal odds of every outcome) AND
pick (0-based index of the selection in close_book), OR close_prob (already fair). Optional: method (shin |
multiplicative | power, default shin).

    from clv import bet_clv, summarise
    python clv.py bets.csv [--method shin] [--json]
    python clv.py --selftest
"""
from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True
SK = Path(__file__).resolve().parents[1]
for _d in ("shin-devig", "bootstrap-ci"):
    sys.path.insert(0, str(SK / _d))
from bootstrap import ci  # noqa: E402
from shin_devig import devig, shin_forward  # noqa: E402

METHODS = ("shin", "multiplicative", "power")


def fair_close(close_book, pick: int, method: str = "shin") -> float:
    if method not in METHODS:
        raise ValueError(f"method must be one of {METHODS}")
    if not 0 <= pick < len(close_book):
        raise ValueError(f"pick {pick} outside a {len(close_book)}-outcome book")
    r = devig(close_book)
    if method == "shin":
        if r["shin"]["p"] is None:
            raise ValueError("closing book is not overround; Shin undefined - use --method multiplicative")
        return r["shin"]["p"][pick]
    if method == "power":
        return r["power"]["p"][pick]
    return r["multiplicative"][pick]


def bet_clv(odds_taken: float, close_book=None, pick=None, close_prob=None, method: str = "shin") -> dict:
    odds_taken = float(odds_taken)
    if not odds_taken > 1:
        raise ValueError(f"odds taken must be decimal > 1, got {odds_taken}")
    if close_prob is None:
        if close_book is None or pick is None:
            raise ValueError("need close_book + pick, or close_prob")
        close_prob = fair_close([float(x) for x in close_book], int(pick), method)
    close_prob = float(close_prob)
    if not 0 < close_prob < 1:
        raise ValueError(f"closing probability must be in (0, 1), got {close_prob}")
    p_taken = 1 / odds_taken
    return {"p_taken": p_taken, "p_close": close_prob, "clv": close_prob - p_taken,
            "ev_at_close": odds_taken * close_prob - 1}


def binom_two_sided(k: int, n: int) -> float:
    """Exact two-sided binomial p-value against 0.5 (sum of outcomes no likelier than k)."""
    if n == 0:
        return 1.0
    pmf = [math.comb(n, i) / 2 ** n for i in range(n + 1)]
    return min(1.0, sum(q for q in pmf if q <= pmf[k] * (1 + 1e-12)))


def summarise(rows: list, n_boot: int = 2000, seed: int = 0) -> dict:
    if len(rows) < 2:
        raise ValueError("need at least 2 bets")
    clvs = [r["clv"] for r in rows]
    c = ci(clvs, n_boot=n_boot, seed=seed)
    wins = sum(1 for x in clvs if x > 0)
    ties = sum(1 for x in clvs if x == 0)
    n_eff = len(clvs) - ties
    markets = {}
    for r in rows:
        markets.setdefault(r.get("market", "?"), []).append(r)
    per = {}
    for m, rs in sorted(markets.items()):
        xs = [r["clv"] for r in rs]
        per[m] = {"n": len(xs), "mean_clv": sum(xs) / len(xs), "beat_close": sum(1 for x in xs if x > 0) / len(xs),
                  "mean_ev_at_close": sum(r["ev_at_close"] for r in rs) / len(rs)}
    return {"n": len(clvs), "mean_clv": c["estimate"], "ci_low": c["low"], "ci_high": c["high"],
            "beat_close": wins / len(clvs), "sign_test_p": binom_two_sided(wins, n_eff),
            "mean_ev_at_close": sum(r["ev_at_close"] for r in rows) / len(rows), "per_market": per,
            "verdict": ("beats the close" if c["low"] > 0 else "loses to the close" if c["high"] < 0
                        else "indistinguishable from the close"), "note": "paper-only research"}


def load_csv(path, method: str = "shin") -> list:
    out = []
    with open(path, newline="", encoding="utf-8") as f:
        for i, row in enumerate(csv.DictReader(f), 2):
            try:
                book = [x for x in (row.get("close_book") or "").split(";") if x.strip()]
                r = bet_clv(row["odds_taken"], close_book=book or None, pick=row.get("pick") or None,
                            close_prob=row.get("close_prob") or None, method=row.get("method") or method)
            except (ValueError, KeyError) as e:
                raise ValueError(f"line {i}: {e}") from None
            r["market"] = row.get("market", "?")
            out.append(r)
    return out


def render(s: dict) -> str:
    lines = [f"bets {s['n']}  mean CLV {s['mean_clv']*100:+.2f} pp  95% CI [{s['ci_low']*100:+.2f}, "
             f"{s['ci_high']*100:+.2f}]  -> {s['verdict']}",
             f"beat the close {s['beat_close']*100:.1f}%  sign-test p {s['sign_test_p']:.4f}  "
             f"mean EV at close {s['mean_ev_at_close']*100:+.2f}%  ({s['note']})",
             f"{'market':<16} {'n':>4} {'meanCLV pp':>11} {'beat%':>6} {'EV%':>7}"]
    for m, d in s["per_market"].items():
        lines.append(f"{m[:16]:<16} {d['n']:4d} {d['mean_clv']*100:+11.2f} {d['beat_close']*100:6.1f} "
                     f"{d['mean_ev_at_close']*100:+7.2f}")
    return "\n".join(lines)


def synthetic_log(n: int, edge: float, rng) -> list:
    """Labelled SYNTHETIC bets: a 2-way market with a fair close p quoted by a Shin bookmaker (z = 0.02); the
    bettor's price is (1/p) shaded by `edge` in probability points plus noise. Returns CSV-like dicts."""
    rows = []
    for i in range(n):
        p = rng.uniform(0.25, 0.75)
        close_book = [1 / x for x in shin_forward([p, 1 - p], 0.02)]   # a Shin bookmaker's quote of fair p
        taken_p = min(0.95, max(0.05, p - edge + rng.gauss(0, 0.02)))
        rows.append({"market": ["soccer", "nba", "tennis"][i % 3], "odds_taken": 1 / taken_p,
                     "close_book": close_book, "pick": 0})
    return rows


def _selftest() -> bool:
    import random
    import shutil
    import tempfile
    rng = random.Random("closing-line-value/selftest")
    ok = {}
    b = bet_clv(2.0, close_prob=0.55)
    ok["planted bet - took 2.00, fair close 55% -> CLV +5.0 pp, EV at close +10%"] = (
        abs(b["clv"] - 0.05) < 1e-12 and abs(b["ev_at_close"] - 0.10) < 1e-12)
    sym = bet_clv(2.10, close_book=[1.91, 1.91], pick=0)
    ok["symmetric closing book devigs to 50% under shin -> CLV = 0.5 - 1/2.10"] = abs(sym["clv"] - (0.5 - 1 / 2.1)) < 1e-9
    pos = summarise([{**bet_clv(r["odds_taken"], r["close_book"], r["pick"]), "market": r["market"]}
                     for r in synthetic_log(300, 0.03, rng)], n_boot=600)
    ok[f"planted +3 pp edge on 300 bets: CI excludes 0 and covers 3 pp ({pos['ci_low']*100:.2f}..{pos['ci_high']*100:.2f})"] = (
        pos["ci_low"] > 0 and pos["ci_low"] < 0.03 < pos["ci_high"] and pos["verdict"] == "beats the close")
    cover = sig = 0
    for _ in range(20):
        null = summarise([{**bet_clv(r["odds_taken"], r["close_book"], r["pick"]), "market": r["market"]}
                          for r in synthetic_log(100, 0.0, rng)], n_boot=300)
        cover += null["ci_low"] < 0 < null["ci_high"]
        sig += null["sign_test_p"] < 0.05
    ok[f"20 no-edge logs: CI covers 0 in {cover}/20 (>= 16) and sign test fires in {sig}/20 (<= 3)"] = (
        cover >= 16 and sig <= 3)
    ok["per-market breakdown has the three markets and counts add to n"] = (
        set(pos["per_market"]) == {"soccer", "nba", "tennis"} and sum(d["n"] for d in pos["per_market"].values()) == 300)
    ok["exact binomial: 9 of 10 -> p = 0.02148"] = abs(binom_two_sided(9, 10) - 0.021484375) < 1e-9
    tmp = Path(tempfile.mkdtemp(prefix="clv_"))
    try:
        good = tmp / "bets.csv"
        good.write_text("market,odds_taken,close_book,pick,close_prob\nnba,2.0,,,0.55\nnba,1.8,1.91;1.91,0,\n",
                        encoding="utf-8")
        ok["CSV with both input forms loads"] = len(load_csv(good)) == 2
        bad = tmp / "bad.csv"
        bad.write_text("market,odds_taken,close_book,pick\nnba,0.8,1.91;1.91,0\n", encoding="utf-8")
        try:
            load_csv(bad)
            ok["planted bad row (odds taken 0.8) refused with its line number"] = False
        except ValueError as e:
            ok["planted bad row (odds taken 0.8) refused with its line number"] = "line 2" in str(e)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if argv[0] == "--demo":
        import random
        rows = synthetic_log(200, 0.01, random.Random("closing-line-value/demo"))
        s = summarise([{**bet_clv(r["odds_taken"], r["close_book"], r["pick"]), "market": r["market"]} for r in rows])
        print("SYNTHETIC DEMO (no real bet log exists) - 200 bets, planted +1 pp edge")
        print(render(s))
        return 0
    method = argv[argv.index("--method") + 1] if "--method" in argv else "shin"
    try:
        s = summarise(load_csv(argv[0], method))
    except ValueError as e:
        print(f"refused: {e}")
        return 2
    print(json.dumps(s, indent=1) if "--json" in argv else render(s))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

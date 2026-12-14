"""forecastGHM.py: record a guess before a bench run, score it against the rows later. No session, no tokens.

    python -B workshop/bench/forecastGHM.py bet WHO ARM SHEET P_RIGHT COST_USD [--model M] [--runs N]
                       WHO is the predictor (a session id, a person, a model); P_RIGHT 0-1 is the chance ONE run is RIGHT;
                       COST_USD is the guessed mean cost of a run; SHEET is a word of the exam's sheet name
    python -B workshop/bench/forecastGHM.py score          every bet that has N runs after it, graded; then per predictor
    python -B workshop/bench/forecastGHM.py --selftest

Reads: workshop/bench/usage.txt (armsGHM.load, armsGHM.whole_sessions), forecasts.txt. Writes: forecasts.txt, one JSON
line a bet (append only; never edit). Settled by the first N (default 3) whole sessions of that arm (and model, if given)
on a sheet holding SHEET whose `t` is after the bet's. Fewer than N: the bet is open and scores nothing.
Brier = mean of (P - outcome)^2 over those runs, outcome 1 for RIGHT, 0 else (0 is perfect; always saying 0.5 scores 0.25).
Cost error = guess / measured mean cost (1.00 is exact). Per predictor: bets settled, mean Brier, mean |log2 cost error|,
and a calibration line (mean P said vs share RIGHT) for P below 0.5 and from 0.5 up, which says over- or underconfidence.
soupGHM.calibrate grades the soup's cost-ratio guesses for a preset; this grades anyone's guess of RIGHT and cost for any arm.
It judges guessers, never arms; a few bets say little, and the field of runs is the bench's, not a random draw.
"""
import argparse
import json
import math
import statistics
import sys
import tempfile
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import armsGHM

BETS = Path(__file__).resolve().parent / "forecasts.txt"


def forecast_read(path: Path) -> list[dict]:
    if not Path(path).exists():
        return []
    out = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def forecast_bet(path: Path, who: str, arm: str, sheet: str, p: float, cost: float, model: str = "", runs: int = 3,
                 now: str = "") -> dict:
    if not 0.0 <= p <= 1.0:
        raise ValueError("P_RIGHT must be between 0 and 1")
    if cost <= 0 or runs < 1:
        raise ValueError("COST_USD must be above 0 and runs at least 1")
    bet = {"t": now or datetime.now().strftime("%Y-%m-%dT%H:%M:%S"), "who": who, "arm": arm, "sheet": sheet,
           "model": model, "p": p, "cost": cost, "runs": runs}
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(bet) + "\n")
    return bet


def forecast_settle(bet: dict, sessions: list[dict]) -> dict | None:
    """The bet graded on its first `runs` sessions after it, or None while there are fewer."""
    mine = sorted((r for r in sessions if r.get("arm") == bet["arm"] and bet["sheet"] in str(r.get("sheet"))
                   and (not bet["model"] or r.get("model") == bet["model"]) and str(r.get("t")) > bet["t"]
                   and r.get("verdict")), key=lambda r: str(r["t"]))[:bet["runs"]]
    if len(mine) < bet["runs"]:
        return None
    outs = [1.0 if r["verdict"] == "RIGHT" else 0.0 for r in mine]
    cost = statistics.fmean(armsGHM.cost(r) for r in mine)
    return {"brier": statistics.fmean((bet["p"] - o) ** 2 for o in outs), "right": sum(outs) / len(outs),
            "cost_x": bet["cost"] / cost if cost > 0 else None}


def forecast_score(bets: list[dict], rows: list[dict]) -> list[str]:
    sessions = armsGHM.whole_sessions(rows)
    done, lines = {}, []
    for b in bets:
        s = forecast_settle(b, sessions)
        if s is None:
            lines.append(f"open     {b['who']:12} {b['arm']:14} {b['sheet']:14} P {b['p']:.2f} ${b['cost']:.3f}")
            continue
        done.setdefault(b["who"], []).append((b, s))
        lines.append(f"settled  {b['who']:12} {b['arm']:14} {b['sheet']:14} P {b['p']:.2f} right {s['right']:.2f} "
                     f"brier {s['brier']:.3f} cost x{s['cost_x'] or 0:.2f}")
    for who, got in sorted(done.items()):
        errs = [abs(math.log2(s["cost_x"])) for _, s in got if s["cost_x"]]
        low = [(b["p"], s["right"]) for b, s in got if b["p"] < 0.5]
        high = [(b["p"], s["right"]) for b, s in got if b["p"] >= 0.5]
        cal = "; ".join(f"{name} said {statistics.fmean(p for p, _ in g):.2f} got {statistics.fmean(r for _, r in g):.2f}"
                        for name, g in (("P<0.5", low), ("P>=0.5", high)) if g)
        lines.append(f"{who}: {len(got)} settled, brier {statistics.fmean(s['brier'] for _, s in got):.3f}, "
                     f"cost off by x{2 ** statistics.fmean(errs) if errs else 0:.2f} (geometric); {cal}")
    return lines


def selftest() -> int:
    def row(i, ok=True, cost=0.10, arm="a", t=None):
        return {"arm": arm, "model": "m", "sheet": "x-exam.toml 1", "q": f"q{i}", "verdict": "RIGHT" if ok else "WRONG",
                "cost_list_usd": cost, "t": t or f"2026-02-01T00:{i:02d}:00"}
    rows = [row(0, t="2025-12-31T00:00:00"), row(1, True), row(2, False), row(3, True), row(4, True)]
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "f.txt"
        forecast_bet(p, "sure", "a", "x-exam", 1.0, 0.20, now="2026-01-01T00:00:00")
        forecast_bet(p, "shy", "a", "x-exam", 0.5, 0.05, now="2026-01-01T00:00:00")
        forecast_bet(p, "late", "a", "x-exam", 0.9, 0.10, now="2026-03-01T00:00:00")
        forecast_bet(p, "other", "b", "x-exam", 0.9, 0.10, now="2026-01-01T00:00:00")
        try:
            forecast_bet(p, "bad", "a", "x", 1.5, 0.1)
            bad = False
        except ValueError:
            bad = True
        bets = forecast_read(p)
        text = "\n".join(forecast_score(bets, rows))
        sure = forecast_settle(bets[0], armsGHM.whole_sessions(rows))
    ok = [("bet refused out of range", bad and len(bets) == 4),
          ("the row before the bet does not count", sure["right"] == 2 / 3),
          ("brier of a sure bet = share wrong", abs(sure["brier"] - 1 / 3) < 1e-9),
          ("cost ratio is guess over measured", abs(sure["cost_x"] - 2.0) < 1e-9),
          ("a later bet and another arm stay open", text.count("open ") == 2),
          ("per predictor line", "sure: 1 settled, brier 0.333" in text and "shy: 1 settled, brier 0.250" in text),
          ("calibration says the P it said", "P>=0.5 said 1.00 got 0.67" in text)]
    for name, good in ok:
        print(("ok   " if good else "FAIL ") + name)
    return 0 if all(g for _, g in ok) else 1


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="forecast market over bench rows")
    ap.add_argument("cmd", nargs="?", choices=["bet", "score"])
    ap.add_argument("rest", nargs="*")
    ap.add_argument("--model", default="")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if a.cmd == "bet" and len(a.rest) == 5:
        who, arm, sheet, p, cost = a.rest
        print(json.dumps(forecast_bet(BETS, who, arm, sheet, float(p), float(cost), a.model, a.runs)))
        return 0
    if a.cmd == "score":
        print("\n".join(forecast_score(forecast_read(BETS), armsGHM.load()) or ["no bets yet"]))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

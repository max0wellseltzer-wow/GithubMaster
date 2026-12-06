"""What will this task cost, from its levers? A fitted forecast, and how far each one missed.

    python forecast.py add TURNS START_TOKENS USD [TASK]     one finished task's levers and cost
    python forecast.py forecast TURNS START_TOKENS           the estimate, from a least-squares fit of the rows
    python forecast.py miss TASK FORECAST_USD ACTUAL_USD     records the miss as a finding, as it is
    python forecast.py --selftest

Model: usd = a*turns + b*turns*start_tokens (each turn pays a fixed part and re-reads the start). Rows and misses are
JSON lines in config/forecast.jsonl (--file to change). A fit needs 3 rows. A miss is stored with its signed percent
and never clipped, averaged or dropped. Core only: the brain repo's simulator is not here; this is the two-lever
model fitted on this repo's own rows. Standard library only.
"""

import json
import sys
import tempfile
from pathlib import Path


def fit(rows: list):
    """(a, b) by least squares on x1=turns, x2=turns*start; None when fewer than 3 rows or the levers do not vary."""
    pts = [(r["turns"], r["turns"] * r["start"], r["usd"]) for r in rows if "usd" in r]
    if len(pts) < 3:
        return None
    s11 = sum(x * x for x, _, _ in pts)
    s12 = sum(x * y for x, y, _ in pts)
    s22 = sum(y * y for _, y, _ in pts)
    t1, t2 = sum(x * z for x, _, z in pts), sum(y * z for _, y, z in pts)
    det = s11 * s22 - s12 * s12
    if abs(det) < 1e-9 * max(s11 * s22, 1e-30):
        return None
    return (t1 * s22 - t2 * s12) / det, (t2 * s11 - t1 * s12) / det


def estimate(rows: list, turns: float, start: float):
    ab = fit(rows)
    return None if ab is None else ab[0] * turns + ab[1] * turns * start


def load(path: Path) -> list:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()] if path.is_file() else []


def append(path: Path, row: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as out:
        out.write(json.dumps(row) + "\n")


def selftest() -> int:
    rows = [{"turns": t, "start": s, "usd": 0.01 * t + 2e-6 * t * s} for t, s in ((5, 10000), (10, 20000), (20, 5000), (8, 40000))]
    bad = []
    got = estimate(rows, 12, 15000)
    bad += [f"forecast {got} is not the model's 0.12+0.36"] * (got is None or abs(got - 0.48) > 1e-6)
    bad += ["fit from two rows should be refused"] * (estimate(rows[:2], 12, 15000) is not None)
    bad += ["fit from rows that do not vary should be refused"] * (estimate([{"turns": 5, "start": 100, "usd": 1}] * 4, 5, 100) is not None)
    path = Path(tempfile.mkdtemp(prefix="forecast-")) / "f.jsonl"
    for fc, ac in ((1.0, 2.0), (1.0, 0.4)):
        append(path, {"miss": "t", "forecast": fc, "actual": ac, "percent": round(100 * (ac - fc) / fc, 1)})
    pct = [r["percent"] for r in load(path)]
    bad += ["misses were smoothed or lost"] * (pct != [100.0, -60.0])
    bad += ["silent case: no file gave rows"] * bool(load(path.parent / "none.jsonl"))
    for item in bad:
        print("  " + item)
    print("budget.forecast FAILED" if bad else "budget.forecast OK")
    return 1 if bad else 0


def main(argv: list) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    path = Path(argv[argv.index("--file") + 1] if "--file" in argv else "config/forecast.jsonl")
    a = [x for x in argv if x not in ("--file", str(path))]
    try:
        if a[0] == "add":
            append(path, {"turns": float(a[1]), "start": float(a[2]), "usd": float(a[3]), "task": a[4] if len(a) > 4 else ""})
            print("row added")
        elif a[0] == "forecast":
            got = estimate(load(path), float(a[1]), float(a[2]))
            print("REFUSED: need 3 rows that vary in turns and start (add them first)" if got is None else f"forecast ${got:.4f}")
            return 1 if got is None else 0
        elif a[0] == "miss":
            fc, ac = float(a[2]), float(a[3])
            pct = round(100 * (ac - fc) / fc, 1) if fc else 0.0
            append(path, {"miss": a[1], "forecast": fc, "actual": ac, "percent": pct})
            print(f"MISS {pct:+.1f}% on {a[1]} (forecast {fc:g}, actual {ac:g}), recorded")
        else:
            raise IndexError
    except (IndexError, ValueError):
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

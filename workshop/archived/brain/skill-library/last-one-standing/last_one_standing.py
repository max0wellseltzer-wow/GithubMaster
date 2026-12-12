"""last_one_standing - eliminate items one round at a time by their weakest standardized criterion and report the
survival order and the criterion that knocked out each (backs the last-one-standing skill). OBLITERATE lens.

Each round re-standardizes the survivors (z-scores per criterion; criteria named like drawdown, turnover, cost, fee,
vol, risk, loss, lag, error, latency count lower-is-better, or pass --opt minimize=a,b). An item's weakness is its
lowest z; the item with the lowest weakness goes. Compare the winner with the plain mean-z winner.

    python last_one_standing.py --selftest
    python last_one_standing.py <items.json|table.csv> [--opt minimize=drawdown,turnover] [--json]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, mean, report, run_cli, view, zscores  # noqa: E402

NAME = "last-one-standing"
KINDS = {"items", "table"}
LOWER = re.compile(r"drawdown|turnover|cost|fee|vol|risk|loss|lag|error|latency|dd$", re.I)


def _num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def apply(subject, kind=None, minimize=None, **opts) -> dict:
    kd, rows = load_subject(subject, kind)
    if kd not in KINDS or len(rows) < 2:
        raise ValueError(f"last-one-standing needs at least 2 items, not {kd}")
    crit = [c for c in rows[0] if all(_num(r.get(c)) for r in rows)]
    if not crit:
        raise ValueError("no numeric criterion")
    label = next((c for c in rows[0] if c not in crit), None)
    names = [str(r[label]) if label else f"row{i}" for i, r in enumerate(rows)]
    low = set(str(minimize).split(",")) if minimize else {c for c in crit if LOWER.search(c)}
    sign = {c: (-1.0 if c in low else 1.0) for c in crit}

    def standing(alive):
        z = {c: zscores([sign[c] * rows[i][c] for i in alive]) for c in crit}
        return {i: {c: z[c][k] for c in crit} for k, i in enumerate(alive)}
    first = standing(list(range(len(rows))))
    mean_winner = names[max(first, key=lambda i: (mean(first[i].values()), -i))]
    alive, f, order = list(range(len(rows))), [], []
    rnd = 0
    while len(alive) > 1:
        rnd += 1
        st = standing(alive)
        weak = {i: min(st[i].items(), key=lambda kv: kv[1]) for i in alive}
        out = min(alive, key=lambda i: (weak[i][1], mean(st[i].values()), names[i]))
        c, z = weak[out]
        f.append({"what": f"round {rnd}: {names[out]} out - weakest on {c} (z {z:+.2f}, value {rows[out][c]:g})",
                  "item": names[out], "killer": c})
        order.append(names[out])
        alive.remove(out)
    winner = names[alive[0]]
    order.append(winner)
    f.append({"what": f"last one standing: {winner}" + ("" if winner == mean_winner else
              f"; the mean-z leader {mean_winner} fell because of one weak criterion")})
    return view(NAME, kd, f, f"{winner} survives {len(rows) - 1} elimination rounds on {len(crit)} criteria "
                f"(mean-z leader {mean_winner})", winner=winner, mean_winner=mean_winner,
                survival_order=order[::-1], lower_better=sorted(low))


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["items"])
    ok["probe items: drawdown and turnover are lower-better"] = p["stats"]["lower_better"] == ["drawdown", "turnover"]
    ok["probe items: survival order lists all five, winner first"] = (
        len(p["stats"]["survival_order"]) == 5 and p["stats"]["survival_order"][0] == p["stats"]["winner"])
    ok["probe items: reversion (turnover 3.1) is out in round 1"] = p["findings"][0]["item"] == "reversion"
    plant = [{"name": "spiky", "sharpe": 2.5, "hit": 0.9, "drawdown": 0.60},
             {"name": "steady", "sharpe": 1.2, "hit": 0.6, "drawdown": 0.10},
             {"name": "meh", "sharpe": 0.8, "hit": 0.5, "drawdown": 0.15},
             {"name": "steady2", "sharpe": 1.1, "hit": 0.55, "drawdown": 0.12}]
    q = apply(plant)
    ok["planted: spiky leads on mean z but is knocked out first by drawdown"] = (
        q["stats"]["mean_winner"] == "spiky" and q["findings"][0]["item"] == "spiky" and q["findings"][0]["killer"] == "drawdown")
    ok["planted: a balanced item wins"] = q["stats"]["winner"] in ("steady", "steady2")
    ok["minimize option overrides the name rule"] = apply(plant, minimize="hit")["stats"]["lower_better"] == ["hit"]
    try:
        apply([{"name": "only"}])
        ok["planted bad input (one item, no criterion) is refused"] = False
    except ValueError:
        ok["planted bad input (one item, no criterion) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

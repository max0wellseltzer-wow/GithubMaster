"""role_rotation - cycle each actor through each role in Latin-square rotations and list the actor-role pairs that
break, the most robust rotation and the irreplaceable actors (backs the role-rotation skill). PLURAL lens.

Actors are rows, roles are numeric columns (or --opt roles=a,b). Fitness is the actor's z-score in that column
(columns named like drawdown, turnover, cost, risk, loss, lag, error count lower-is-better). A pair BREAKS when the
z-score is below --opt floor (default -0.5). Rotation r gives actor i role (i + r) mod m.

    python role_rotation.py --selftest
    python role_rotation.py <items.json|table.csv> [--opt roles=sharpe,drawdown --opt floor=-0.5] [--json]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, report, run_cli, view, zscores  # noqa: E402

NAME = "role-rotation"
KINDS = {"items", "table"}
LOWER = re.compile(r"drawdown|turnover|cost|fee|vol|risk|loss|lag|error|latency", re.I)


def _num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def apply(subject, kind=None, roles=None, floor=-0.5, **opts) -> dict:
    kd, rows = load_subject(subject, kind)
    if kd not in KINDS or len(rows) < 2:
        raise ValueError(f"role-rotation needs at least 2 actors (items or table rows), not {kd}")
    numeric = [c for c in rows[0] if all(_num(r.get(c)) for r in rows)]
    roles = [x.strip() for x in str(roles).split(",")] if roles else numeric
    bad = [r for r in roles if r not in numeric]
    if not roles or bad:
        raise ValueError(f"roles must be numeric columns; not numeric or missing: {bad or 'none given'}")
    label = next((c for c in rows[0] if c not in numeric), None)
    actors = [str(r[label]) if label else f"row{i}" for i, r in enumerate(rows)]
    floor = float(floor)
    fit = {c: zscores([(-1 if LOWER.search(c) else 1) * r[c] for r in rows]) for c in roles}
    n, m = len(actors), len(roles)
    breaks = {(a, c) for i, a in enumerate(actors) for c in roles if fit[c][i] < floor}
    f, rot = [], []
    for r in range(max(n, m)):
        assign = [(actors[i], roles[(i + r) % m]) for i in range(n)]
        nb = sum(p in breaks for p in assign)
        worst = min(fit[c][actors.index(a)] for a, c in assign)
        rot.append((nb, -worst, r, assign))
    rot.sort()
    nb, negw, r, assign = rot[0]
    f.append({"what": f"most robust rotation r={r}: {nb} breaks, weakest fit z {-negw:+.2f} ("
                      + ", ".join(f"{a}->{c}" for a, c in assign) + ")", "rotation": r})
    for a, c in sorted(breaks, key=lambda p: (actors.index(p[0]), roles.index(p[1]))):
        f.append({"what": f"breaks: {a} as {c} (z {fit[c][actors.index(a)]:+.2f})", "pair": [a, c]})
    sole = {}
    for c in roles:
        cover = [a for a in actors if (a, c) not in breaks]
        if len(cover) == 1:
            sole[c] = cover[0]
            f.append({"what": f"irreplaceable: only {cover[0]} can hold {c}"})
        elif not cover:
            f.append({"what": f"uncovered role: nobody holds {c} above the floor"})
    for a in actors:
        if all((a, c) in breaks for c in roles):
            f.append({"what": f"no safe role for {a}: it breaks in every role"})
    return view(NAME, kd, f, f"{len(breaks)} of {n * m} actor-role pairs break; best rotation r={r} has {nb} breaks; "
                f"{len(sole)} roles hang on one actor", breaks=len(breaks), best_rotation=r, best_breaks=nb,
                sole=sole, roles=roles)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["items"])
    ok["probe items: 5 actors x 3 roles = 15 pairs considered"] = len(p["stats"]["roles"]) == 3
    ok["probe items: reversion breaks as turnover (3.1, lower-better)"] = any(
        x.get("pair") == ["reversion", "turnover"] for x in p["findings"])
    plant = [{"name": "A", "speed": 10.0, "care": 5.0, "reach": 5.0},
             {"name": "B", "speed": 1.0, "care": 6.0, "reach": 5.5},
             {"name": "C", "speed": 1.2, "care": 5.5, "reach": 6.0}]
    q = apply(plant)
    ok["planted: only A can hold speed"] = q["stats"]["sole"].get("speed") == "A"
    ok["planted: B as speed breaks"] = any(x.get("pair") == ["B", "speed"] for x in q["findings"])
    ok["planted: the best rotation puts A on speed with 0 breaks"] = q["stats"]["best_breaks"] == 0 and (
        "A->speed" in q["findings"][0]["what"])
    ok["a higher floor creates more breaks"] = apply(plant, floor=0.5)["stats"]["breaks"] > q["stats"]["breaks"]
    try:
        apply(plant, roles="name")
        ok["planted bad input (non-numeric role) is refused"] = False
    except ValueError:
        ok["planted bad input (non-numeric role) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

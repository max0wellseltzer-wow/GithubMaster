"""ladder - put many strategies/models on one rating scale from head-to-head results (Bradley-Terry, Elo units).

Input either
  wide CSV  rows = periods, columns = players (strategy returns, model scores...); in every period each pair plays
            one game: the higher value wins (--lower-better flips it), equal values are a draw (half a win each)
  games CSV columns winner,loser[,draw]  (one row per game; draw=1 gives half a win each)
Bradley-Terry: P(i beats j) = s_i / (s_i + s_j), fitted by maximum likelihood with Hunter's MM iteration.
--prior adds that many virtual draws between every pair (default 0.5) so an unbeaten player stays finite.
Ratings are 400*log10(s) centred at 0 (Elo scale: +200 = wins 76% of games against 0). With wide input, a
period-block bootstrap gives 90% rating intervals; players whose intervals overlap are not separated.

    python ladder.py returns.csv [--drop-cols date] [--lower-better] [--boot 200 --block 5]
    python ladder.py games.csv --games
    python ladder.py --selftest
"""
from __future__ import annotations

import argparse
import csv
import itertools
import math
import random
import sys


def fit(names: list, wins: dict, games: dict, prior: float = 0.5, iters: int = 5000, tol: float = 1e-12) -> dict:
    """wins[i] = total wins of i (draws count 1/2); games[(i,j)] = games between i<j (sorted pair)."""
    W = {i: wins.get(i, 0.0) + prior * (len(names) - 1) / 2 * 1.0 for i in names}
    N = {}
    for i, j in itertools.combinations(names, 2):
        N[(i, j)] = N[(j, i)] = games.get((i, j), 0.0) + games.get((j, i), 0.0) + prior
    s = {i: 1.0 for i in names}
    for _ in range(iters):
        new = {}
        for i in names:
            den = sum(N[(i, j)] / (s[i] + s[j]) for j in names if j != i and N[(i, j)] > 0)
            if W[i] <= 0 or den <= 0:
                raise ValueError(f"{i} has no wins (or no games): its strength is not identified - use --prior > 0")
            new[i] = W[i] / den
        g = math.exp(sum(math.log(v) for v in new.values()) / len(new))
        new = {i: v / g for i, v in new.items()}
        delta = max(abs(math.log(new[i]) - math.log(s[i])) for i in names)
        s = new
        if delta < tol:
            break
    return {i: 400 * math.log10(s[i]) for i in names}


def tally_wide(table: dict, rows: list, lower_better: bool = False) -> tuple:
    names = list(table)
    wins, games = {i: 0.0 for i in names}, {}
    for t in rows:
        for i, j in itertools.combinations(names, 2):
            a, b = table[i][t], table[j][t]
            if lower_better:
                a, b = -a, -b
            games[(i, j)] = games.get((i, j), 0.0) + 1
            if a > b:
                wins[i] += 1
            elif b > a:
                wins[j] += 1
            else:
                wins[i] += 0.5
                wins[j] += 0.5
    return wins, games


def win_prob(ri: float, rj: float) -> float:
    return 1 / (1 + 10 ** ((rj - ri) / 400))


def ladder_wide(table: dict, lower_better=False, prior=0.5, boot=200, block=5, seed=1) -> dict:
    names = list(table)
    T = len(next(iter(table.values())))
    w, g = tally_wide(table, range(T), lower_better)
    rating = fit(names, w, g, prior)
    rng = random.Random(seed)
    samples = {i: [] for i in names}
    for _ in range(boot):
        idx = []
        while len(idx) < T:
            s0 = rng.randrange(T)
            idx.extend((s0 + k) % T for k in range(block))
        w, g = tally_wide(table, idx[:T], lower_better)
        r = fit(names, w, g, prior, iters=2000, tol=1e-9)
        for i in names:
            samples[i].append(r[i])
    ci = {}
    for i in names:
        xs = sorted(samples[i])
        ci[i] = (xs[int(0.05 * (len(xs) - 1))], xs[int(0.95 * (len(xs) - 1))]) if xs else (float("nan"),) * 2
    return {"rating": rating, "ci": ci, "periods": T}


def render(res: dict) -> str:
    r, ci = res["rating"], res.get("ci", {})
    order = sorted(r, key=lambda i: -r[i])
    top = order[0]
    out = [f"{'player':<18} {'rating':>8} {'90% interval':>20} {'P(beats #1)':>12}"]
    for i in order:
        c = ci.get(i)
        cs = f"[{c[0]:+.0f}, {c[1]:+.0f}]" if c else ""
        out.append(f"{i:<18} {r[i]:>+8.1f} {cs:>20} {win_prob(r[i], r[top]):>12.3f}")
    if ci:
        tied = [i for i in order[1:] if ci[i][1] >= ci[top][0]]
        out.append(f"not separated from #1 ({top}): {', '.join(tied) if tied else 'none'}")
    return "\n".join(out)


def _selftest() -> int:
    ok = []

    def ck(c, what):
        ok.append(bool(c))
        print(("PASS " if c else "FAIL ") + what)

    r = fit(["A", "B"], {"A": 3, "B": 1}, {("A", "B"): 4}, prior=0)
    ck(abs((r["A"] - r["B"]) - 400 * math.log10(3)) < 1e-6, "A wins 3 of 4 -> strength ratio exactly 3 (MLE)")
    ck(abs(win_prob(200, 0) - 0.7597) < 1e-4, "Elo +200 wins 76% (win probability formula)")
    try:
        fit(["A", "B"], {"A": 4, "B": 0}, {("A", "B"): 4}, prior=0)
        ck(False, "an unbeaten player with no prior is refused (MLE does not exist)")
    except ValueError:
        ck(True, "an unbeaten player with no prior is refused (MLE does not exist)")
    r = fit(["A", "B"], {"A": 4, "B": 0}, {("A", "B"): 4}, prior=0.5)
    ck(math.isfinite(r["A"]) and r["A"] > r["B"], "with a prior the unbeaten player gets a finite, higher rating")
    true = {"p0": 0.0, "p1": 100.0, "p2": 200.0, "p3": 400.0}
    rng = random.Random(4)
    wins, games = {k: 0.0 for k in true}, {}
    for i, j in itertools.combinations(true, 2):
        for _ in range(400):
            games[(i, j)] = games.get((i, j), 0) + 1
            if rng.random() < win_prob(true[i], true[j]):
                wins[i] += 1
            else:
                wins[j] += 1
    r = fit(list(true), wins, games, prior=0.5)
    gaps = [(r[b] - r[a]) - (true[b] - true[a]) for a, b in [("p0", "p1"), ("p1", "p2"), ("p2", "p3")]]
    ck(all(abs(x) < 35 for x in gaps), f"planted Elo gaps 100/100/200 recovered within 35 points: {[round(x) for x in gaps]}")
    rng = random.Random(9)
    tbl = {"strong": [], "twin": [], "weak": []}
    for _ in range(150):
        mkt = rng.gauss(0, 1)
        tbl["strong"].append(mkt + 0.3 + rng.gauss(0, 1))
        tbl["twin"].append(mkt + 0.3 + rng.gauss(0, 1))
        tbl["weak"].append(mkt - 0.3 + rng.gauss(0, 1))
    res = ladder_wide(tbl, boot=60, block=5)
    rr, ci = res["rating"], res["ci"]
    ck(rr["weak"] < min(rr["strong"], rr["twin"]) and ci["weak"][1] < min(ci["strong"][0], ci["twin"][0]),
       "returns table: the weak strategy ranks last and its interval sits below both strong ones")
    ck(ci["twin"][1] >= ci["strong"][0] and ci["strong"][1] >= ci["twin"][0], "equal strategies' intervals overlap")
    lb = ladder_wide({k: [-v for v in vals] for k, vals in tbl.items()}, lower_better=True, boot=0)["rating"]
    ck(all(abs(lb[k] - rr[k]) < 1e-6 for k in rr), "--lower-better on negated values gives the same ladder")
    print(f"{sum(ok)}/{len(ok)} passed")
    return 0 if all(ok) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("csv", nargs="?")
    ap.add_argument("--games", action="store_true")
    ap.add_argument("--drop-cols", default="")
    ap.add_argument("--lower-better", action="store_true")
    ap.add_argument("--prior", type=float, default=0.5)
    ap.add_argument("--boot", type=int, default=200)
    ap.add_argument("--block", type=int, default=5)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return _selftest()
    if not a.csv:
        ap.error("give a CSV or --selftest")
    with open(a.csv, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if a.games:
        wins, games, names = {}, {}, []
        for r in rows:
            w, l = r["winner"], r["loser"]
            for p in (w, l):
                if p not in names:
                    names.append(p)
            key = tuple(sorted((w, l)))
            games[key] = games.get(key, 0) + 1
            if str(r.get("draw", "0")).strip() in ("1", "true", "True"):
                wins[w] = wins.get(w, 0) + 0.5
                wins[l] = wins.get(l, 0) + 0.5
            else:
                wins[w] = wins.get(w, 0) + 1
        print(render({"rating": fit(names, wins, games, a.prior)}))
        return 0
    drop = {c for c in a.drop_cols.split(",") if c}
    table = {c: [float(r[c]) for r in rows] for c in rows[0] if c not in drop}
    print(render(ladder_wide(table, a.lower_better, a.prior, a.boot, a.block, a.seed)))
    return 0


if __name__ == "__main__":
    sys.exit(main())

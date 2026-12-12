"""swiss_pairing - rank many candidates with few head-to-head comparisons, the way chess Swiss tournaments rank
hundreds of players in a handful of rounds (backs swiss-pairing).

Players are candidates (strategy variants, prompts, models); a game is one head-to-head comparison on one period or
dataset (higher metric wins, within --eps a draw). Each round pairs players with equal or nearest scores, never
repeats a pairing (backtracking; a float-down when a score group cannot pair), and gives one bye (1 point) to the
lowest-ranked player without one when the count is odd.

    python swiss_pairing.py pair PLAYERS.txt --games games.jsonl          # next round's pairings
    python swiss_pairing.py play PAIRS.txt METRICS.csv --games games.jsonl --round N [--eps 0]
          # METRICS.csv: player,value for this round's period; appends the round's games to games.jsonl
    python swiss_pairing.py standings PLAYERS.txt --games games.jsonl    # score, Buchholz, games, byes
    python swiss_pairing.py simulate --n 32 --rounds 5 [--seed 1] [--trials 200]
          # how well R Swiss rounds recover a known strength order vs a full round robin, and the games each costs
    python swiss_pairing.py --selftest
games.jsonl rows: {"round": 1, "a": "x", "b": "y", "score_a": 1|0.5|0} or {"round": 1, "bye": "z"}.
Exit 0 ok, 1 no legal pairing, 2 bad arguments.
"""
from __future__ import annotations

import json
import math
import random
import sys
import tempfile
from pathlib import Path


def read_games(p) -> list:
    if not p or not Path(p).exists():
        return []
    return [json.loads(ln) for ln in Path(p).read_text(encoding="utf-8").splitlines() if ln.strip()]


def standings(players, games) -> list:
    score = {p: 0.0 for p in players}
    opp = {p: [] for p in players}
    byes = {p: 0 for p in players}
    for g in games:
        if "bye" in g:
            score[g["bye"]] += 1.0
            byes[g["bye"]] += 1
            continue
        a, b, s = g["a"], g["b"], float(g["score_a"])
        score[a] += s
        score[b] += 1 - s
        opp[a].append(b)
        opp[b].append(a)
    rows = [{"player": p, "score": score[p], "buchholz": sum(score[o] for o in opp[p]), "games": len(opp[p]),
             "byes": byes[p], "opponents": set(opp[p])} for p in players]
    rows.sort(key=lambda r: (-r["score"], -r["buchholz"], players.index(r["player"])))
    return rows


def pair(players, games):
    """Return (pairs, bye) for the next round, or (None, None) when no rematch-free pairing exists."""
    st = standings(players, games)
    order = [r["player"] for r in st]
    met = {r["player"]: r["opponents"] for r in st}
    bye = None
    if len(order) % 2:
        bye = choose_bye(order, {r["player"] for r in st if r["byes"]})
        order = [p for p in order if p != bye]
    pairs = match(order, met)
    return pairs, (bye if pairs is not None else None)


def choose_bye(order, had):
    """The lowest-ranked player who has not had a bye (everyone has: the lowest-ranked)."""
    cands = [p for p in reversed(order) if p not in had] or list(reversed(order))
    return cands[0]


def match(order, met):
    """Pair a standings-ordered list top-down, nearest score first, with no rematch; backtrack when stuck."""
    if not order:
        return []
    a = order[0]
    for j in range(1, len(order)):
        b = order[j]
        if b in met.get(a, ()):
            continue
        sub = match(order[1:j] + order[j + 1:], met)
        if sub is not None:
            return [(a, b)] + sub
    return None


def play(pairs, metrics, rnd, eps=0.0) -> list:
    out = []
    for a, b in pairs:
        va, vb = metrics[a], metrics[b]
        s = 0.5 if abs(va - vb) <= eps else (1.0 if va > vb else 0.0)
        out.append({"round": rnd, "a": a, "b": b, "score_a": s})
    return out


def spearman(x, y) -> float:
    def ranks(v):
        idx = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(idx):
            j = i
            while j + 1 < len(idx) and v[idx[j + 1]] == v[idx[i]]:
                j += 1
            for k in range(i, j + 1):
                r[idx[k]] = (i + j) / 2
            i = j + 1
        return r
    rx, ry = ranks(x), ranks(y)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return num / den if den else 0.0


def simulate(n=32, rounds=5, seed=1, trials=200) -> dict:
    rng = random.Random(seed)
    sw, rr, rp, sw_top, rp_top = [], [], [], [], []
    for _ in range(trials):
        strength = {f"p{i}": rng.gauss(0, 1) for i in range(n)}
        players = list(strength)

        def game(a, b):
            pa = 1 / (1 + math.exp(-(strength[a] - strength[b])))
            return 1.0 if rng.random() < pa else 0.0
        games = []
        for r in range(1, rounds + 1):
            prs, bye = pair(players, games)
            if prs is None:
                break
            games += [{"round": r, "a": a, "b": b, "score_a": game(a, b)} for a, b in prs]
            if bye:
                games.append({"round": r, "bye": bye})
        st = {x["player"]: x["score"] + 1e-3 * x["buchholz"] for x in standings(players, games)}
        sw.append(spearman([strength[p] for p in players], [st[p] for p in players]))
        rnd = {p: 0.0 for p in players}                     # same number of games, random pairings
        for _ in range(rounds):
            sh = players[:]
            rng.shuffle(sh)
            for a, b in zip(sh[::2], sh[1::2]):
                s = game(a, b)
                rnd[a] += s
                rnd[b] += 1 - s
        rp.append(spearman([strength[p] for p in players], [rnd[p] for p in players]))
        full = {p: 0.0 for p in players}
        for i, a in enumerate(players):
            for b in players[i + 1:]:
                s = game(a, b)
                full[a] += s
                full[b] += 1 - s
        rr.append(spearman([strength[p] for p in players], [full[p] for p in players]))
        best = max(players, key=lambda p: strength[p])
        top3 = lambda sc: sorted(players, key=lambda p: -sc[p])[:3]          # noqa: E731
        sw_top.append(best in top3(st))
        rp_top.append(best in top3(rnd))
    return {"n": n, "rounds": rounds, "swiss_games": n // 2 * rounds, "round_robin_games": n * (n - 1) // 2,
            "swiss_rho": sum(sw) / len(sw), "random_pairing_rho": sum(rp) / len(rp),
            "round_robin_rho": sum(rr) / len(rr), "swiss_best_in_top3": sum(sw_top) / len(sw_top),
            "random_best_in_top3": sum(rp_top) / len(rp_top), "trials": trials}


def _players(p) -> list:
    return [ln.strip() for ln in Path(p).read_text(encoding="utf-8").splitlines() if ln.strip() and not ln.startswith("#")]


def main(argv) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    if not argv or argv[0] not in ("pair", "play", "standings", "simulate"):
        print(__doc__)
        return 2
    args, o = argv[1:], {}
    try:
        for f in ("--games", "--round", "--eps", "--n", "--rounds", "--seed", "--trials"):
            if f in args:
                i = args.index(f)
                o[f] = args[i + 1]
                del args[i:i + 2]
        cmd = argv[0]
        if cmd == "simulate":
            r = simulate(int(o.get("--n", 32)), int(o.get("--rounds", 5)), int(o.get("--seed", 1)),
                         int(o.get("--trials", 200)))
            print(f"n={r['n']} rounds={r['rounds']}: Swiss {r['swiss_games']} games, Spearman {r['swiss_rho']:.3f} "
                  f"(random pairings, same games: {r['random_pairing_rho']:.3f}); "
                  f"round robin {r['round_robin_games']} games, Spearman {r['round_robin_rho']:.3f} "
                  f"({r['trials']} trials); true best in top 3: Swiss {r['swiss_best_in_top3']:.0%}, "
                  f"random pairings {r['random_best_in_top3']:.0%}")
            return 0
        if cmd == "play":
            if len(args) != 2 or "--games" not in o or "--round" not in o:
                raise ValueError("play needs PAIRS.txt METRICS.csv --games --round")
            prs = [tuple(ln.split()[:2]) for ln in Path(args[0]).read_text(encoding="utf-8").splitlines()
                   if ln.strip() and not ln.startswith("#") and not ln.startswith("BYE")]
            metrics = {}
            for ln in Path(args[1]).read_text(encoding="utf-8").splitlines():
                if ln.strip() and "," in ln and not ln.lower().startswith("player,"):
                    k, v = ln.split(",", 1)
                    metrics[k.strip()] = float(v)
            new = play(prs, metrics, int(o["--round"]), float(o.get("--eps", 0)))
            with open(o["--games"], "a", encoding="utf-8", newline="\n") as fh:
                for g in new:
                    fh.write(json.dumps(g) + "\n")
            print(f"appended {len(new)} game(s) for round {o['--round']}")
            return 0
        if len(args) != 1:
            raise ValueError("need PLAYERS.txt")
        players, games = _players(args[0]), read_games(o.get("--games"))
    except (ValueError, OSError, KeyError, json.JSONDecodeError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    if cmd == "standings":
        for i, r in enumerate(standings(players, games), 1):
            print(f"{i:>3}. {r['player']:<20} {r['score']:>5.1f}  buchholz {r['buchholz']:>5.1f}  games {r['games']}"
                  f"  byes {r['byes']}")
        return 0
    prs, bye = pair(players, games)
    if prs is None:
        print("NO LEGAL PAIRING: every remaining pairing is a rematch (stop: the Swiss is exhausted)")
        return 1
    for a, b in prs:
        print(f"{a} {b}")
    if bye:
        print(f"BYE {bye}")
    return 0


def _selftest() -> bool:
    ok = {}
    P = [f"s{i}" for i in range(8)]
    g1 = []
    prs, bye = pair(P, g1)
    ok["round 1 pairs everyone once with no bye for an even field"] = (
        bye is None and sorted(x for p in prs for x in p) == sorted(P) and len(prs) == 4)
    metrics = dict(zip(P, [0.0, 1.0, 1.0, 0.0, 0.0, 1.0, 1.0, 0.0]))     # winners s1, s2, s5, s6
    g1 = play(prs, metrics, 1)
    st = standings(P, g1)
    ok["winners score 1, losers 0"] = sorted(r["score"] for r in st) == [0, 0, 0, 0, 1, 1, 1, 1]
    prs2, _ = pair(P, g1)
    win = {r["player"] for r in st if r["score"] == 1}
    ok["round 2 pairs winners with winners"] = all((a in win) == (b in win) for a, b in prs2)
    played = {frozenset((g["a"], g["b"])) for g in g1}
    ok["no rematch in round 2"] = not any(frozenset(p) in played for p in prs2)
    ok["a draw within eps scores half each"] = play([("a", "b")], {"a": 1.0, "b": 1.0005}, 1, eps=1e-3)[0]["score_a"] == 0.5
    odd = P[:7]
    prs3, bye3 = pair(odd, [])
    ok["an odd field gives one bye to the lowest-ranked player"] = bye3 is not None and len(prs3) == 3
    prs4, bye4 = pair(odd, [{"round": 1, "bye": bye3}])
    ok["no player gets a second bye while others have none"] = bye4 != bye3
    trio = ["a", "b", "c", "d"]
    all_games = [{"round": 1, "a": x, "b": y, "score_a": 1} for i, x in enumerate(trio) for y in trio[i + 1:]]
    ok["when every pairing is a rematch the pairing is refused"] = pair(trio, all_games) == (None, None)
    forced = [{"round": 1, "a": "a", "b": "b", "score_a": 1}, {"round": 1, "a": "c", "b": "d", "score_a": 1},
              {"round": 2, "a": "a", "b": "c", "score_a": 1}, {"round": 2, "a": "b", "b": "d", "score_a": 1}]
    p5, _ = pair(trio, forced)
    ok["backtracking finds the only rematch-free pairing (a-d, b-c)"] = (
        p5 is not None and {frozenset(x) for x in p5} == {frozenset(("a", "d")), frozenset(("b", "c"))})
    ok["backtracking escapes a greedy dead end (a-c would strand b with d)"] = match(
        ["a", "b", "c", "d"], {"a": {"b"}, "b": {"a", "d"}, "d": {"b"}}) == [("a", "d"), ("b", "c")]
    ok["the bye skips a lowest-ranked player who already had one"] = choose_bye(["x", "y", "z"], {"z"}) == "y"
    ok["Spearman of identical orders is 1 and of reversed is -1"] = (
        abs(spearman([1, 2, 3], [4, 5, 6]) - 1) < 1e-12 and abs(spearman([1, 2, 3], [3, 2, 1]) + 1) < 1e-12)
    sim = simulate(16, 4, seed=3, trials=30)
    ok["4 Swiss rounds on 16 recover strength order well (rho > 0.6) with 32 of 120 games"] = (
        sim["swiss_rho"] > 0.6 and sim["swiss_games"] == 32 and sim["round_robin_games"] == 120)
    with tempfile.TemporaryDirectory() as td:
        pl, gf, pf, mf = (Path(td) / n for n in ("p.txt", "g.jsonl", "pairs.txt", "m.csv"))
        pl.write_text("\n".join(P) + "\n", encoding="utf-8")
        import contextlib, io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            main(["pair", str(pl), "--games", str(gf)])
        pf.write_text(buf.getvalue(), encoding="utf-8")
        mf.write_text("player,value\n" + "\n".join(f"{p},{i}" for i, p in enumerate(P)) + "\n", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            rc = main(["play", str(pf), str(mf), "--games", str(gf), "--round", "1"])
        ok["pair -> play round-trips through files (4 games appended)"] = rc == 0 and len(read_games(gf)) == 4
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

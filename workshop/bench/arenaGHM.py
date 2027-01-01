"""arenaGHM.py: an arena leaderboard of arms, as the LMSYS Chatbot Arena ranks models: a Bradley-Terry rating fitted on
head-to-head battles, with 95% confidence intervals. Reads usage.txt only. No session, no tokens.

    python -B workshop/bench/arenaGHM.py                  quality arena: every arm by rating, 95% interval, rank
    python -B workshop/bench/arenaGHM.py --cost           cost arena: a RIGHT run beats a WRONG one; of two RIGHT runs
                                                          the cheaper wins
    python -B workshop/bench/arenaGHM.py recall           only exams whose file name holds this
    python -B workshop/bench/arenaGHM.py --vs-items       top 5 here beside the top 5 of a Rasch fit (itemsGHM) on the
                                                          same rows, and where the two disagree
    python -B workshop/bench/arenaGHM.py --selftest

A BATTLE is two arms on the same exam question (exam file, q) and the same model: one run of each, read from whole
sessions graded RIGHT or WRONG (armsGHM.whole_sessions, as itemsGHM reads them). The quality arena counts a battle only
when one run is RIGHT and the other WRONG (both RIGHT or both WRONG is a tie and is left out, as Arena leaves ties out
of the fit). The cost arena also lets two RIGHT runs fight: the cheaper (armsGHM.cost) wins; a cheap WRONG run is a
loss, never a saving, as in armsGHM. Runs are not paired by the bench, so each cell (question, model) with arms A and B
run nA and nB times gives min(nA, nB) battles, each won by A with the share of the nA x nB run pairs A wins: the
expected result of pairing them at random, with no arm's many runs counting more than the other arm's few.

Why Bradley-Terry, not Elo or TrueSkill. Elo (Elo 1978, "The Rating of Chessplayers, Past and Present") updates one
game at a time, so its ratings depend on the order the games were played in; our arms do not change between runs and
the rows arrive in batches, so an order-free maximum-likelihood fit is the honest one. Chatbot Arena moved from online
Elo to a Bradley-Terry fit for exactly this reason (Chiang et al. 2024, "Chatbot Arena: An Open Platform for Evaluating
LLMs by Human Preference", arXiv:2403.04132) (from memory, unchecked). TrueSkill (Herbrich, Minka and Graepel 2006,
NIPS, "TrueSkill: A Bayesian Skill Rating System") (from memory, unchecked) tracks skill that drifts and teams of
players; neither is our case, and its approximate message passing would add machinery for nothing.

The model (Bradley and Terry 1952, Biometrika 39:324-345) (from memory, unchecked): P(i beats j) = p_i / (p_i + p_j),
fitted by penalized maximum likelihood (bt_fit says why Newton, not Hunter's 2004 MM iteration), every arm also
given PRIOR wins and PRIOR losses against a fixed reference of strength 1, so an arm that never lost stays finite and
an arm with no battles sits at the reference. Shown on the Elo scale Arena uses: rating = 1000 + 400 log10(p).
Intervals: rating +- 1.96 standard errors, the wider of the model's and the cluster-robust sandwich's with one
cluster per (question, model): runs of one question move together, so counting its battles as independent would
make the intervals too narrow (Arena reports sandwich intervals beside its bootstrap ones; Chiang et al. 2024) (from
memory, unchecked). Rank, as Arena shows it: 1 + the number of arms whose low end is above this arm's high end.
Arms with fewer than MIN_BATTLES battles are listed apart: their rating is mostly the prior.

`--vs-items` fits itemsGHM.rasch_fit on the same rows with each arm one respondent and each (exam, q, model) one item
(so a model's strength goes into the items, as the arena's same-model rule keeps it out of battles), and puts the two
top 5s side by side. They can disagree for real reasons, and the lines say which: Rasch reads every run, ties and arms
run alone included; the arena reads only decisive head-to-head battles. It always exits 0: a reading, not a gate.
"""

from __future__ import annotations

import math
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import armsGHM  # noqa: E402
import itemsGHM  # noqa: E402

PRIOR = 0.5            # virtual wins and losses of every arm against the reference (strength 1)
Z95 = 1.96             # a 95% interval is the rating plus or minus this many standard errors
MIN_BATTLES = 3.0      # fewer battles than this: listed apart, the rating is mostly the prior
TOP = 5


def arena_cells(rows: list[dict], words: str = "") -> dict:
    """{(exam, q, model): {arm: [(1 RIGHT / 0 WRONG, cost), ...]}} from whole sessions graded RIGHT or WRONG."""
    out: dict = defaultdict(lambda: defaultdict(list))
    for row in armsGHM.whole_sessions(rows):
        if row.get("verdict") not in ("RIGHT", "WRONG") or not row.get("q"):
            continue
        exam = str(row["sheet"]).split()[0].removesuffix(".toml")
        if words in exam:
            out[(exam, str(row["q"]), str(row.get("model")))][row["arm"]].append(
                (int(row["verdict"] == "RIGHT"), armsGHM.cost(row)))
    return out


def beats(a: tuple, b: tuple, by_cost: bool) -> bool:
    """Does run a beat run b? Quality: a RIGHT, b WRONG. Cost: that, or both RIGHT and a cheaper."""
    return bool(a[0]) and (not b[0] or (by_cost and a[1] < b[1]))


def cell_battles(arms: dict, by_cost: bool = False) -> dict:
    """{(a, b): wins of a over b} for one cell: min(nA, nB) battles, each won with the share of run pairs won."""
    out = {}
    names = sorted(arms)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            ra, rb = arms[a], arms[b]
            pairs = len(ra) * len(rb)
            scale = min(len(ra), len(rb)) / pairs
            wa = sum(beats(x, y, by_cost) for x in ra for y in rb) * scale
            wb = sum(beats(y, x, by_cost) for x in ra for y in rb) * scale
            if wa or wb:
                out[(a, b)], out[(b, a)] = wa, wb
    return out


def spd_solve(h: list, b: list) -> list:
    """x with h x = b, h symmetric positive definite (Gaussian elimination, no pivoting needed); h and b are copied."""
    n = len(b)
    a = [row[:] + [b[k]] for k, row in enumerate(h)]
    for k in range(n):
        pivot = a[k]
        for i in range(k + 1, n):
            f = a[i][k] / pivot[k]
            if f:
                a[i] = [x - f * y for x, y in zip(a[i], pivot)]
    x = [0.0] * n
    for k in range(n - 1, -1, -1):
        x[k] = (a[k][n] - sum(a[k][j] * x[j] for j in range(k + 1, n))) / a[k][k]
    return x


def spd_inverse(h: list) -> list:
    """h's inverse, h symmetric positive definite (Gauss-Jordan on [h | I])."""
    n = len(h)
    a = [row[:] + [float(i == k) for i in range(n)] for k, row in enumerate(h)]
    for k in range(n):
        a[k] = [x / a[k][k] for x in a[k]]
        pivot = a[k]
        for i in range(n):
            f = a[i][k] if i != k else 0.0
            if f:
                a[i] = [x - f * y for x, y in zip(a[i], pivot)]
    return [row[n:] for row in a]


def bt_fit(wins: dict, players: set, clusters: list | None = None) -> tuple[dict, dict]:
    """Bradley-Terry by penalized maximum likelihood: P(i beats j) = sigmoid(t_i - t_j), each arm also with PRIOR wins
    and PRIOR losses against a reference at t = 0. wins: {(i, j): how many times i beat j}. Returns ({arm: rating},
    {arm: standard error}), both in Elo points (400 / ln 10 a unit of t).

    Fitted by Newton's method with step halving (the penalized log-likelihood is concave). Hunter's MM iteration
    (Hunter 2004) was tried first: on the real rows (271 arms, 11,152 pairs) it was still 70 Elo points from the
    optimum after 400 rounds, and coordinate Newton 0.7 points after 400 sweeps (7 s): many arms meet the rest through
    a few battles, so the problem is ill-conditioned for any one-arm-at-a-time step. Full Newton needs a handful of
    steps. The error: the wider of the model's (the inverse Hessian's diagonal) and the cluster-robust sandwich's,
    H^-1 (sum over clusters of g_c g_c') H^-1 with g_c a cluster's score (Huber 1967; White 1980; Liang and Zeger
    1986 for clusters) (from memory, unchecked), so runs of one question that move together do not pass for
    independent proof. `clusters`: a list of {(i, j): wins} (one per question and model); None: the model's only.
    A cluster bootstrap (Efron 1979) was the first plan: 200 refits took over 2 minutes here, so it is not used."""
    games: dict = defaultdict(lambda: [0.0, 0.0])
    for (i, j), w in wins.items():
        if w:
            games[(i, j) if i < j else (j, i)][0 if i < j else 1] += w
    fought = sorted({a for pair in games for a in pair})       # an arm with no game stays at the reference
    at = {a: k for k, a in enumerate(fought)}
    edges = [(at[i], at[j], wij, wji) for (i, j), (wij, wji) in games.items()]
    n = len(fought)
    sig = itemsGHM.sigmoid

    def loglik(t: list) -> float:
        out = sum(PRIOR * (math.log(sig(x)) + math.log(sig(-x))) for x in t)
        for i, j, wij, wji in edges:
            d = t[i] - t[j]
            out += wij * math.log(sig(d)) + wji * math.log(sig(-d))
        return out

    def grad_hess(t: list) -> tuple[list, list]:
        g = [PRIOR * (1 - 2 * sig(x)) for x in t]
        h = [[0.0] * n for _ in range(n)]
        for k, x in enumerate(t):
            h[k][k] = 2 * PRIOR * sig(x) * (1 - sig(x))
        for i, j, wij, wji in edges:
            s = sig(t[i] - t[j])
            c = (wij + wji) * s * (1 - s)
            g[i] += wij - (wij + wji) * s
            g[j] -= wij - (wij + wji) * s
            h[i][i] += c
            h[j][j] += c
            h[i][j] -= c
            h[j][i] -= c
        return g, h
    t = [0.0] * n
    for _ in range(60 if n else 0):
        g, h = grad_hess(t)
        step = spd_solve(h, g)
        size, base = 1.0, loglik(t)
        while size > 1e-6 and loglik([x + size * d for x, d in zip(t, step)]) < base - 1e-12:
            size /= 2
        t = [x + size * d for x, d in zip(t, step)]
        if max(abs(size * d) for d in step) < 1e-9:
            break
    elo = 400 / math.log(10)
    mean = sum(t) / n if n else 0.0          # Bradley-Terry knows only differences: ratings are read against the mean
    rating = {a: 1000 + elo * (t[at[a]] - mean if a in at else 0.0) for a in players}
    alone = elo * math.sqrt(1 / (2 * PRIOR * 0.25))          # an arm with no battle: the prior's own spread
    if not n:
        return rating, {a: alone for a in players}
    inv = spd_inverse(grad_hess(t)[1])
    row_mean = [sum(r) / n for r in inv]
    all_mean = sum(row_mean) / n
    var = [inv[k][k] - 2 * row_mean[k] + all_mean for k in range(n)]      # Var(t_k - mean of t), the model's
    if clusters:
        robust = [0.0] * n
        for cell in clusters:
            score: dict = defaultdict(float)
            for (i, j), w in cell.items():
                if w and i in at and j in at:
                    s = w * (1 - sig(t[at[i]] - t[at[j]]))
                    score[at[i]] += s
                    score[at[j]] -= s
            u = [sum(inv[k][m] * v for m, v in score.items()) for k in range(n)]
            centre = sum(u) / n
            for k in range(n):
                robust[k] += (u[k] - centre) ** 2
        var = [max(v, r) for v, r in zip(var, robust)]
    sd = {a: elo * math.sqrt(max(var[at[a]], 0.0)) if a in at else alone for a in players}
    return rating, sd


def leaderboard(cells: dict, by_cost: bool = False) -> list[dict]:
    """One record per arm, best first: rating, low, high (95%: 1.96 standard errors), rank, battles (decisive), wins."""
    per_cell = {key: cell_battles(arms, by_cost) for key, arms in sorted(cells.items())}
    players = {a for arms in cells.values() for a in arms}
    wins: dict = defaultdict(float)
    for battles in per_cell.values():
        for pair, w in battles.items():
            wins[pair] += w
    rating, sd = bt_fit(wins, players, [b for b in per_cell.values() if b])
    out = []
    for a in players:
        out.append({"arm": a, "rating": rating[a], "low": rating[a] - Z95 * sd[a], "high": rating[a] + Z95 * sd[a],
                    "battles": sum(w + wins.get((j, i), 0.0) for (i, j), w in wins.items() if i == a),
                    "wins": sum(w for (i, _), w in wins.items() if i == a)})
    for r in out:
        r["rank"] = 1 + sum(o["low"] > r["high"] for o in out)
    out.sort(key=lambda r: (-r["rating"], r["arm"]))
    return out


def board_lines(board: list[dict], by_cost: bool = False) -> list[str]:
    seen = [r for r in board if r["battles"] >= MIN_BATTLES]
    few = [r for r in board if r["battles"] < MIN_BATTLES]
    what = "cost (RIGHT beats WRONG; of two RIGHT, the cheaper)" if by_cost else "quality (one RIGHT, one WRONG)"
    lines = [f"# Arena, {what}: {len(seen)} arms with {MIN_BATTLES:g}+ battles, Bradley-Terry on the Elo scale, "
             "95% interval from cluster-robust standard errors", "",
             "| rank | arm | rating (95%) | battles | won |", "|---|---|---|---|---|"]
    lines += [f"| {r['rank']} | {r['arm']} | {r['rating']:.0f} ({r['low']:.0f}-{r['high']:.0f}) | {r['battles']:.1f} | "
              f"{r['wins'] / r['battles']:.0%} |" for r in seen]
    if few:
        lines += ["", f"Fewer than {MIN_BATTLES:g} battles (rating is mostly the prior): "
                  + ", ".join(f"{r['arm']} ({r['battles']:.1f})" for r in few)]
    return lines


def rasch_arms(rows: list[dict], words: str = "") -> dict:
    """{arm: Rasch ability} pooled over exams and models: each arm one respondent, each (exam, q, model) one item."""
    data = []
    for (exam, q, model), arms in arena_cells(rows, words).items():
        for arm, runs in arms.items():
            data += [(f"{exam}:{q}@{model}", arm, y) for y, _ in runs]
    return itemsGHM.rasch_fit(data)[0] if data else {}


def versus_lines(board: list[dict], theta: dict, cells: dict, top: int = TOP) -> list[str]:
    """The arena's top `top` (arms with MIN_BATTLES+ battles) beside Rasch's top `top`, and for each arm in one list
    and not the other, the figures that say why: its runs, its RIGHT share, the share of its runs that met a rival."""
    arena = [r["arm"] for r in board if r["battles"] >= MIN_BATTLES]
    rasch = sorted(theta, key=lambda a: (-theta[a], a))
    by = {r["arm"]: r for r in board}
    runs, right, met = defaultdict(int), defaultdict(int), defaultdict(int)
    for arms in cells.values():
        for arm, got in arms.items():
            runs[arm] += len(got)
            right[arm] += sum(y for y, _ in got)
            met[arm] += len(got) if len(arms) > 1 else 0
    lines = ["| # | arena (Bradley-Terry) | Rasch (itemsGHM.rasch_fit, pooled) |", "|---|---|---|"]
    for i in range(top):
        left = f"{arena[i]} {by[arena[i]]['rating']:.0f}" if i < len(arena) else "-"
        right_ = f"{rasch[i]} {theta[rasch[i]]:+.2f}" if i < len(rasch) else "-"
        lines.append(f"| {i + 1} | {left} | {right_} |")

    def facts(a: str) -> str:
        b = by[a]
        return (f"arena #{arena.index(a) + 1 if a in arena else '-'} ({b['rating']:.0f}, {b['low']:.0f}-{b['high']:.0f}; "
                f"won {b['wins']:.1f} of {b['battles']:.1f} battles), Rasch #{rasch.index(a) + 1 if a in rasch else '-'}; "
                f"{runs[a]} runs, {right[a] / max(runs[a], 1):.0%} RIGHT, {met[a] / max(runs[a], 1):.0%} of them beside a rival")
    for a in [x for x in arena[:top] if x not in rasch[:top]]:
        b = by[a]
        above = rasch[:rasch.index(a)] if a in rasch else []
        unranked = sum(by[x]["battles"] < MIN_BATTLES if x in by else 1 for x in above)
        why = ("undefeated, so its rating rests on the prior and its interval is wide" if b["wins"] >= b["battles"] - 1e-9
               else f"{unranked} of the {len(above)} arms Rasch puts above it have too few battles for the arena" if unranked
               else "head to head it beats arms that Rasch, reading every run, puts above it")
        lines.append(f"arena only: {a}: {facts(a)}. {why}")
    for a in [x for x in rasch[:top] if x not in arena[:top]]:
        b = by.get(a)
        if not b or b["battles"] < MIN_BATTLES:
            why = "too few decisive battles for the arena to rank it: it ran where no rival did, or tied them"
        elif met[a] < runs[a] / 2:
            why = "most of its runs met no rival: Rasch reads them, the arena cannot"
        elif b["wins"] >= b["battles"] - 1e-9:
            why = ("undefeated, in fewer battles than the arms above it in the arena: Bradley-Terry with a prior rates "
                   "a longer unbeaten record higher, Rasch rates every all-RIGHT record near alike")
        else:
            why = (f"RIGHT often, yet it won {b['wins'] / b['battles']:.0%} of its decisive battles: where it met rivals, "
                   "they were RIGHT where it was WRONG often enough to cost it")
        lines.append(f"Rasch only: {a}: {facts(a) if b else 'no battle'}. {why}")
    if set(arena[:top]) == set(rasch[:top]):
        flips = [(x, y) for i, x in enumerate(arena[:top]) for y in arena[i + 1:top] if rasch.index(x) > rasch.index(y)]
        lines.append("the same five" + (f"; order differs on {len(flips)} pairs" if flips else ", in the same order"))
    return lines


def selftest() -> int:
    """Planted cells: strong beats mid beats weak on quality; two always-RIGHT arms where only cost parts them; an arm
    with many runs against one with few; an arm run alone; the interval, wider for a lucky streak on one question;
    Newton against a closed form; the side-by-side with Rasch."""
    cases = []
    rows = []

    def add(arm, q, ys, usd, model="m", exam="e.toml 1"):
        rows.extend({"arm": arm, "model": model, "sheet": exam, "q": q, "verdict": "RIGHT" if y else "WRONG",
                     "cost_list_usd": usd} for y in ys)
    for k, q in enumerate("abcdef"):
        add("strong", q, [1, 1, 1, k % 2], 0.3)
        add("mid", q, [1, k % 3 == 0, 0, 0], 0.2)
        add("weak", q, [k % 2, 0, 0, 0], 0.1)
        add("cheap", q, [1, 1], 0.05, model="n")
        add("dear", q, [1, 1], 0.50, model="n")
    add("loner", "z", [1] * 6, 0.1, exam="other.toml 1")
    cells = arena_cells(rows)
    board = {r["arm"]: r for r in leaderboard(cells)}
    cases.append(("quality orders strong > mid > weak", board["strong"]["rating"] > board["mid"]["rating"] > board["weak"]["rating"]))
    cases.append(("two always-RIGHT arms never battle on quality", board["cheap"]["battles"] == 0 == board["dear"]["battles"]
                  and abs(board["cheap"]["rating"] - 1000) < 1e-6))
    cases.append(("an arm run alone has no battles and sits at the reference", board["loner"]["battles"] == 0
                  and abs(board["loner"]["rating"] - 1000) < 1e-6))
    cases.append(("the interval holds the rating", all(r["low"] <= r["rating"] <= r["high"] for r in board.values())))
    cases.append(("strong ranks 1, weak does not", board["strong"]["rank"] == 1 and board["weak"]["rank"] > 1))
    priced = {r["arm"]: r for r in leaderboard(cells, by_cost=True)}
    cases.append(("cost: the cheaper of two always-RIGHT arms wins", priced["cheap"]["rating"] > priced["dear"]["rating"]
                  and priced["cheap"]["wins"] == 12))
    lop = cell_battles({"a": [(1, 0.1)] * 9, "b": [(0, 0.1)]})
    cases.append(("9 runs against 1 make 1 battle, not 9", lop == {("a", "b"): 1.0, ("b", "a"): 0.0}))
    half = cell_battles({"a": [(1, 0.1), (0, 0.1)], "b": [(1, 0.1), (0, 0.1)]})
    cases.append(("an even cell splits its battles", half == {("a", "b"): 0.5, ("b", "a"): 0.5}))
    cases.append(("a cheap WRONG run loses on cost too", not beats((0, 0.01), (1, 1.0), True) and beats((1, 1.0), (0, 0.01), True)))
    fit, sd = bt_fit({("x", "y"): 30.0, ("y", "x"): 10.0}, {"x", "y"})
    gap = fit["x"] - fit["y"]
    cases.append(("Bradley-Terry: 3 to 1 is near 400 log10 3 apart (the prior pulls it in a little)",
                  0.85 * 400 * math.log10(3) < gap < 400 * math.log10(3) and abs(fit["x"] + fit["y"] - 2000) < 1e-6))
    cases.append(("its standard error is near the inverse information (40 games at 3 to 1: 1 / sqrt(4 * 40 * 3/16))",
                  abs(sd["x"] / (400 / math.log(10)) * math.sqrt(4 * 40 * 0.75 * 0.25) - 1) < 0.1))
    streak = [{("x", "y"): 10.0}, {("y", "x"): 1.0}, {("x", "y"): 1.0, ("y", "x"): 1.0}]
    plain = bt_fit({("x", "y"): 11.0, ("y", "x"): 2.0}, {"x", "y"})[1]["x"]
    robust = bt_fit({("x", "y"): 11.0, ("y", "x"): 2.0}, {"x", "y"}, streak)[1]["x"]
    cases.append(("ten wins on one question widen the interval (sandwich)", robust > plain))
    h = [[4.0, 1.0, 0.5], [1.0, 3.0, 0.2], [0.5, 0.2, 2.0]]
    inv = spd_inverse(h)
    cases.append(("the solver and the inverse agree with h", all(abs(sum(h[i][k] * inv[k][j] for k in range(3)) - (i == j)) < 1e-12
                                                                 for i in range(3) for j in range(3))
                  and all(abs(x - y) < 1e-12 for x, y in zip(spd_solve(h, [1.0, 2.0, 3.0]),
                                                             [sum(inv[i][k] * v for k, v in enumerate([1.0, 2.0, 3.0])) for i in range(3)]))))
    vs = versus_lines(leaderboard(cells), rasch_arms(rows), cells, top=3)
    cases.append(("the side-by-side names the always-RIGHT arms Rasch ranks first and the arena cannot", sum(
        line.startswith(("Rasch only: cheap", "Rasch only: dear")) and "too few decisive battles" in line for line in vs) == 2
        and any(line.startswith("arena only: mid") and "3 of the 4 arms Rasch puts above it" in line for line in vs)))
    lines = board_lines(leaderboard(cells))
    cases.append(("the board lists the arms with too few battles apart", "loner (0.0)" in lines[-1]))
    problems = [label for label, held in cases if not held]
    for p in problems:
        print("  " + p, file=sys.stderr)
    print("ARENA " + ("FAILED" if problems else f"OK ({len(cases)} cases)"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:2] in (["--help"], ["-h"]):
        sys.exit(print(__doc__))
    argv = sys.argv[1:]
    if "--selftest" in argv:
        sys.exit(selftest())
    words = " ".join(a for a in argv if not a.startswith("--"))
    rows = armsGHM.load()
    board = leaderboard(arena_cells(rows, words), by_cost="--cost" in argv)
    out = board_lines(board, "--cost" in argv)
    if "--vs-items" in argv:
        out += ["", "## Arena against Rasch, top 5", ""] + versus_lines(board, rasch_arms(rows, words), arena_cells(rows, words))
    print("\n".join(out))
    sys.exit(0)

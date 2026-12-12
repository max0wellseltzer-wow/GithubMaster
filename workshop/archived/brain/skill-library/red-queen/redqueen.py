"""redqueen - competitive coevolution with a hall of fame and a master tournament (backs the red-queen skill).

Seed: competition x exchange. Two populations evolve AGAINST each other (strategies vs adversarial environments,
models vs test generators). Plain coevolution can cycle: each champion beats the opponents of the moment, but
an older opponent beats it again (rock-paper-scissors). Rosin & Belew 1997 ("New Methods for Competitive
Coevolution", Evolutionary Computation 5(1)) added a HALL OF FAME: every generation's champion is kept, and each
individual is also scored against a sample of past opponent champions. Losing to an old champion then costs
fitness, so cycling stops paying. Cliff & Miller's (1995) "master tournament" detects which regime you are in:
score every champion against every opponent champion. A cycling run's champion beats the last opponent but loses
to an older one. A progressing run's champions score at least as well against all the past.

    from redqueen import coevolve, master_tournament, diagnose
    run = coevolve(payoff, init_a, mutate_a, init_b, mutate_b, generations=60, pop_size=20, hall_of_fame=True)
    d = diagnose(run["champs_a"], run["champs_b"], payoff)   # verdict 'cycling' / 'progress' / 'stalled'
    python redqueen.py --selftest

payoff(a, b) is A's score against B (zero-sum: B's score is -payoff). Higher is better for A.
"""
from __future__ import annotations

import math
import random
import sys


def _check_payoff(v):
    if not isinstance(v, (int, float)) or math.isnan(v) or math.isinf(v):
        raise ValueError(f"payoff must return a finite number, got {v!r}")
    return float(v)


def coevolve(payoff, init_a, mutate_a, init_b=None, mutate_b=None, generations=60, pop_size=20,
             hall_of_fame=True, hof_samples=15, survivors=0.5, hof_aggregate="min", hof_weight=0.75,
             seed=0) -> dict:
    """Coevolve population A (maximises payoff) against population B (minimises it).

    Each generation: every A is scored by its mean payoff against the whole current B population; with a hall
    of fame, that is blended (weight `hof_weight` on the hall) with its score against `hof_samples` champions
    sampled from B's hall ("min" = worst of them, the default; "mean" = their average, Rosin & Belew's
    original). The same for B. Champions are recorded; the top `survivors` fraction is kept and refilled with
    mutated copies (truncation selection)."""
    init_b, mutate_b = init_b or init_a, mutate_b or mutate_a
    if pop_size < 2 or generations < 1 or hof_samples < 0 or not 0.0 < survivors < 1.0:
        raise ValueError("need pop_size >= 2, generations >= 1, hof_samples >= 0, 0 < survivors < 1")
    if hof_aggregate not in ("mean", "min") or not 0.0 <= hof_weight <= 1.0:
        raise ValueError("hof_aggregate must be 'mean' or 'min' and hof_weight in [0, 1]")
    agg = (lambda xs: sum(xs) / len(xs)) if hof_aggregate == "mean" else min

    def score(xs_now, xs_hof):
        now = sum(xs_now) / len(xs_now)
        return now if not xs_hof else (1.0 - hof_weight) * now + hof_weight * agg(xs_hof)
    rng = random.Random(f"redqueen/{seed}")
    pa = [init_a(rng) for _ in range(pop_size)]
    pb = [init_b(rng) for _ in range(pop_size)]
    hof_a, hof_b, champs_a, champs_b = [], [], [], []
    keep = max(1, int(round(pop_size * survivors)))
    for _ in range(generations):
        hb = rng.sample(hof_b, min(hof_samples, len(hof_b))) if hall_of_fame else []
        ha = rng.sample(hof_a, min(hof_samples, len(hof_a))) if hall_of_fame else []
        fa = [score([_check_payoff(payoff(a, b)) for b in pb], [_check_payoff(payoff(a, b)) for b in hb])
              for a in pa]
        fb = [score([-_check_payoff(payoff(a, b)) for a in pa], [-_check_payoff(payoff(a, b)) for a in ha])
              for b in pb]
        ra = sorted(range(pop_size), key=lambda i: -fa[i])
        rb = sorted(range(pop_size), key=lambda i: -fb[i])
        champs_a.append(pa[ra[0]])
        champs_b.append(pb[rb[0]])
        hof_a.append(pa[ra[0]])
        hof_b.append(pb[rb[0]])
        sa, sb = [pa[i] for i in ra[:keep]], [pb[i] for i in rb[:keep]]
        pa = sa + [mutate_a(rng.choice(sa), rng) for _ in range(pop_size - keep)]
        pb = sb + [mutate_b(rng.choice(sb), rng) for _ in range(pop_size - keep)]
    return {"champs_a": champs_a, "champs_b": champs_b, "hall_of_fame": hall_of_fame,
            "generations": generations, "pop_size": pop_size, "seed": seed}


def master_tournament(champs_a, champs_b, payoff):
    """M[i][j] = payoff(champion A of generation i, champion B of generation j)."""
    return [[_check_payoff(payoff(a, b)) for b in champs_b] for a in champs_a]


def diagnose(champs_a, champs_b, payoff, margin=0.1, window=3) -> dict:
    """Cycling vs real progress, from A's side of the master tournament.

    For each generation i >= 1: beats_recent = mean of M[i][j] over the last `window` B champions > margin (it
    beats what it was trained against); worst_past = min_j<i M[i][j] (can some older B champion still beat it?);
    mean_past = mean_j<i M[i][j]. cycling_rate = share of generations where it beats the recent opponents yet
    loses (< -margin) to an OLDER one (j < i - window). progress = the later half's worst_past is up on the
    earlier half's, or already >= -margin (a run that is learning to beat ALL the past)."""
    if len(champs_a) != len(champs_b) or len(champs_a) < 4 or window < 1:
        raise ValueError("need equal-length champion lists of at least 4 generations and window >= 1")
    M = master_tournament(champs_a, champs_b, payoff)
    n = len(M)
    beats_last = [sum(M[i][max(0, i - window):i]) / min(i, window) > margin for i in range(1, n)]
    worst = [min(M[i][:i]) for i in range(1, n)]
    older = [min(M[i][:i - window]) if i > window else 0.0 for i in range(1, n)]
    mean = [sum(M[i][:i]) / i for i in range(1, n)]
    cyc = sum(b and w < -margin for b, w in zip(beats_last, older)) / (n - 1)
    h = len(worst) // 2
    late_worst = sum(worst[h:]) / len(worst[h:])
    early_worst = sum(worst[:h]) / h
    if cyc > 0.25:
        verdict = "cycling"
    elif late_worst - early_worst > margin or late_worst > -margin:
        verdict = "progress"
    else:
        verdict = "stalled"
    return {"matrix": M, "beats_last": beats_last, "worst_vs_past": worst, "mean_vs_past": mean,
            "cycling_rate": cyc, "late_worst_vs_past": late_worst, "early_worst_vs_past": early_worst,
            "verdict": verdict}


# ------------------------------------------------------------------ demo games used by the selftest
RPS = [[0, -1, 1], [1, 0, -1], [-1, 1, 0]]          # rows: A plays rock/paper/scissors


def _softmax(z):
    m = max(z)
    e = [math.exp(v - m) for v in z]
    s = sum(e)
    return [v / s for v in e]


def rps_payoff(a, b):
    """Mixed-strategy RPS: genomes are 3 logits; payoff is the expected score p^T A q (intransitive)."""
    p, q = _softmax(a), _softmax(b)
    return sum(p[i] * RPS[i][j] * q[j] for i in range(3) for j in range(3))


def rps_init(rng):
    z = [0.0, 0.0, 0.0]
    z[rng.randrange(3)] = 3.0                       # a near-pure strategy
    return z


def rps_mutate(g, rng):
    """Mostly small logit tweaks; 15% of the time a jump to a fresh near-pure strategy (so a counter-strategy
    can appear at once - that is what makes plain coevolution chase its own tail)."""
    if rng.random() < 0.15:
        return rps_init(rng)
    return [v + rng.gauss(0, 0.25) for v in g]


def climb_payoff(a, b):
    """Transitive game: the bigger number wins, smoothly."""
    return math.tanh(a[0] - b[0])


def climb_init(rng):
    return [rng.uniform(0.0, 1.0)]


def climb_mutate(g, rng):
    return [g[0] + rng.gauss(0, 0.3)]


def _selftest() -> bool:
    ok = {}
    rng = random.Random("redqueen/selftest")
    seeds = [rng.randrange(10**6) for _ in range(5)]
    stats = {}
    for name, kw in (("plain", dict(hall_of_fame=False)),
                     ("hall-of-fame (worst-case)", dict(hall_of_fame=True)),
                     ("hall-of-fame (averaged)", dict(hall_of_fame=True, hof_aggregate="mean"))):
        ds = []
        for sd in seeds[:4]:
            r = coevolve(rps_payoff, rps_init, rps_mutate, generations=60, pop_size=20, seed=sd, **kw)
            ds.append(diagnose(r["champs_a"], r["champs_b"], rps_payoff))
        h = len(ds[0]["worst_vs_past"]) // 3
        thirds = [sum(sum(d["worst_vs_past"][k * h:(k + 1) * h]) / h for d in ds) / len(ds) for k in range(3)]
        stats[name] = (sum(d["cycling_rate"] for d in ds) / len(ds), thirds)
        print(f"  RPS {name}, 4 seeds: cycling rate {stats[name][0]:.2f}, worst score vs past champions by thirds "
              + " ".join(f"{t:+.2f}" for t in thirds))
    (cp, tp), (ch, th), (cm, tm) = stats["plain"], stats["hall-of-fame (worst-case)"], stats["hall-of-fame (averaged)"]
    ok["intransitive game: plain coevolution cycles (beats recent champions, loses to older ones)"] = (
        cp >= 0.3 and tp[2] < -0.5)
    ok["intransitive game: hall of fame stops the cycling (cycling halved, late worst-vs-past up >= 0.4)"] = (
        ch < cp / 2 and th[2] > tp[2] + 0.4)
    ok["hall of fame: worst score vs past champions does not fall from the middle to the last third"] = (
        th[2] >= th[1] - 0.05)
    ok["an AVERAGED hall cannot stop pure-intransitive cycling (every strategy averages ~0 vs a balanced hall)"] = (
        cm > 2 * ch and tm[2] < th[2] - 0.3)
    for name, flag in (("plain", False), ("hall-of-fame", True)):
        r = coevolve(climb_payoff, climb_init, climb_mutate, generations=40, pop_size=16, hall_of_fame=flag,
                     seed=seeds[4])
        d = diagnose(r["champs_a"], r["champs_b"], climb_payoff)
        ok[f"transitive game, {name}: real progress (champions climb, verdict progress)"] = (
            d["verdict"] == "progress" and r["champs_a"][-1][0] > r["champs_a"][0][0] + 2.0)
    one = coevolve(rps_payoff, rps_init, rps_mutate, generations=10, pop_size=8, seed=seeds[0])
    again = coevolve(rps_payoff, rps_init, rps_mutate, generations=10, pop_size=8, seed=seeds[0])
    ok["same seed reproduces the run exactly"] = again["champs_a"] == one["champs_a"]
    try:
        coevolve(lambda a, b: float("nan"), rps_init, rps_mutate, generations=3, pop_size=4)
        ok["planted bad input (payoff returns NaN) is rejected"] = False
    except ValueError:
        ok["planted bad input (payoff returns NaN) is rejected"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

"""night-vision - amplify faint low-count rates with beta-binomial empirical Bayes shrinkage (backs night-vision).

    python night_vision.py --selftest
    python night_vision.py <items.json|table.csv> [--opt k=wins --opt n=trials] [--opt rate=COL --opt n=COL_OR_NUMBER] [--json]
Each row is k successes out of n trials (auto-detected: two numeric columns with 0 <= k <= n, or rate*n).
The prior Beta(a, b) is fitted by the method of moments across rows: between-row variance = observed variance of the
rates minus the binomial noise m(1-m)*mean(1/n). Shrunk rate = (k + a) / (n + a + b); weight on the row's own data =
n / (n + a + b). Reports the raw and shrunk rank of every row and which rows moved most.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, label_of, load_subject, mean, numeric_columns, ranks, report, run_cli, view  # noqa: E402

NAME = "night-vision"
K_NAMES = ("k", "wins", "hits", "successes", "events", "positives")
N_NAMES = ("n", "trials", "games", "attempts", "total", "count")


def _counts(items, k, n, rate):
    cols = numeric_columns(items)
    if rate:
        ns = [float(n)] * len(items) if isinstance(n, (int, float)) else [float(it[n]) for it in items]
        return [it[rate] * m for it, m in zip(items, ns)], ns, f"{rate} x n"
    if not (k and n):
        pairs = [(a, b) for a in cols for b in cols if a != b and all(0 <= it[a] <= it[b] and it[b] >= 1 for it in items)]
        pairs.sort(key=lambda p: (p[0] not in K_NAMES, p[1] not in N_NAMES))
        if not pairs:
            raise ValueError("night-vision needs k and n columns (0 <= k <= n), or --opt rate=COL --opt n=COL|NUMBER")
        k, n = pairs[0]
    return [float(it[k]) for it in items], [float(it[n]) for it in items], f"{k}/{n}"


def apply(subject, kind=None, k=None, n=None, rate=None, **opts) -> dict:
    kd, items = load_subject(subject, kind)
    if kd not in ("items", "table"):
        raise ValueError(f"night-vision reads items or a table of counts, not {kd}")
    if len(items) < 3:
        raise ValueError("night-vision needs 3+ rows to fit a prior")
    ks, ns, how = _counts(items, k, n, rate)
    if any(x < 0 or m <= 0 or x > m for x, m in zip(ks, ns)):
        raise ValueError("night-vision needs 0 <= k <= n and n > 0 in every row")
    m = sum(ks) / sum(ns)
    p = [x / t for x, t in zip(ks, ns)]
    var_obs = sum(t * (q - m) ** 2 for q, t in zip(p, ns)) / sum(ns)
    noise = m * (1 - m) * mean([1 / t for t in ns])
    tau2 = var_obs - noise
    ab = 1e6 if tau2 <= 1e-12 or m in (0, 1) else max(0.01, m * (1 - m) / tau2 - 1)
    a, b = m * ab, (1 - m) * ab
    shr = [(x + a) / (t + ab) for x, t in zip(ks, ns)]
    raw_r, shr_r = ranks([-q for q in p]), ranks([-q for q in shr])
    rows = []
    for i, it in enumerate(items):
        w = ns[i] / (ns[i] + ab)
        psd = math.sqrt(shr[i] * (1 - shr[i]) / (ns[i] + ab + 1))
        rows.append({"what": f"{label_of(it, i)}: raw {p[i]:.3f} ({ks[i]:g}/{ns[i]:g}) -> shrunk {shr[i]:.3f} +/- {psd:.3f}, "
                             f"own-data weight {w:.0%}, rank {raw_r[i]:g} -> {shr_r[i]:g}",
                     "item": label_of(it, i), "raw": round(p[i], 4), "shrunk": round(shr[i], 4), "move": raw_r[i] - shr_r[i]})
    rows.sort(key=lambda r: -abs(r["move"]))
    movers = [r["item"] for r in rows if r["move"]]
    leader = label_of(items[min(range(len(items)), key=lambda i: shr_r[i])])
    summ = (f"prior Beta({a:.3g}, {b:.3g}) around pooled {m:.3f} ({how}); shrunk leader '{leader}', {len(movers)} row(s) changed rank"
            if ab < 1e6 else f"no between-row signal beyond binomial noise: every row shrinks to the pooled {m:.3f} ({how})")
    return view(NAME, kind or kd, rows, summ, pooled=round(m, 4), prior_strength=round(ab, 3), leader=leader,
                rank_movers=movers)


def _selftest() -> bool:
    ok = {}
    pr = apply(PROBES["items"], rate="drawdown", n=20)
    ok["probe items (rate=drawdown, n=20): equal n keeps every rank and pulls toward the pooled mean"] = (
        not pr["stats"]["rank_movers"] and all(abs(r["shrunk"] - pr["stats"]["pooled"]) <= abs(r["raw"] - pr["stats"]["pooled"]) + 1e-9
                                               for r in pr["findings"]))
    planted = [{"name": "lucky", "wins": 3, "trials": 3}, {"name": "solid", "wins": 70, "trials": 100},
               {"name": "a", "wins": 50, "trials": 100}, {"name": "b", "wins": 45, "trials": 100}, {"name": "c", "wins": 60, "trials": 100}]
    v = apply(planted)
    ok["planted 3/3 'lucky' leads raw but 70/100 'solid' leads after shrinkage"] = v["stats"]["leader"] == "solid" and "lucky" in v["stats"]["rank_movers"]
    lucky = next(r for r in v["findings"] if r["item"] == "lucky")
    ok["the 3-trial row is pulled far below 1.0"] = lucky["raw"] == 1.0 and lucky["shrunk"] < 0.85
    flat = [{"name": str(i), "k": 5, "n": 10} for i in range(4)]
    ok["identical rates: no between-row signal, prior is effectively infinite"] = apply(flat)["stats"]["prior_strength"] >= 1e6
    ok["probe items without counts are refused"] = _raises(lambda: apply(PROBES["items"]))
    ok["planted bad input (k > n via rate=sharpe, n=1) is refused"] = _raises(lambda: apply(PROBES["items"], rate="sharpe", n=1))
    return report(ok)


def _raises(fn) -> bool:
    try:
        fn()
        return False
    except ValueError:
        return True


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

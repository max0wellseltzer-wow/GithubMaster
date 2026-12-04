"""Ticket 08's free experiment: does a trained scorer beat the counting table (index.synapse) on replay?

    python -I -B cortex_trial.py <repo> [transcripts folder]      default folder: ~/.claude/projects

Both predict each episode from EARLIER episodes only and offer at most 3 targets seen LAW_AT+ times that still exist.
The trained scorer is one logistic unit per target over the prompt's terms plus a bias, trained by SGD on every
earlier episode after each new one. No model call, no network, standard library only. It prints hit@3 for the
table and for three settings of the scorer, in time order and in three shuffled orders. The bar (ticket 08): the
scorer must beat the table's "without common targets" number by more than the table's own spread across the
shuffled orders, with a setting chosen BEFORE looking (three settings are printed so the choice cannot hide).
Result 2026-12-04, cloud container, 57 scored episodes: not beaten (the ticket has the rows).
"""
import math
import random
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve()
G = next(p for p in HERE.parents if (p / "loadout").is_dir())
sys.path.insert(0, str(G / "loadout" / "kits" / "find" / "index" / "index.synapse"))
import synapse as S  # noqa: E402

if len(sys.argv) < 2:
    raise SystemExit(__doc__)
ROOT = Path(sys.argv[1]).resolve()
FOLDER = Path(sys.argv[2]) if len(sys.argv) > 2 else Path.home() / ".claude" / "projects"
K = 3


class Scorer:
    """One logistic unit per target that can be offered (seen LAW_AT+ times), over the prompt's terms plus a bias.
    After each new episode: `passes` SGD passes over every earlier episode, in a shuffled order."""
    def __init__(self, lr=0.3, passes=1, l2=1e-3, seed=1):
        self.w, self.b, self.seen, self.hist = {}, Counter(), Counter(), []
        self.lr, self.passes, self.l2, self.rng = lr, passes, l2, random.Random(seed)

    def score(self, terms, t):
        w = self.w.get(t)
        return self.b[t] + (sum(w.get(x, 0.0) for x in terms) if w else 0.0)

    def learn(self, ep):
        terms = list(dict.fromkeys(ep["terms"]))
        self.hist.append((terms, set(ep["targets"])))
        for t in ep["targets"]:
            self.seen[t] += 1
        targets = [t for t, c in self.seen.items() if c >= S.LAW_AT]
        for _ in range(self.passes):
            order = list(range(len(self.hist)))
            self.rng.shuffle(order)
            for i in order:
                terms_i, pos = self.hist[i]
                step = self.lr / max(1, len(terms_i)) ** 0.5
                for t in targets:
                    z = max(-30.0, min(30.0, self.score(terms_i, t)))
                    g = (1.0 if t in pos else 0.0) - 1 / (1 + math.exp(-z))
                    if abs(g) < 1e-3:
                        continue
                    self.b[t] += self.lr * g * 0.2
                    w = self.w.setdefault(t, {})
                    for x in terms_i:
                        w[x] = w.get(x, 0.0) * (1 - self.l2) + step * g

    def ask(self, terms, k, root):
        terms = list(dict.fromkeys(terms))
        out = []
        for t, c in self.seen.items():
            if c < S.LAW_AT:
                continue
            z = self.score(terms, t)
            if z <= 0:                      # under an even chance: offer nothing, as the table has a floor
                continue
            if not t.startswith("$ ") and not S._is_file(Path(root) / t):
                continue
            out.append((z, t))
        return sorted(out, key=lambda x: (-x[0], x[1]))[:k]


def run(eps, make):
    model, touched, before = make(), Counter(), 0
    total = hit = rare = none = 0
    for ep in eps:
        if ep["targets"]:
            total += 1
            common = {t for t, c in touched.items() if c >= S.LAW_AT and 2 * c > before}
            offered = [t for _, t in model.ask(ep["terms"], K, ROOT)]
            right = [t for t in offered if t in ep["targets"]]
            hit += bool(right)
            rare += any(t not in common for t in right)
            none += not offered
            touched.update(list(ep["targets"]))
            before += 1
        model.learn(ep)
    return total, hit, rare, none


eps = S.episodes_of(S.transcripts_in([FOLDER]), ROOT)
print(f"{len(eps)} episodes with a prompt; median terms {sorted(len(set(e['terms'])) for e in eps)[len(eps)//2]}", flush=True)
orders = [("time order", eps)]
for seed in (11, 22, 33):
    sh = eps[:]
    random.Random(seed).shuffle(sh)
    orders.append((f"shuffled {seed}", sh))
for name, make in (("table", S.Table), ("trained lr.3", lambda: Scorer()), ("trained lr.1 x2", lambda: Scorer(lr=0.1, passes=2)),
                   ("trained lr 1.0", lambda: Scorer(lr=1.0))):
    for oname, order in orders:
        total, hit, rare, none = run(order, make)
        print(f"{name:16} {oname:12} hit@3 {hit}/{total} = {hit/total:.3f}   without common targets {rare}/{total} = {rare/total:.3f}   no offer {none}", flush=True)

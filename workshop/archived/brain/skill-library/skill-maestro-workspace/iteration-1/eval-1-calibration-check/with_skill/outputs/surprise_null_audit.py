"""First step: does tv-lens's surprise scan flag at the rate it claims, on worlds where NOTHING is unusual?

Runs the REAL lens.scan.surprises.tails and lens.features.norms (own_percentile, robust_z) from
C:\\Autotrade\\tv-lens read-only (no bytecode written), on a stub View built from simulated no-edge markets.
Judge audited with self-attacking-referee's audit(): "the scan's own_excess_z >= 2" (one-sided ~2.3% if honest).
Claimed per-cell own-tail rate: 2 * tail_pct / 100 = 2% (tail_pct = 1, lens.toml).
"""
import random
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, r"C:\Autotrade\tv-lens")
sys.path.insert(0, r"C:\Users\Max\.claude\skills\self-attacking-referee\scripts")
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw

from lens import status as S
from lens.features import norms
from lens.scan import surprises
from referee import audit, wilson

N_INST, HIST, WARM = 40, 730, 130          # 730 = own_history_max_bars, min_obs 100 (lens.toml)
T = HIST + WARM
TAIL, XZ = 1.0, 3.0                        # lens.toml [surprises]
FEATS = ["r1", "vol30", "vol7_90", "up20", "skew90", "mom90"]
ALPHA = 0.02275                            # P(N(0,1) >= 2)


def _rets(g, world):
    if world == "iid":
        return g.standard_normal((N_INST, T)) * 0.03
    if world == "t3":
        return g.standard_t(3, (N_INST, T)) * 0.03 / np.sqrt(3)
    if world in ("garch", "factor_garch"):
        def garch(shape):
            z = g.standard_normal(shape)
            h = np.full(shape[0], 1.0)
            out = np.empty(shape)
            for t in range(shape[1]):
                out[:, t] = np.sqrt(h) * z[:, t]
                h = 0.05 + 0.10 * out[:, t] ** 2 + 0.85 * h
            return out * 0.03 / np.sqrt(0.05 / 0.05)
        if world == "garch":
            return garch((N_INST, T))
        m = garch((1, T))
        e = garch((N_INST, T))
        return 0.75 * m + np.sqrt(1 - 0.75 ** 2) * e        # pairwise corr ~0.56, crypto-like
    raise ValueError(world)


def _features(r):
    nan = lambda k: np.full((N_INST, k), np.nan)
    sd = lambda w: np.concatenate([nan(w - 1), sw(r, w, axis=1).std(axis=2)], axis=1)
    def skew(w):
        x = sw(r, w, axis=1)
        d = x - x.mean(axis=2, keepdims=True)
        s = (d ** 3).mean(axis=2) / (d ** 2).mean(axis=2) ** 1.5
        return np.concatenate([nan(w - 1), s], axis=1)
    up = np.concatenate([nan(19), (sw(r, 20, axis=1) > 0).mean(axis=2) * 100], axis=1)
    mom = np.concatenate([nan(89), sw(r, 90, axis=1).sum(axis=2)], axis=1)
    return {"r1": r, "vol30": sd(30), "vol7_90": sd(7) / sd(90), "up20": up, "skew90": skew(90), "mom90": mom}


class StubView:
    """The two things tails() reads: .features and .cell(inst, fid). Cells computed by the real norms."""
    def __init__(self, f):
        self.features = [{"id": k, "family": "x", "series": True, "pctl": True, "xs": True, "label": False}
                         for k in FEATS]
        self.ids = [f"I{i:02d}" for i in range(N_INST)]
        self.cells = {}
        for k in FEATS:
            vals = {self.ids[i]: float(f[k][i, -1]) for i in range(N_INST)}
            z, zs, _ = norms.robust_z(vals, self.ids)
            for i, inst in enumerate(self.ids):
                p, ps = norms.own_percentile(f[k][i], HIST, 100)
                self.cells[(inst, k)] = {"s": S.OK, "v": vals[inst], "p": p, "ps": ps,
                                         "xz": z.get(inst) if zs == S.OK else None,
                                         "xzs": zs}

    def cell(self, inst, fid):
        return self.cells[(inst, fid)]


def world(name, plant=0):
    def make(rng: random.Random):
        g = np.random.default_rng(rng.getrandbits(32))
        r = _rets(g, name)
        if plant:                                             # alt world: `plant` instruments get a 5-sd move today
            r[:plant, -1] = 5 * r[:plant, :-1].std(axis=1) * np.sign(g.standard_normal(plant))
        v = StubView(_features(r))
        rows, st = surprises.tails(v, v.ids, TAIL, XZ)
        per_feat = {k: sum(1 for i in v.ids if v.cells[(i, k)]["ps"] == S.OK and
                           (v.cells[(i, k)]["p"] <= TAIL or v.cells[(i, k)]["p"] >= 100 - TAIL)) for k in FEATS}
        return {"st": st, "per_feat": per_feat}
    return make


def main(trials=300, seed=20261018):
    print(f"no-edge worlds, {N_INST} instruments x {len(FEATS)} features, {trials} trials each, seed {seed}")
    print(f"claimed own-tail rate per cell {2 * TAIL:.2f}%; judge = own_excess_z >= 2 (honest rate {ALPHA:.2%})\n")
    for name in ("iid", "t3", "garch", "factor_garch"):
        rng = random.Random(seed)
        samples = [world(name)(rng) for _ in range(trials)]
        cells = sum(s["st"]["cells_own"] for s in samples)
        hits = sum(s["st"]["own_tails"] for s in samples)
        zs = np.array([s["st"]["own_excess_z"] for s in samples])
        xs_cells = sum(s["st"]["cells_xs"] for s in samples)
        xs_hits = sum(s["st"]["xs_tails"] for s in samples)
        lo, hi = wilson(hits, cells)
        z2 = int((zs >= 2).sum()); z2lo, z2hi = wilson(z2, trials)
        print(f"[{name}] own-tail rate {hits / cells:.3%} (Wilson95 {lo:.3%}-{hi:.3%}) on {cells} cells")
        print(f"   own_excess_z: mean {zs.mean():+.2f}, sd {zs.std(ddof=1):.2f} (honest: 0, 1); "
              f"z>=2 in {z2}/{trials} = {z2 / trials:.1%} (Wilson95 {z2lo:.1%}-{z2hi:.1%}); "
              f"z>=3 in {(zs >= 3).mean():.1%}; max z {zs.max():+.1f}")
        print(f"   peer |xz|>=3 rate {xs_hits / xs_cells:.3%} per cell (no chance line is printed for it)")
        pf = {k: sum(s["per_feat"][k] for s in samples) / (trials * N_INST) for k in FEATS}
        print("   per feature own-tail rate: " + ", ".join(f"{k} {v:.2%}" for k, v in pf.items()))
    print("\nreferee audit of the judge 'own_excess_z >= 2 means excess surprises' (alt = 3 instruments, 5-sd move today):")
    judge = lambda s: s["st"]["own_excess_z"] >= 2
    for name in ("iid", "factor_garch"):
        a = audit(judge, world(name), world(name, plant=3), trials=200, alpha=ALPHA, seed=7)
        print(f"   [{name}] " + a.line())


if __name__ == "__main__":
    main()

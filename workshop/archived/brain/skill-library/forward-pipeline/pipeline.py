"""pipeline - a pre-registered forward test, end to end (backs the forward-pipeline skill).

register (frozen spec + sha256, via pre-register's freeze) -> log predictions forward only (forward-score's
Ledger refuses backdating) -> record outcomes once each -> score (look-ahead predictions excluded) -> Wald SPRT
per signal on the hit sequence (sprt-sequential) -> Benjamini-Hochberg across signals when there are several
(fdr-control) -> one recommendation per signal. Imports the sibling tools; copies none. Paper-only research.

Storage is a directory you pass in (JSON lines): ledger.jsonl (forward-score format), outcomes.jsonl, and
specs/<signal>.json (the frozen spec whose hash is in the ledger). Predictions are probabilities in [0, 1];
outcomes are 0/1. A "hit" = the prediction is on the right side of 0.5.

    from pipeline import Pipeline
    P = Pipeline("fwd")
    P.register("sig", {"idea": "...", "p0": 0.5, "p1": 0.6, "alpha": 0.05, "beta": 0.2, "max_n": 2000}, t=100)
    P.log("sig", asof=110, target="m1", value=0.7)
    P.outcome("m1", 1, t_known=150)
    P.evaluate(q=0.10)   # -> {signal: {n, n_scored, status, p_value, discovery, brier, recommendation}}
    python pipeline.py --selftest
"""
from __future__ import annotations

import json
import math
import random
import shutil
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True                      # importing a sibling must not leave __pycache__ in its folder
SK = Path(__file__).resolve().parents[1]
for _s in ("pre-register", "forward-score", "sprt-sequential", "fdr-control"):
    sys.path.insert(0, str(SK / _s))

from prereg import freeze                            # noqa: E402
from forward_ledger import Ledger                    # noqa: E402
from sprt import BernoulliSPRT                       # noqa: E402
from fdr import benjamini_hochberg                   # noqa: E402

SPRT_KEYS = ("p0", "p1", "alpha", "beta", "max_n")


def _binom_tail(k, n, p0):
    """One-sided P(X >= k | n, p0), in log space so large n cannot overflow."""
    if n == 0:
        return 1.0
    lg = math.lgamma
    terms = [lg(n + 1) - lg(i + 1) - lg(n - i + 1) + i * math.log(p0) + (n - i) * math.log1p(-p0)
             for i in range(k, n + 1)]
    m = max(terms)
    return min(1.0, math.exp(m) * sum(math.exp(t - m) for t in terms))


class Pipeline:
    def __init__(self, store_dir):
        self.dir = Path(store_dir)
        (self.dir / "specs").mkdir(parents=True, exist_ok=True)
        self.ledger = Ledger(self.dir / "ledger.jsonl")
        self.out_path = self.dir / "outcomes.jsonl"

    def _jsonl(self, path):
        if not path.exists():
            return []
        return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]

    def _spec_path(self, signal):
        return self.dir / "specs" / f"{signal}.json"

    def register(self, signal, spec: dict, t) -> str:
        missing = [k for k in SPRT_KEYS if k not in spec]
        if missing:
            raise ValueError(f"spec needs the stopping rule up front: missing {missing}")
        BernoulliSPRT(spec["p0"], spec["p1"], spec["alpha"], spec["beta"], spec["max_n"])   # validates
        if self.ledger.registration(signal):
            raise ValueError(f"{signal} already registered (a new idea is a new registration)")
        p = self._spec_path(signal)
        p.write_text(json.dumps(spec, sort_keys=True, indent=1), encoding="utf-8")
        h = "sha256:" + freeze([str(p)])
        self.ledger.register(signal, h, t)
        return h

    def log(self, signal, asof, target, value):
        if not 0.0 <= float(value) <= 1.0:
            raise ValueError("prediction must be a probability in [0, 1]")
        self.ledger.log(signal, asof, target, float(value))

    def outcome(self, target, value, t_known):
        if value not in (0, 1):
            raise ValueError("outcome must be 0 or 1")
        if any(r["target"] == target for r in self._jsonl(self.out_path)):
            raise ValueError(f"outcome for {target} already recorded (outcomes are never revised)")
        with self.out_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"target": target, "value": value, "t_known": t_known}) + "\n")

    def _spec(self, signal, reg):
        p = self._spec_path(signal)
        if not p.exists() or "sha256:" + freeze([str(p)]) != reg["prereg_hash"]:
            raise ValueError(f"{signal}: frozen spec missing or changed after registration - refuse to score")
        return json.loads(p.read_text(encoding="utf-8"))

    def evaluate(self, q=0.10) -> dict:
        outcomes = {r["target"]: (r["value"], r["t_known"]) for r in self._jsonl(self.out_path)}
        rows = self._jsonl(self.ledger.path)
        regs = [r for r in rows if r["kind"] == "register"]
        res = {}
        for reg in regs:
            sig = reg["signal"]
            spec = self._spec(sig, reg)
            sc = self.ledger.score(sig, outcomes)
            preds = sorted((r for r in rows if r["kind"] == "pred" and r["signal"] == sig
                            and r["target"] in outcomes and r["asof"] < outcomes[r["target"]][1]),
                           key=lambda r: r["asof"])
            hits = [(p["value"] >= 0.5) == (outcomes[p["target"]][0] >= 0.5) for p in preds]
            t = BernoulliSPRT(*(spec[k] for k in SPRT_KEYS))
            for h in hits:
                if t.update(h) != "continue":
                    break
            k = sum(hits[:t.n])
            res[sig] = {"n": t.n, "n_scored": sc["n_scored"], "n_excluded_lookahead": sc["n_excluded_lookahead"],
                        "hits": k, "status": t.decision, "p_value": _binom_tail(k, t.n, spec["p0"]),
                        "brier": sc["brier"], "alpha": spec["alpha"]}
        sigs = list(res)
        if len(sigs) > 1:
            disc = benjamini_hochberg([res[s]["p_value"] for s in sigs], q=q)
            how = f"BH q={q} over {len(sigs)} signals"
        else:
            disc = [res[s]["p_value"] <= res[s]["alpha"] for s in sigs]
            how = "single signal, p <= alpha"
        for s, d in zip(sigs, disc):
            r = res[s]
            r["discovery"] = bool(d)
            st = r["status"]
            if st == "accept_h1" and d:
                r["recommendation"] = f"PROMOTE to paper tracking: SPRT accepted the edge and it survives {how}"
            elif st == "accept_h1":
                r["recommendation"] = f"HOLD: SPRT accepted but it fails {how} - keep logging"
            elif st == "accept_h0":
                r["recommendation"] = "RETIRE: SPRT accepted no edge"
            elif st == "inconclusive":
                r["recommendation"] = "STOP: hit max_n with no decision - treat as no proven edge"
            else:
                r["recommendation"] = f"KEEP LOGGING: {r['n']} scored so far, no boundary crossed"
        return res


# -------------------------------------------------------------------- selftest
def _selftest() -> bool:
    rng = random.Random("pipeline/selftest")
    root = tempfile.mkdtemp(prefix="pipeline-selftest-")
    ok = {}
    try:
        P = Pipeline(root)
        spec = {"p0": 0.5, "p1": 0.65, "alpha": 0.05, "beta": 0.2, "max_n": 1000}
        h = P.register("edge", dict(spec, idea="planted 70% hit rate"), t=0)
        P.register("null", dict(spec, idea="coin flip"), t=0)
        ok["register: ledger hash == prereg.freeze of the frozen spec"] = (
            P.ledger.registration("edge")["prereg_hash"] == h == "sha256:" + freeze([str(P._spec_path("edge"))]))
        try:
            P.register("edge", spec, t=5)
            ok["second registration of same signal refused"] = False
        except ValueError:
            ok["second registration of same signal refused"] = True
        try:
            P.log("edge", asof=-1, target="x", value=0.9)
            ok["planted backdated prediction refused"] = False
        except ValueError:
            ok["planted backdated prediction refused"] = True
        for i in range(300):
            tgt, y = f"m{i}", rng.random() < 0.5
            P.log("edge", asof=10 + i, target=tgt, value=(0.8 if y else 0.2) if rng.random() < 0.7 else
                  (0.2 if y else 0.8))
            P.log("null", asof=10 + i, target=tgt, value=rng.choice((0.2, 0.8)))
            P.outcome(tgt, int(y), t_known=11 + i)
        P.log("edge", asof=10_000, target="m3", value=0.9)          # after m3 was known: look-ahead
        r = P.evaluate(q=0.10)
        e, nl = r["edge"], r["null"]
        ok["edge signal: SPRT accept_h1, BH discovery, PROMOTE"] = (
            e["status"] == "accept_h1" and e["discovery"] and e["recommendation"].startswith("PROMOTE"))
        ok["null signal: never accepted as an edge"] = nl["status"] != "accept_h1" and not nl["discovery"]
        ok["look-ahead prediction excluded from scoring"] = e["n_excluded_lookahead"] == 1 and e["n_scored"] == 300
        try:
            P.outcome("m0", 0, t_known=99)
            ok["outcome revision refused"] = False
        except ValueError:
            ok["outcome revision refused"] = True
        sp = P._spec_path("null")
        sp.write_text(sp.read_text(encoding="utf-8").replace("0.65", "0.6"), encoding="utf-8")
        try:
            P.evaluate()
            ok["planted spec edit after registration: refuse to score"] = False
        except ValueError:
            ok["planted spec edit after registration: refuse to score"] = True
    finally:
        shutil.rmtree(root, ignore_errors=True)
    for name, passed in ok.items():
        print(("PASS " if passed else "FAIL ") + name)
    good = all(ok.values())
    print(f"{sum(ok.values())}/{len(ok)} checks passed")
    return good


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

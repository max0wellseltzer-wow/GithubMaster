---
name: forward-pipeline
description: Use this whenever Max wants to forward-test one or more signals honestly end to end - register a frozen spec with a hash, log predictions as they arrive with no backdating, score outcomes, stop with SPRT instead of peeking, and correct across signals with BH - and get one plain recommendation per signal. Combines pre-register, forward-score, sprt-sequential and fdr-control.
---

# forward-pipeline

A forward test is only worth something if the spec was frozen first, no prediction was dated after its answer, the stopping rule was fixed up front, and testing several signals did not buy a lucky winner. `Pipeline` chains the four sibling tools that each enforce one of those, so a whole forward test is a handful of calls. It imports their code and copies none.

## The tool (ships with this skill)

`pipeline.py` - stdlib plus the sibling tools `prereg.py`, `forward_ledger.py`, `sprt.py` and `fdr.py`, found relative to the file. Selftest 8/8.

```
from pipeline import Pipeline
P = Pipeline("fwd")      # storage dir: ledger.jsonl, outcomes.jsonl, specs/<signal>.json
P.register("sig", {"idea": "...", "p0": 0.5, "p1": 0.6, "alpha": 0.05, "beta": 0.2, "max_n": 2000}, t=100)
P.log("sig", asof=110, target="m1", value=0.7)     # probability in [0, 1]; asof before registration is refused
P.outcome("m1", 1, t_known=150)                      # 0/1, recorded once, never revised
P.evaluate(q=0.10)
# -> {sig: {n, n_scored, n_excluded_lookahead, hits, status, p_value, discovery, brier, recommendation}}
python pipeline.py --selftest
```

- **status** is the SPRT result on the hit sequence (a hit = the prediction is on the right side of 0.5): `continue`, `accept_h1`, `accept_h0` or `inconclusive` (hit `max_n`).
- **discovery** uses BH at `q` across all registered signals when there are several; with one signal it is `p <= alpha`.
- **recommendation** is one of PROMOTE (to paper tracking), HOLD (SPRT says edge, BH says no), RETIRE, STOP, or KEEP LOGGING.
- A spec file that changed after registration makes `evaluate` refuse to score.

## Uses and limits

Paper-only research: PROMOTE means "track it on paper", never "trade it". Limits:
- The spec hash is stored in the same directory as the spec. It catches accidental edits, not a determined forger. For proof against git history use `prereg.py check`.
- `p_value` is an exact one-sided binomial test on the SPRT's observations. After sequential stopping it is approximate, so treat BH as a guard against the many-signals problem, not as an exact error rate.
- Each `log` call re-reads the JSONL ledger, so cost grows with ledger size. That is fine for thousands of rows, not millions.
- Only binary outcomes are supported. For continuous returns use `GaussianSPRT` from sprt-sequential directly.

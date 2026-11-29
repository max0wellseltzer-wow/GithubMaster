---
name: forward-score
description: The only honest path out of EXPLORE - register a frozen signal with a pre-reg hash, log timestamped predictions going FORWARD only (anti-backdating enforced at write-time and score-time), and score them out-of-sample against a ground-truth store, never ad-hoc numbers. Use whenever an in-sample result looks real and you are tempted to trust or act on it, whenever Max says "is it real", forward test, out of sample, track record, promote, or believe it, and before any EXPLORE finding is treated as a live edge. Second half of the honest-research series (pairs with pre-register).
---

# forward-score

In-sample is never promotion. A backtest number is a lead. The only way a signal earns belief is to predict things that had not happened yet and be right about them.

## The three steps (and nothing skips them)

1. **register(signal_id, prereg_hash, universe, horizon, kind).** Freeze the signal with a hash of its frozen spec/code. After this instant, nothing about the signal may change - a new idea is a new registration, not an edit.
2. **log_prediction(signal, asof, target, value).** Log timestamped predictions FORWARD only. Anti-backdating is enforced two ways and you rely on both:
   - *write-time*: you cannot log a prediction dated before the signal was registered;
   - *score-time*: you cannot score a prediction against an outcome that was already known at the prediction's timestamp.
3. **score(signal, outcomes).** Score out-of-sample only, against ground truth read from the settlement/truth store - never against numbers typed in by hand.

## Tools in this workspace

- `experiments/forward_scorer.py` - `register` / `log_prediction` / `score` / `set_forward_dir`.
- `experiments/settlement_truth_store.py` - the versioned ground-truth store every score is measured against (`build_store` / `load_store`).
- `experiments/nerve_center.py` - `register_signal` / `score_against_truth` wire the two together; `score_against_truth` reads realized outcomes ONLY from the store.
- Registry: `experiments/forward/registry.jsonl`.

## Hard rules

- No backdating, ever. A prediction's value is its timestamp plus the frozen signal - not what you wish you had logged.
- A signal is believed only after real forward time passes and the OOS score clears. The EXPLORE number does not count toward it.
- Ground truth comes only from the store; if the outcome is not in the store, it is not scored yet.
- Going live is a separate, explicit human decision with a size and a loss cap (D22) - never automatic, never implied by a good score.

## Proof it works (this workspace, 2026-10-13)

The one replicated edge (trend-following vol-targeted drawdown control on crypto: max-drawdown cut ~38%, Sharpe 0.7->1.1, beat 99-100% of random-timing nulls) was NOT promoted on its in-sample strength. It was registered as `crypto_trend_voltarget_v1` (prereg_hash sha256:371bd350...) in `experiments/forward/registry.jsonl` to begin a forward OOS track record. Nothing else is believed.

## The tool (ships with this skill)

```
from forward_ledger import Ledger
L = Ledger("forward.jsonl"); L.register("sig", "sha256:...", t=100)
L.log("sig", asof=110, target="m1", value=0.7)     # refused if dated before registration
L.score("sig", {"m1": (1.0, 150)})                 # only predictions made before the outcome was known
python forward_ledger.py --selftest                # 6/6
```
`forward_ledger.py` is the portable version of this discipline for any project: a JSONL ledger that refuses backdated writes, refuses re-registering a frozen signal, and excludes look-ahead predictions at score time (Brier score). Inside the Autotrade repo, `experiments/forward_scorer.py` remains the in-repo tool.

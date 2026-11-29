---
name: markov-chain
description: Fit a discrete Markov chain to a state sequence - transition matrix (with optional Laplace smoothing), steady-state distribution (linear solve or power iteration), n-step probabilities, expected hitting times and mean recurrence times - and test whether the next state really depends on the current one with a chi-square statistic against a shuffled-sequence null. Use this whenever Max has a sequence of labels (regimes, up/down/flat days, signal states, win/loss streaks, order-book states) and asks "what usually comes next?", "how long until it reaches state X?", "how often is it in each state long-run?", "is this sticky or just random?", or wants to turn a regime labeling into transition probabilities. Pairs with hmm-regimes, changepoint, signal-nulls, bootstrap-ci and walk-forward-split.
---

# markov-chain

A Markov chain says the next state depends only on the current one. Given a sequence of labels, this tool counts transitions to estimate the matrix P, then derives what P implies: the long-run share of time in each state, the chance of being in state j after n steps, the expected number of steps to reach a state, and the expected time to return to it. Before any of that, it checks whether there is a chain to find. A shuffle keeps the state frequencies but destroys the order, and if the real transition table does not beat its shuffles, "state X tends to follow state Y" is noise.

## The tool (ships with this skill)

`markov_chain.py` - pure stdlib, selftest 9/9:

```
from markov_chain import estimate, steady_state, n_step, hitting_times, mean_recurrence, independence_test
est = estimate(labels, alpha=1.0)            # {states, P, counts, empty_rows}
pi  = steady_state(est["P"])                 # pi = pi P ; method="power" also available
n_step(est["P"], 5); hitting_times(est["P"], target=0); mean_recurrence(est["P"], 0)
independence_test(labels, shuffles=499, seed=0)   # {chi2, df, p_value, null_median}
python markov_chain.py states.txt --alpha 1 --shuffles 499 --nstep 5
python markov_chain.py --selftest            # recovers a 3-state P within 0.0063; iid p=0.155, sticky chain p=0.005
```

- `alpha`: Laplace pseudo-count added to every transition cell, so a transition you never saw gets a small probability instead of zero. With `alpha=0`, a state that never leaves is set uniform and listed in `empty_rows`, not hidden.
- `validate(P)` rejects any matrix whose rows do not sum to 1, that has negative entries, or that is not square. Every function that takes P calls it.

## Uses and limits

- The Markov assumption is a choice, not a finding. A significant independence test shows that order matters. It does not show that one step of memory is enough, and higher-order dependence and changing regimes both break the model. Check stability by estimating P on separate walk-forward-split folds.
- The shuffle p-value is limited by its resolution, 1/(shuffles+1). Labels that came from thresholding the same data you test inherit that selection, so define states before looking. If you tried many labelings, count every one you tried (signal-nulls).
- Steady-state, hitting-time and recurrence results assume one communicating class. On a reducible chain the linear solve raises an error rather than returning a misleading answer.
- For trading, this is paper-only research. Transition probabilities are not an edge until they survive costs and an out-of-sample forward check.

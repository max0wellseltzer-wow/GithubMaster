"""walk_forward - time-ordered train/test splits that cannot leak the future (backs walk-forward-split).

Ordinary k-fold cross-validation shuffles time, so the model trains on the future and the backtest lies. Even
time-ordered folds leak when labels look ahead: a training sample at t whose label is the return over [t, t+h]
overlaps a test block that starts before t+h. This builds the two honest schemes from Lopez de Prado:
  * walk_forward()  - train on a window strictly BEFORE each test window, rolling or expanding.
  * purged_kfold()  - contiguous test folds; PURGE training samples whose label window overlaps the test fold,
                      and EMBARGO a gap of samples right after it (serial correlation bleeds forward).
and check_leakage(), which proves a split set leaks nothing given the label horizon. Indices only - pure stdlib,
works with any data you index into.

    from walk_forward import walk_forward, purged_kfold, check_leakage
    for train, test in purged_kfold(n=1000, k=5, horizon=10, embargo=5): ...
    check_leakage(splits, horizon=10)       # [] means clean
    python walk_forward.py --selftest
"""
from __future__ import annotations

import sys


def walk_forward(n: int, train_size: int, test_size: int, step: int = None, expanding: bool = False,
                 gap: int = 0, reverse: bool = False) -> list:
    """Rolling (or expanding) splits: train is always strictly before test, separated by `gap` samples
    (set gap >= the label horizon so a training label can't reach into the test window).
    reverse=True mirrors time (inverse, 2026-10-16): train on LATER data, test on EARLIER data, with the same gap
    between them; check it with check_reverse_leakage."""
    if reverse:
        return [(sorted(n - 1 - i for i in tr), sorted(n - 1 - i for i in te))
                for tr, te in walk_forward(n, train_size, test_size, step, expanding, gap)]
    if min(n, train_size, test_size) <= 0 or gap < 0:
        raise ValueError("n, train_size and test_size must be positive; gap >= 0")
    step = step or test_size
    splits = []
    start = 0
    while True:
        tr_end = start + train_size
        te_start = tr_end + gap
        te_end = te_start + test_size
        if te_end > n:
            break
        tr_start = 0 if expanding else start
        splits.append((list(range(tr_start, tr_end)), list(range(te_start, te_end))))
        start += step
    return splits


def purged_kfold(n: int, k: int, horizon: int = 0, embargo: int = 0) -> list:
    """k contiguous test folds. Training = everything else MINUS (a) samples i whose label window [i, i+horizon]
    overlaps the test fold (purge) and (b) the `embargo` samples right after the test fold."""
    if k < 2 or k > n or horizon < 0 or embargo < 0:
        raise ValueError("need 2 <= k <= n, horizon >= 0, embargo >= 0")
    bounds = [round(i * n / k) for i in range(k + 1)]
    splits = []
    for f in range(k):
        t0, t1 = bounds[f], bounds[f + 1]            # test = [t0, t1)
        test = list(range(t0, t1))
        train = [i for i in range(n)
                 if not (t0 - horizon <= i < t1)     # purge: label [i, i+h] would overlap [t0, t1)
                 and not (t1 <= i < t1 + embargo)]   # embargo after the fold
        splits.append((train, test))
    return splits


def check_leakage(splits, horizon: int = 0) -> list:
    """Return every (fold, train_index) whose label window [i, i+horizon] overlaps that fold's test indices."""
    leaks = []
    for f, (train, test) in enumerate(splits):
        if not test:
            continue
        lo, hi = min(test), max(test)
        for i in train:
            if i <= hi and i + horizon >= lo:
                leaks.append((f, i))
    return leaks


def check_reverse_leakage(splits, horizon: int = 0) -> list:
    """For train-AFTER-test splits: every (fold, train_index) that a test label window [j, j+horizon] reaches
    (the test outcome would contain bars the model trained on) or that sits inside the test span."""
    leaks = []
    for f, (train, test) in enumerate(splits):
        if not test:
            continue
        lo, hi = min(test), max(test)
        leaks += [(f, i) for i in train if lo <= i <= hi + horizon]
    return leaks


def _selftest() -> bool:
    ok = {}
    wf = walk_forward(100, train_size=40, test_size=10)
    ok["walk-forward: every train window ends before its test window"] = all(max(tr) < min(te) for tr, te in wf)
    ex = walk_forward(100, 40, 10, expanding=True)
    ok["expanding windows grow and always start at 0"] = (all(tr[0] == 0 for tr, _ in ex)
                                                         and len(ex[-1][0]) > len(ex[0][0]))
    pk = purged_kfold(200, k=5, horizon=8, embargo=4)
    ok["purged k-fold leaks nothing at the label horizon"] = (check_leakage(pk, horizon=8) == [])
    ok["every index is tested exactly once across folds"] = (sorted(i for _, te in pk for i in te) == list(range(200)))
    naive = purged_kfold(200, k=5, horizon=0, embargo=0)      # plain time-ordered k-fold, no purge
    ok["plain k-fold DOES leak once labels look ahead (check catches it)"] = (len(check_leakage(naive, horizon=8)) > 0)
    ok["walk-forward with no gap leaks at horizon 5; a gap of 5 fixes it"] = (
        len(check_leakage(walk_forward(100, 40, 10), 5)) > 0 and
        check_leakage(walk_forward(100, 40, 10, gap=5), 5) == [])
    bad = False
    try:
        purged_kfold(10, k=1)
    except ValueError:
        bad = True
    ok["invalid parameters are rejected"] = bad
    rv = walk_forward(100, 40, 10, gap=5, reverse=True)
    ok["reverse=True: every train window starts after its test window; gap 5 leaks nothing at horizon 5, gap 0 does"] = (
        len(rv) == len(walk_forward(100, 40, 10, gap=5)) and all(min(tr) > max(te) for tr, te in rv)
        and check_reverse_leakage(rv, 5) == [] and len(check_reverse_leakage(walk_forward(100, 40, 10, reverse=True), 5)) > 0)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

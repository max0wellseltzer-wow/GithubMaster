"""Purged walk-forward ranges. Usage: splits.py BARS FOLDS HORIZON LOOKBACK | splits.py selftest"""
import sys
def splits(bars, folds, horizon, lookback):
    size = bars // (folds + 1)
    out = []
    for k in range(1, folds + 1):
        start, end = k * size, (k + 1) * size if k < folds else bars
        out.append(((0, max(0, start - horizon - lookback)), (start, end)))
    return out
a = sys.argv[1:]
if a == ["selftest"]:
    s = splits(1000, 4, 5, 200)
    assert all(tr[1] <= te[0] - 205 or tr[1] == 0 for tr, te in s) and s[-1][1][1] == 1000 and len(s) == 4
    print("selftest passed")
else:
    for tr, te in splits(*[int(x) for x in a[:4]]):
        print(f"train {tr[0]}..{tr[1]}  test {te[0]}..{te[1]}" + ("  (no training data)" if tr[1] == 0 else ""))

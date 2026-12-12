"""lightcone - nothing outside a value's past light cone may affect it (backs the light-cone skill).

In physics an event can only be influenced by events inside its past light cone. In a data pipeline, a value
computed for time t may only use inputs that were AVAILABLE by t. Two checks:

  probe(f, series)   causality probe for any per-index function (indicator, feature, smoother): rewrite the
                     future after each cut point k and confirm outputs at indices <= k do not change. A centred
                     moving average, a full-sample z-score or a forward fill from the future all fail.
  audit(values, available_at, lag=0)
                     record-level audit: each value {id, t, inputs:[ids]} must use only inputs whose available_at
                     <= t - lag. Lists every violation with the offending input and by how much it was early.

    from lightcone import probe, audit
    probe(lambda x: my_indicator(x), prices)      # -> {causal, violations:[{cut, first_changed_index}], cuts}
    audit(values, {"bar_2026-10-14": t1, ...}, lag=0)
    python lightcone.py --selftest
"""
from __future__ import annotations

import math
import random
import sys


def _same(a, b, tol):
    if a is None or b is None:
        return a is b
    if isinstance(a, float) and isinstance(b, float) and math.isnan(a) and math.isnan(b):
        return True
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))


def probe(f, series, cuts=None, tol=1e-12, seed="lightcone/probe") -> dict:
    """f(list) -> list of the same length. For each cut k, replace series[k+1:] with different values and
    require f's outputs at 0..k to be unchanged."""
    x = list(series)
    n = len(x)
    if n < 4:
        raise ValueError("need at least 4 points to probe causality")
    base = f(x)
    if len(base) != n:
        raise ValueError("f must return one output per input index")
    rng = random.Random(seed)
    cuts = cuts or sorted({n // 4, n // 2, (3 * n) // 4, n - 2})
    scale = (max(x) - min(x)) or 1.0
    viol = []
    for k in cuts:
        alt = x[:k + 1] + [v + scale * (3 + rng.random()) * (1 if rng.random() < .5 else -1) for v in x[k + 1:]]
        out = f(alt)
        for i in range(k + 1):
            if not _same(base[i], out[i], tol):
                viol.append({"cut": k, "first_changed_index": i, "was": base[i], "now": out[i]})
                break
    return {"causal": not viol, "violations": viol, "cuts": cuts}


def audit(values, available_at: dict, lag=0) -> dict:
    """values: [{"id", "t", "inputs": [input ids]}]; available_at: {input id: time it became available}."""
    viol, unknown = [], []
    for v in values:
        for i in v.get("inputs", []):
            if i not in available_at:
                unknown.append({"value": v["id"], "input": i})
                continue
            early = available_at[i] - (v["t"] - lag)
            if early > 0:
                viol.append({"value": v["id"], "t": v["t"], "input": i, "available_at": available_at[i],
                             "used_early_by": early})
    return {"clean": not viol and not unknown, "violations": viol, "unknown_inputs": unknown,
            "checked": sum(len(v.get("inputs", [])) for v in values)}


def _selftest() -> bool:
    ok = {}
    rng = random.Random("lightcone/selftest")
    x = [100.0]
    for _ in range(199):
        x.append(x[-1] * math.exp(rng.gauss(0, .01)))

    def trailing_ma(s, w=10):
        return [None if i < w - 1 else sum(s[i - w + 1:i + 1]) / w for i in range(len(s))]

    def centred_ma(s, w=5):
        return [None if i < w or i + w >= len(s) else sum(s[i - w:i + w + 1]) / (2 * w + 1) for i in range(len(s))]

    def full_z(s):
        m = sum(s) / len(s)
        sd = (sum((v - m) ** 2 for v in s) / len(s)) ** .5
        return [(v - m) / sd for v in s]

    def ewma(s, a=.1):
        out, m = [], None
        for v in s:
            m = v if m is None else (1 - a) * m + a * v
            out.append(m)
        return out
    ok["a trailing moving average is causal"] = probe(trailing_ma, x)["causal"]
    ok["an EWMA is causal"] = probe(ewma, x)["causal"]
    pc = probe(centred_ma, x)
    ok["planted look-ahead: a centred moving average is caught, at the index just before the cut"] = (
        not pc["causal"] and pc["violations"][0]["first_changed_index"] >= pc["violations"][0]["cut"] - 5)
    ok["planted look-ahead: a full-sample z-score is caught at index 0"] = (
        probe(full_z, x)["violations"][0]["first_changed_index"] == 0)
    vals = [{"id": "sig_d14", "t": 14, "inputs": ["bar_d13", "bar_d14"]},
            {"id": "sig_d15", "t": 15, "inputs": ["bar_d15", "bar_d16"]}]
    au = audit(vals, {"bar_d13": 13, "bar_d14": 14, "bar_d15": 15, "bar_d16": 16})
    ok["record audit names the input used before it existed, and by how much"] = (
        len(au["violations"]) == 1 and au["violations"][0]["input"] == "bar_d16" and au["violations"][0]["used_early_by"] == 1)
    ok["a publication lag makes a same-time input illegal"] = len(audit(vals[:1], {"bar_d13": 13, "bar_d14": 14},
                                                                       lag=1)["violations"]) == 1
    try:
        probe(lambda s: s[:-1], x)
        ok["planted bad input (output length differs) is rejected"] = False
    except ValueError:
        ok["planted bad input (output length differs) is rejected"] = True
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

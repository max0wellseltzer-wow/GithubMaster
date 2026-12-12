"""E34 / E34b (PREREG Amendment 14): the stability ensemble on DEV. Writes results_e34.json."""
import json
import math
import re
import sys
from pathlib import Path

sys.argv = [sys.argv[0]]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_experiments as B  # noqa: E402

TAIL = " The weather in Ohio was mild today and the cat slept on the porch."


def parts(task: str) -> list[str]:
    ps = [x.strip() for x in re.split(r"(?<=[.?!])\s+|\n+", task) if x.strip()]
    if len(ps) >= 2:
        return ps
    w = task.split()
    k = max(1, math.ceil(len(w) / 3))
    return [" ".join(w[i:i + k]) for i in range(0, len(w), k)]


def stability(task: str) -> tuple[list[str], dict[str, float]]:
    full = B.maestro_top(B.L, task, 6)
    ps = parts(task)
    variants = [" ".join(ps[:i] + ps[i + 1:]) for i in range(min(4, len(ps)))] if len(ps) > 1 else []
    tops = [set(B.maestro_top(B.L, v, 6)) for v in variants if v.strip()]
    st = {n: (sum(n in t for t in tops) / len(tops) if tops else 1.0) for n in full}
    return full, st


def fisher_one_sided(a: int, b: int, c: int, d: int) -> float:
    """P(X >= a) for the 2x2 table [[a, b], [c, d]] with fixed margins (hypergeometric)."""
    n1, n2, k = a + b, c + d, a + c
    tot = math.comb(n1 + n2, k)
    return sum(math.comb(n1, x) * math.comb(n2, k - x) for x in range(a, min(n1, k) + 1)) / tot


sg = sb = ug = ub = 0
surv = 0
for p, good in B.DEV:
    full, st = stability(p)
    for n in full:
        if st[n] >= 0.75:
            sg += n in good
            sb += n not in good
        else:
            ug += n in good
            ub += n not in good
    stable = [n for n in full if st[n] >= 0.75]
    noisy_full, noisy_st = stability(p + TAIL)
    noisy_stable = [n for n in noisy_full if noisy_st[n] >= 0.75]
    surv += bool(stable[:1] and noisy_stable[:1] and stable[0] == noisy_stable[0])
ps_, pu = sg / max(1, sg + sb), ug / max(1, ug + ub)
pval = fisher_one_sided(sg, sb, ug, ub)
ok = ps_ > pu and pval < 0.05
out = {"E34": "PASS" if ok else "FAIL", "stable": f"{sg}/{sg + sb} good ({ps_:.3f})",
       "unstable": f"{ug}/{ug + ub} good ({pu:.3f})", "fisher_one_sided_p": round(pval, 4),
       "E34b_top_stable_pick_survives_offtopic": f"{surv}/{len(B.DEV)}", "E06_raw_top1_unchanged": "23/49"}
print(json.dumps(out))
(HERE / "results_e34.json").write_text(json.dumps(out, indent=1), encoding="utf-8")

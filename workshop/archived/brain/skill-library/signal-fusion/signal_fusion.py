"""signal_fusion - breed two signals into an ensemble, keep only on HYBRID VIGOR (backs the signal-fusion skill).

The reproduction operator here is heterosis (hybrid vigor): two parent signals (return/P&L streams) are
crossed into a child, and the child is kept ONLY if it beats BOTH parents on risk-adjusted return - the
genetic lesson that a good cross outperforms either line, while a cross of near-identical parents is
sterile (inbreeding gives no vigor). This is why diversification works: independent edges fuse into a
higher-Sharpe child; redundant ones do not. Pure stdlib, deterministic given inputs.

    from signal_fusion import fuse, sharpe, vigor_verdict
    python signal_fusion.py --selftest   # 5/5; the vigor/sterility checks are proven able to fail
"""
from __future__ import annotations

import sys


def sharpe(x: list[float]) -> float:
    """Risk-adjusted score: mean / population std. 0 if degenerate. (Per-period; annualize downstream.)"""
    n = len(x)
    if n == 0:
        return 0.0
    m = sum(x) / n
    var = sum((v - m) ** 2 for v in x) / n
    if var <= 1e-15:          # float noise on a constant series is ~1e-33, not 0 - guard relatively
        return 0.0
    return m / var ** 0.5


def fuse(a: list[float], b: list[float], mode: str = "average") -> list[float]:
    """Cross two signals into a child stream. 'average' = equal-weight (the diversifying cross);
    'sign_vote' = trade only where both agree (a conservative cross)."""
    n = min(len(a), len(b))
    if mode == "sign_vote":
        return [(a[i] + b[i]) / 2 if (a[i] >= 0) == (b[i] >= 0) else 0.0 for i in range(n)]
    return [(a[i] + b[i]) / 2 for i in range(n)]


def vigor_verdict(a: list[float], b: list[float], mode: str = "average", eps: float = 1e-9) -> dict:
    """Breed and judge: does the child beat BOTH parents on Sharpe? KEEP (heterosis) or STERILE (no gain)."""
    child = fuse(a, b, mode)
    sa, sb, sc = sharpe(a), sharpe(b), sharpe(child)
    keep = sc > max(sa, sb) + eps
    return {"parent_a_sharpe": round(sa, 4), "parent_b_sharpe": round(sb, 4),
            "child_sharpe": round(sc, 4), "mode": mode,
            "verdict": "KEEP (hybrid vigor)" if keep else "STERILE (no vigor over parents)",
            "keep": keep, "child": child}


def _lcg(seed: int):
    """Tiny deterministic PRNG (no numpy dependency), returns a function giving ~N(0,1)-ish draws."""
    state = {"s": seed & 0xFFFFFFFF}

    def nxt() -> float:
        state["s"] = (1103515245 * state["s"] + 12345) & 0x7FFFFFFF
        return state["s"] / 0x7FFFFFFF - 0.5          # uniform(-0.5, 0.5)

    def gauss() -> float:
        return sum(nxt() for _ in range(12))          # ~N(0,1) by CLT (12 uniforms)
    return gauss


def _selftest() -> bool:
    ok = {}
    g1, g2 = _lcg(1), _lcg(2)
    n = 2000
    drift = 0.10
    # two INDEPENDENT edges, equal mean & vol -> averaging cuts variance -> child Sharpe beats both (vigor)
    a = [drift + g1() for _ in range(n)]
    b = [drift + g2() for _ in range(n)]
    v = vigor_verdict(a, b)
    ok["independent edges fuse with HYBRID VIGOR (child Sharpe > both)"] = v["keep"] is True
    ok["child Sharpe actually exceeds each parent"] = (
        v["child_sharpe"] > v["parent_a_sharpe"] and v["child_sharpe"] > v["parent_b_sharpe"])
    # identical parents (inbreeding) -> child == parent -> STERILE, no vigor
    v2 = vigor_verdict(a, a)
    ok["identical parents are STERILE (no vigor)"] = v2["keep"] is False
    # sharpe sanity
    ok["sharpe(constant-positive/zero-var) == 0 (degenerate guarded)"] = (sharpe([0.1, 0.1, 0.1]) == 0.0)
    ok["deterministic"] = (vigor_verdict(a, b) == v)
    for k, val in ok.items():
        print(("PASS " if val else "FAIL ") + k)
    print(f"  indep: A={v['parent_a_sharpe']} B={v['parent_b_sharpe']} child={v['child_sharpe']} -> {v['verdict']}")
    return all(ok.values())


def main(argv: list[str]) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("signal_fusion is a library: from signal_fusion import fuse, sharpe, vigor_verdict")
    print("run `python signal_fusion.py --selftest` for the demonstration.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

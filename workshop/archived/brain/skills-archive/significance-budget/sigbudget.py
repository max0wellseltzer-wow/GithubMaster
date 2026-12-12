"""sigbudget - an append-only ledger of significance spent per test family; refuses a test when the budget is gone.

Two rules per family (chosen at `open`, never changed):
  spending   (Bonferroni/union bound) total alpha A; each test is run at a level a_j chosen BEFORE its p is seen;
             spent += a_j; a test whose level exceeds what is left is REFUSED. Family-wise error <= A.
  investing  (Foster & Stine 2008 alpha-investing) wealth W0 = A*(1-A); a test at level a_j costs a_j/(1-a_j)
             if it does not reject and EARNS the payout A if it rejects; a test costing more than the wealth is
             REFUSED. Controls mFDR = E[V]/(E[R]+1-A) <= A.
The ledger is JSON lines (one record per event); `status` replays it, so the numbers cannot drift from the log.

    python sigbudget.py open  LEDGER --family rsi_screens --rule spending --alpha 0.05
    python sigbudget.py test  LEDGER --family rsi_screens --name rsi30_vol --level 0.01 --p 0.004
    python sigbudget.py status LEDGER [--family rsi_screens]
    python sigbudget.py --selftest
Exit codes: 0 ok, 2 REFUSED (budget gone / unknown family / bad level).
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import time
from pathlib import Path


class Refused(Exception):
    pass


def _read(ledger: Path) -> list:
    if not ledger.exists():
        return []
    out = []
    for i, line in enumerate(ledger.read_text(encoding="utf-8").splitlines(), 1):
        if line.strip():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                raise ValueError(f"{ledger}:{i}: not JSON - the ledger is damaged; fix by hand, never rewrite") from None
    return out


def _append(ledger: Path, rec: dict) -> None:
    ledger.parent.mkdir(parents=True, exist_ok=True)
    with open(ledger, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(rec, sort_keys=True) + "\n")


def replay(records: list) -> dict:
    """Family state from the log: {family: {rule, alpha, wealth_or_left, tests, rejections, refused}}."""
    fam: dict = {}
    for r in records:
        if r["event"] == "open":
            if r["family"] in fam:
                raise ValueError(f"family {r['family']} opened twice in the ledger")
            A = r["alpha"]
            fam[r["family"]] = {"rule": r["rule"], "alpha": A, "left": A if r["rule"] == "spending" else A * (1 - A),
                                "tests": 0, "rejections": 0, "refused": 0, "spent": 0.0}
        elif r["event"] == "test":
            f = fam[r["family"]]
            f["tests"] += 1
            f["left"] = r["left_after"]
            f["spent"] += r["cost"]
            f["rejections"] += r["reject"]
        elif r["event"] == "refused":
            fam[r["family"]]["refused"] += 1
    return fam


def charge(state: dict, level: float, p: float) -> dict:
    """Pure rule: the cost of testing at `level`, whether it rejects, wealth/left after. Raises Refused."""
    if not (0 < level < 1):
        raise Refused(f"level {level} must be in (0,1)")
    rule, A, left = state["rule"], state["alpha"], state["left"]
    if rule == "spending":
        cost = level
        if cost > left + 1e-15:
            raise Refused(f"level {level:g} > alpha left {left:.6g}")
        reject = p <= level
        return {"cost": cost, "reject": reject, "left_after": left - cost}
    cost = level / (1 - level)
    if cost > left + 1e-15:
        raise Refused(f"cost {cost:.6g} (level {level:g}) > wealth {left:.6g}")
    reject = p <= level
    return {"cost": 0.0 if reject else cost, "reject": reject,
            "left_after": left + A if reject else left - cost}


def open_family(ledger: Path, family: str, rule: str, alpha: float) -> dict:
    if rule not in ("spending", "investing"):
        raise Refused(f"rule must be spending or investing, not {rule}")
    if family in replay(_read(ledger)):
        raise Refused(f"family {family} already open - a budget is never reset")
    rec = {"event": "open", "family": family, "rule": rule, "alpha": alpha, "ts": time.time()}
    _append(ledger, rec)
    return rec


def run_test(ledger: Path, family: str, name: str, level: float, p: float) -> dict:
    fam = replay(_read(ledger))
    if family not in fam:
        raise Refused(f"family {family} not open")
    try:
        out = charge(fam[family], level, p)
    except Refused as e:
        _append(ledger, {"event": "refused", "family": family, "name": name, "level": level, "why": str(e),
                         "ts": time.time()})
        raise
    rec = {"event": "test", "family": family, "name": name, "level": level, "p": p, **out, "ts": time.time()}
    _append(ledger, rec)
    return rec


def render(fam: dict) -> str:
    out = [f"{'family':<20} {'rule':<10} {'alpha':>6} {'tests':>5} {'rejected':>8} {'refused':>7} {'left/wealth':>12}"]
    for k, f in fam.items():
        out.append(f"{k:<20} {f['rule']:<10} {f['alpha']:>6g} {f['tests']:>5} {f['rejections']:>8} {f['refused']:>7}"
                   f" {f['left']:>12.6g}" + ("   BUDGET GONE" if f["left"] <= 1e-12 else ""))
    return "\n".join(out)


def _simulate(rule: str, n_tests: int, level: float, worlds: int, seed: int, real_share: float = 0.0):
    rng = random.Random(seed)
    any_false = false_rej = rej = 0
    for _ in range(worlds):
        st = {"rule": rule, "alpha": 0.05, "left": 0.05 if rule == "spending" else 0.05 * 0.95}
        v = 0
        for _ in range(n_tests):
            real = rng.random() < real_share
            p = rng.random() ** 8 if real else rng.random()
            try:
                o = charge(st, level, p)
            except Refused:
                break
            st["left"] = o["left_after"]
            rej += o["reject"]
            v += o["reject"] and not real
        false_rej += v
        any_false += v > 0
    return any_false / worlds, false_rej / worlds, rej / worlds


def _selftest() -> int:
    ok = []

    def check(c, what):
        ok.append(bool(c))
        print(("PASS " if c else "FAIL ") + what)

    # unbudgeted: 20 null tests each at 0.05 -> FWER ~ 1-0.95^20 = 0.64
    rng = random.Random(1)
    naive = sum(any(rng.random() <= 0.05 for _ in range(20)) for _ in range(4000)) / 4000
    fwer, _, _ = _simulate("spending", 20, 0.0025, 4000, 2)
    check(0.58 < naive < 0.70, f"no budget: 20 null tests at 0.05 -> FWER {naive:.3f} (theory 0.64)")
    check(fwer <= 0.06, f"spending 0.05 over 20 tests: FWER {fwer:.3f} <= 0.05 (+MC slack)")
    _, v, r = _simulate("investing", 50, 0.01, 16000, 3)
    mfdr = v / (r + 0.95)
    check(mfdr <= 0.055, f"alpha-investing, all-null: mFDR {mfdr:.4f} <= 0.05 (+MC slack, 16000 worlds)")
    _, v, r = _simulate("investing", 50, 0.01, 2000, 4, real_share=0.3)
    check(r > 2 and v / (r + 0.95) <= 0.055, f"alpha-investing with 30% real effects: {r:.1f} rejections/world, mFDR {v/(r+0.95):.4f}")
    # pure-rule arithmetic
    st = {"rule": "investing", "alpha": 0.05, "left": 0.0475}
    o = charge(st, 0.02, 0.5)
    check(abs(o["left_after"] - (0.0475 - 0.02 / 0.98)) < 1e-12, "investing: a miss costs a/(1-a)")
    o = charge(st, 0.02, 0.001)
    check(abs(o["left_after"] - (0.0475 + 0.05)) < 1e-12, "investing: a rejection earns the payout alpha")
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        L = Path(td) / "budget.jsonl"
        open_family(L, "fam", "spending", 0.05)
        run_test(L, "fam", "t1", 0.03, 0.2)
        run_test(L, "fam", "t2", 0.02, 0.01)
        try:
            run_test(L, "fam", "t3", 0.001, 0.0001)
            check(False, "a test after the budget is spent is REFUSED")
        except Refused:
            check(True, "a test after the budget is spent is REFUSED")
        fam = replay(_read(L))["fam"]
        check(fam["tests"] == 2 and fam["refused"] == 1 and fam["rejections"] == 1 and abs(fam["left"]) < 1e-12,
              "replay: 2 tests, 1 rejection, 1 refusal logged, 0 left")
        try:
            open_family(L, "fam", "spending", 0.05)
            check(False, "re-opening a family (budget reset) is refused")
        except Refused:
            check(True, "re-opening a family (budget reset) is refused")
        with open(L, "rb") as f:
            check(b"\r\n" not in f.read(), "ledger written with LF line ends")
    print(f"{sum(ok)}/{len(ok)} passed")
    return 0 if all(ok) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", nargs="?", choices=["open", "test", "status"])
    ap.add_argument("ledger", nargs="?")
    ap.add_argument("--family")
    ap.add_argument("--rule", default="spending")
    ap.add_argument("--alpha", type=float, default=0.05)
    ap.add_argument("--name", default="")
    ap.add_argument("--level", type=float)
    ap.add_argument("--p", type=float)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return _selftest()
    if not a.cmd or not a.ledger:
        ap.error("give a command and a ledger path, or --selftest")
    L = Path(a.ledger)
    try:
        if a.cmd == "open":
            open_family(L, a.family, a.rule, a.alpha)
            print(f"OPENED {a.family}: {a.rule}, alpha {a.alpha}")
        elif a.cmd == "test":
            if a.level is None or a.p is None or not a.family:
                ap.error("test needs --family, --level and --p")
            r = run_test(L, a.family, a.name, a.level, a.p)
            print(f"{'REJECT' if r['reject'] else 'no reject'} {a.name} at level {a.level:g} (p {a.p:g}); "
                  f"left {r['left_after']:.6g}")
        else:
            fam = replay(_read(L))
            if a.family:
                fam = {a.family: fam[a.family]} if a.family in fam else {}
            print(render(fam))
    except Refused as e:
        print(f"REFUSED: {e}")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

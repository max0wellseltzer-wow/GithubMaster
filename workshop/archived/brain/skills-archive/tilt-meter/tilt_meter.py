"""tilt-meter: does the NEXT decision change after a loss? (a poker player "on tilt" bets bigger after a bad beat)

Input JSONL, one decision per line, with an outcome (P&L or score of that decision; sign is what matters) and an
action size (qty, risk, stake, number of trades - any number describing the decision). Rows are sorted by
--time-field when given. For each consecutive pair the next action is grouped by the previous outcome: after a
loss (< 0) or after a win (> 0); zero outcomes are skipped. Statistic: mean next action after a loss minus after a
win, and their ratio. A seeded permutation of the previous-outcome labels gives a two-sided p.
Verdict: TILT-UP (bigger after losses - chasing), TILT-DOWN (smaller after losses - shaken), STEADY at --alpha.
Read-only. Exit 0 STEADY, 1 tilt, 2 refused (fewer than --min-group pairs in a group, non-numeric value).
"""
import argparse
import json
import math
import random
import sys
from pathlib import Path


class Refused(ValueError):
    pass


def pairs(rows, of="outcome", af="action"):
    out = []
    for a, b in zip(rows, rows[1:]):
        o, x = float(a[of]), float(b[af])
        if not (math.isfinite(o) and math.isfinite(x)):
            raise Refused("non-finite outcome or action")
        if o != 0:
            out.append((o < 0, x))
    return out


def gap(pr):
    loss = [x for l, x in pr if l]
    win = [x for l, x in pr if not l]
    return sum(loss) / len(loss) - sum(win) / len(win), loss, win


def test(pr, sims=4000, seed=1, alpha=0.05, min_group=3):
    d, loss, win = gap(pr)
    if len(loss) < min_group or len(win) < min_group:
        raise Refused(f"need >= {min_group} pairs after losses and after wins (got {len(loss)} and {len(win)})")
    labels = [l for l, _ in pr]
    xs = [x for _, x in pr]
    rng = random.Random(seed)
    extreme = 0
    for _ in range(sims):
        rng.shuffle(labels)
        if abs(gap(list(zip(labels, xs)))[0]) >= abs(d) - 1e-12:
            extreme += 1
    p = (extreme + 1) / (sims + 1)
    mw = sum(win) / len(win)
    verdict = ("TILT-UP" if d > 0 else "TILT-DOWN") if p < alpha else "STEADY"
    return {"pairs": len(pr), "after_loss": len(loss), "after_win": len(win), "mean_after_loss": sum(loss) / len(loss),
            "mean_after_win": mw, "gap": d, "ratio": (sum(loss) / len(loss)) / mw if mw else None, "p": p,
            "verdict": verdict, "alpha": alpha}


def _tkey(v):
    try:
        return (0, float(v), "")
    except (TypeError, ValueError):
        return (1, 0.0, str(v))


def load(path, of, af, tf=None):
    rows = [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]
    rows = [r for r in rows if r.get(of) is not None and r.get(af) is not None]
    if tf:
        rows.sort(key=lambda r: _tkey(r.get(tf)))
    return rows


def render(r):
    ratio = "" if r["ratio"] is None else f" (x{r['ratio']:.2f})"
    return "\n".join([
        f"tilt-meter: {r['verdict']}  (permutation p {r['p']:.4g} at alpha {r['alpha']})",
        f"  next action after a loss {r['mean_after_loss']:.4g} (n {r['after_loss']}) vs after a win "
        f"{r['mean_after_win']:.4g} (n {r['after_win']}){ratio}"])


def _selftest():
    ok = True

    def check(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    def seq(rule, n=40, seed=3):
        rng = random.Random(seed)
        rows, prev = [], 1.0
        for i in range(n):
            out = rng.choice([-1.0, 1.0])
            rows.append({"t": i, "outcome": out, "action": rule(prev, rng)})
            prev = out
        return rows

    up = seq(lambda prev, rng: 2.0 if prev < 0 else 1.0)
    r = test(pairs(up), sims=2000)
    check("double size after every loss -> TILT-UP, ratio 2", r["verdict"] == "TILT-UP" and abs(r["ratio"] - 2) < 1e-12)
    down = seq(lambda prev, rng: 0.5 if prev < 0 else 1.0)
    check("half size after losses -> TILT-DOWN", test(pairs(down), sims=2000)["verdict"] == "TILT-DOWN")
    flat = seq(lambda prev, rng: rng.uniform(0.5, 1.5), n=80)
    check("size unrelated to the last outcome -> STEADY", test(pairs(flat), sims=2000)["verdict"] == "STEADY")
    rows = [{"outcome": -1, "action": 0}, {"outcome": 1, "action": 3}, {"outcome": 0, "action": 5},
            {"outcome": 1, "action": 7}]
    check("pair = previous outcome with NEXT action; zero outcome skipped", pairs(rows) == [(True, 3.0), (False, 5.0)])
    check("gap is mean after loss minus mean after win", gap([(True, 4.0), (True, 2.0), (False, 1.0)])[0] == 2.0)
    try:
        test([(True, 1.0), (False, 1.0)] * 2)
        check("too few pairs per group refused", False)
    except Refused:
        check("too few pairs per group refused", True)
    import tempfile
    d = Path(tempfile.mkdtemp())
    (d / "x.jsonl").write_text("\n".join(json.dumps(x) for x in [{"t": 10, "outcome": 1, "action": 1},
                                                                  {"t": 9, "outcome": -1, "action": 2},
                                                                  {"note": "no fields"}]), encoding="utf-8")
    check("rows sorted by numeric time, rows without fields skipped",
          [x["t"] for x in load(d / "x.jsonl", "outcome", "action", "t")] == [9, 10])
    print("SELFTEST OK" if ok else "SELFTEST FAILED")
    return ok


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("decisions", nargs="?")
    ap.add_argument("--outcome-field", default="outcome")
    ap.add_argument("--action-field", default="action")
    ap.add_argument("--time-field")
    ap.add_argument("--sims", type=int, default=4000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--alpha", type=float, default=0.05)
    ap.add_argument("--min-group", type=int, default=3)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if not a.decisions:
        ap.error("decisions JSONL is required")
    try:
        rows = load(a.decisions, a.outcome_field, a.action_field, a.time_field)
        r = test(pairs(rows, a.outcome_field, a.action_field), a.sims, a.seed, a.alpha, a.min_group)
    except (Refused, OSError, ValueError, KeyError) as e:
        print(f"REFUSED: {e}")
        return 2
    print(json.dumps(r, indent=1) if a.json else render(r))
    return 0 if r["verdict"] == "STEADY" else 1


if __name__ == "__main__":
    sys.exit(main())

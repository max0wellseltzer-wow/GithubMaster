"""sunk_check - which open work should be ABANDONED? (backs the sunk-cost-check skill; the reverse of finish-everything).

Each open item is judged on what is LEFT, never on what is gone:
    expected remaining value = p_success * value_if_done
    keep going only if it beats remaining_cost
`spent` (effort already sunk) is carried through to the report and never read by the decision - the selftest proves
it by varying spent from 0 to 1e9 and by passing a poisoned value that raises if anything compares or adds it.

Verdicts:
    CONTINUE  expected remaining value > remaining cost, not superseded, still wanted
    ABANDON   remaining cost >= expected remaining value, or superseded, or Max said he no longer wants it
    ASK-MAX   would be ABANDONED, but Max explicitly asked for it (asked_by_max, or still_wanted True) - never
              dropped silently; the reason goes to Max (max-inbox)

    from sunk_check import judge
    judge([{"item": "...", "spent": 40, "remaining_cost": 5, "value_if_done": 20, "p_success": 0.5,
            "superseded_by": None, "still_wanted": None, "asked_by_max": False}, ...])
    python sunk_check.py items.json      # exit 0 all CONTINUE, 1 something to ABANDON / ASK-MAX, 2 bad input
    python sunk_check.py --selftest
"""
from __future__ import annotations

import json
import sys


def _num(it: dict, key: str, lo: float, hi: float) -> float:
    v = it.get(key)
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not (lo <= v <= hi):
        raise ValueError(f"{it.get('item', '?')!r}: {key} must be a number in [{lo}, {hi}], got {v!r}")
    return float(v)


def judge_one(it: dict) -> dict:
    if not str(it.get("item", "")).strip():
        raise ValueError(f"item without a name: {it!r}")
    cost = _num(it, "remaining_cost", 0, float("inf"))
    value = _num(it, "value_if_done", 0, float("inf"))
    p = _num(it, "p_success", 0, 1)
    ev = p * value
    wanted = it.get("still_wanted")
    protected = bool(it.get("asked_by_max")) or wanted is True
    reasons = []
    if wanted is False:
        reasons.append("Max no longer wants it")
    if it.get("superseded_by"):
        reasons.append(f"superseded by {it['superseded_by']}")
    if ev <= cost:
        reasons.append(f"remaining cost {cost:g} >= expected remaining value {ev:g} (p {p:g} x value {value:g})")
    if not reasons:
        verdict = "CONTINUE"
        reasons.append(f"expected remaining value {ev:g} > remaining cost {cost:g}")
    elif wanted is False:
        verdict = "ABANDON"            # Max's own withdrawal: not silent
    elif protected:
        verdict = "ASK-MAX"
        reasons.insert(0, "Max asked for this, so it is not dropped silently")
    else:
        verdict = "ABANDON"
    return {"item": it["item"], "verdict": verdict, "net": round(ev - cost, 6), "spent": it.get("spent"),
            "reason": "; ".join(reasons)}


def judge(items: list) -> list:
    rows = [judge_one(it) for it in items]
    order = {"ASK-MAX": 0, "ABANDON": 1, "CONTINUE": 2}
    return sorted(rows, key=lambda r: (order[r["verdict"]], -r["net"]))


class _Poison:
    """A `spent` that raises if the decision ever compares, adds or converts it."""
    def _boom(self, *a):
        raise AssertionError("spent was used in the decision")
    __lt__ = __le__ = __gt__ = __ge__ = __add__ = __radd__ = __sub__ = __rsub__ = __mul__ = __rmul__ = _boom
    __float__ = __int__ = __bool__ = _boom


def _selftest() -> bool:
    import tempfile
    from pathlib import Path
    ok = {}
    base = [
        {"item": "cheap finish", "spent": 2, "remaining_cost": 1, "value_if_done": 10, "p_success": 0.9},
        {"item": "sunk-cost trap", "spent": 500, "remaining_cost": 40, "value_if_done": 50, "p_success": 0.5},
        {"item": "old screener page", "spent": 30, "remaining_cost": 2, "value_if_done": 20, "p_success": 0.9,
         "superseded_by": "pages v2"},
        {"item": "kalshi scraper", "spent": 10, "remaining_cost": 1, "value_if_done": 9, "p_success": 0.9,
         "still_wanted": False},
    ]
    v = {r["item"]: r for r in judge(base)}
    ok["cheap, likely, valuable remaining work -> CONTINUE"] = v["cheap finish"]["verdict"] == "CONTINUE"
    ok["planted sunk-cost trap (spent 500, remaining 40 for EV 25) -> ABANDON"] = v["sunk-cost trap"]["verdict"] == "ABANDON"
    asked = dict(base[1], asked_by_max=True)
    r = judge_one(asked)
    ok["the same trap Max asked for -> ASK-MAX with the reason, never silent ABANDON"] = (
        r["verdict"] == "ASK-MAX" and "Max asked" in r["reason"] and "remaining cost 40" in r["reason"])
    same = all([x["verdict"] for x in judge([dict(it, spent=s) for it in base])] == [x["verdict"] for x in judge(base)]
               for s in (0, 1, 1e3, 1e9))
    try:
        judge([dict(it, spent=_Poison()) for it in base])
        untouched = True
    except AssertionError:
        untouched = False
    ok["spent never changes a verdict (0..1e9) and is never read (poisoned value untouched)"] = same and untouched
    ok["superseded item -> ABANDON naming its successor"] = (
        v["old screener page"]["verdict"] == "ABANDON" and "pages v2" in v["old screener page"]["reason"])
    ok["Max no longer wants it -> ABANDON even when cheap and likely"] = (
        v["kalshi scraper"]["verdict"] == "ABANDON" and "no longer wants" in v["kalshi scraper"]["reason"])
    try:
        judge_one({"item": "bad", "remaining_cost": 1, "value_if_done": 5, "p_success": 1.4})
        ok["planted bad input (p_success 1.4) is refused"] = False
    except ValueError:
        ok["planted bad input (p_success 1.4) is refused"] = True
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "items.json"
        f.write_text(json.dumps(base[:1]), encoding="utf-8")
        g = Path(td) / "all.json"
        g.write_text(json.dumps(base), encoding="utf-8")
        h = Path(td) / "bad.json"
        h.write_text(json.dumps([{"item": "x", "remaining_cost": -1, "value_if_done": 1, "p_success": 0.5}]),
                     encoding="utf-8")
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            codes = (main([str(f)]), main([str(g)]), main([str(h)]))
        ok["main exit codes 0 all CONTINUE / 1 action needed / 2 bad input"] = codes == (0, 1, 2)
    for k, val in ok.items():
        print(("PASS " if val else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    try:
        with open(argv[0], encoding="utf-8") as fh:
            rows = judge(json.load(fh))
    except (ValueError, OSError) as e:
        print(f"bad input: {e}", file=sys.stderr)
        return 2
    for r in rows:
        print(f"{r['verdict']:<8} {r['item']}  (net {r['net']:g}; spent {r['spent']} ignored)  - {r['reason']}")
    return 0 if all(r["verdict"] == "CONTINUE" for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

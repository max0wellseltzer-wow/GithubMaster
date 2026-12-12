"""ablation_ladder - remove plan steps one rung at a time, keep each removal that leaves the goal reachable, and
report the minimal plan (backs the ablation-ladder skill). OBLITERATE lens of the point-of-view family.

Needs come from items ({"name", "needs": ["a", "b|c"]}, "b|c" = either one) or, for a plain plan, from shared word
stems with an earlier step (heuristic). The ladder tries the least-needed, most-supported steps first (greedy: a
short plan, not a proven minimum when alternatives nest).

    python ablation_ladder.py --selftest
    python ablation_ladder.py <plan.txt|items.json> [--opt goal=NAME] [--json]
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, load_subject, report, run_cli, view, words  # noqa: E402

NAME = "ablation-ladder"
KINDS = {"plan", "items"}


def _stems(s: str) -> set:
    return {w[:5] for w in words(s) if w not in STOP and len(w) >= 4}


def graph(kd, value) -> tuple:
    """(steps, needs) with needs[name] = list of alternative groups (each a list of names)."""
    if kd == "plan":
        steps = list(value)
        needs = {s: [[p] for p in steps[:i] if _stems(p) & _stems(s)] for i, s in enumerate(steps)}
        return steps, needs
    steps = [str(r.get("name") or r.get("step") or f"row{i}") for i, r in enumerate(value)]
    needs = {}
    for s, r in zip(steps, value):
        raw = r.get("needs") or []
        raw = [x.strip() for x in raw.split(",")] if isinstance(raw, str) else list(raw)
        needs[s] = [[a.strip() for a in str(g).split("|") if a.strip()] for g in raw if str(g).strip()]
    return steps, needs


def reachable(goal, kept: set, needs: dict) -> bool:
    memo = {}

    def ok(n, path):
        if n not in kept or n in path:
            return False
        if n not in memo:
            memo[n] = all(any(ok(a, path | {n}) for a in grp) for grp in needs.get(n, []))
        return memo[n]
    return ok(goal, frozenset())


def apply(subject, kind=None, goal=None, **opts) -> dict:
    kd, value = load_subject(subject, kind)
    if kd not in KINDS or not value:
        raise ValueError(f"ablation-ladder reads a plan or items with needs, not {kd}")
    steps, needs = graph(kd, value)
    if goal is None:
        goal = steps[-1]
    elif isinstance(goal, float) or str(goal).isdigit():
        goal = steps[int(goal) - 1]
    if goal not in steps:
        raise ValueError(f"goal {goal!r} is not a step")
    if not reachable(goal, set(steps), needs):
        raise ValueError(f"goal {goal!r} is not reachable even with every step (missing need or cycle)")
    users = {s: sum(any(s in g for g in needs[t]) for t in steps) for s in steps}
    def support(s):            # how many steps s leans on, through any alternative: drop expensive branches first
        seen, stack = set(), [s]
        while stack:
            for g in needs.get(stack.pop(), []):
                for a in g:
                    if a not in seen and a in needs:
                        seen.add(a)
                        stack.append(a)
        return len(seen - {s})
    order = sorted((s for s in steps if s != goal), key=lambda s: (users[s], -support(s), -steps.index(s)))
    kept, f = set(steps), []
    for rung, s in enumerate(order, 1):
        if reachable(goal, kept - {s}, needs):
            kept.discard(s)
            f.append({"what": f"rung {rung}: drop '{s}' - goal still reached", "step": s, "dropped": True})
        else:
            f.append({"what": f"rung {rung}: keep '{s}' - removing it cuts the goal off", "step": s, "dropped": False})
    minimal = [s for s in steps if s in kept]
    linked = sum(bool(needs[s]) for s in steps)
    if linked == 0:
        f.append({"what": "no step names a need: nothing in the text ties any step to the goal"})
    return view(NAME, kd, f, f"minimal plan keeps {len(minimal)} of {len(steps)} steps toward '{goal}'; "
                f"{len(steps) - len(minimal)} removable", goal=goal, minimal=minimal,
                removable=[s for s in steps if s not in kept], linked_steps=linked)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["plan"])
    ok["probe plan: goal is the last step and the minimal plan contains it"] = (
        p["stats"]["goal"] == "tell Max the result" and "tell Max the result" in p["stats"]["minimal"])
    ok["probe plan: one rung per non-goal step"] = len([x for x in p["findings"] if "step" in x]) == 5
    alt = [{"name": "data"}, {"name": "cache", "needs": ["data"]}, {"name": "screen", "needs": ["cache"]},
           {"name": "docs"}, {"name": "report", "needs": ["screen|docs"]}]
    a = apply(alt)
    ok["planted alternative: the ladder prunes the data-cache-screen chain and keeps docs"] = a["stats"]["minimal"] == ["docs", "report"]
    chain = [{"name": "a"}, {"name": "b", "needs": "a"}, {"name": "c", "needs": "b"}]
    ok["planted strict chain: nothing is removable"] = apply(chain)["stats"]["removable"] == []
    ok["text plan: shared stems link 'rebuild the cache' to 'read the cache'"] = (
        apply(["fetch bars", "rebuild the cache", "read the cache", "write notes"], goal="read the cache")["stats"]["minimal"]
        == ["rebuild the cache", "read the cache"])
    for label, bad in (("unknown goal", lambda: apply(chain, goal="zzz")),
                       ("cycle", lambda: apply([{"name": "x", "needs": "y"}, {"name": "y", "needs": "x"}])),
                       ("series", lambda: apply(PROBES["series"]))):
        try:
            bad()
            ok[f"planted bad input ({label}) is refused"] = False
        except ValueError:
            ok[f"planted bad input ({label}) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

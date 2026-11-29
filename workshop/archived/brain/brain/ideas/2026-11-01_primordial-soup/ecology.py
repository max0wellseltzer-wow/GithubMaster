"""ecology.py: which object and which reactor get the next cell, learned from the ledger instead of fixed for good.

  python ecology.py            report: object fatigue, the never-used, the fallow set, reactor posteriors
  python ecology.py selftest

Two measured facts behind it (EMERGENT_2026-11-05.md). An object's first use kept 65% of the time and its eighth or later
use 48%, while 114 of the 249 objects in facts.json were never used at all: the soup wore some fields bare while others
lay fallow. And reactor yields ran from 0.24 (goal-drift) to 0.73 (cagewright) under one fixed MIX. One null behind what
it does NOT do: a reactor's yield did not fall as its share of a window rose (Spearman +0.01 over 104 reactor-window
cells), so there is no crowding term.

  fatigue(rows)                          uses per object among decided rows
  object_weights(uses, pool, alpha)      weight 1/(1+uses)^alpha, normalised: fallow land is sown first
  draw_object(rng, weights)
  reactor_posteriors(rows, window, judge) Beta(1+kept, 1+dead) per reactor over the last `window` decided rows
  draw_reactor(rng, bag, post, floor)    Thompson sampling; with probability `floor` the old MIX bag draws instead

forge2.make_cells uses all of it when the recipe holds "ecology" (set by living.py recipe FILE WHY, or drawn by a shuffle).
Pure stdlib, deterministic for a seeded rng, writes nothing.
"""
from __future__ import annotations

import collections
import json
import pathlib
import random
import sys

HERE = pathlib.Path(__file__).resolve().parent
LEDGER = HERE / "ledger.jsonl"
FACTS = HERE / "facts.json"
WINDOW = 300
FLOOR = 0.25
FALLOW_AT = 8


def jl(p):
    return [json.loads(x) for x in p.read_text(encoding="utf8").splitlines() if x.strip()] if p.exists() else []


def fatigue(rows):
    return collections.Counter(r.get("object") for r in rows if r.get("fate"))


def object_weights(uses, pool, alpha=1.0):
    """Normalised weights over `pool`; an object used u times weighs 1/(1+u)^alpha. An empty pool gives {}."""
    raw = {o: 1.0 / (1.0 + uses.get(o, 0)) ** alpha for o in pool}
    tot = sum(raw.values())
    return {o: w / tot for o, w in raw.items()} if tot else {}


def draw_object(rng, weights):
    objs = sorted(weights)
    return rng.choices(objs, weights=[weights[o] for o in objs], k=1)[0]


def reactor_posteriors(rows, window=WINDOW, judge=None, least=20):
    """Beta(1+kept, 1+dead) per reactor over the last `window` decided rows. With `judge`, only that judge's rows count,
    unless it has fewer than `least` of them, when every judge's rows count: a new judge starts from the old evidence."""
    dec = [r for r in rows if r.get("fate")]
    if judge is not None:
        mine = [r for r in dec if r.get("judge", "auto") == judge]
        if len(mine) >= least:
            dec = mine
    post = {}
    for r in dec[-window:]:
        a, b = post.get(r.get("reactor"), (1, 1))
        post[r.get("reactor")] = (a + (r["fate"] == "kept"), b + (r["fate"] != "kept"))
    return post


def draw_reactor(rng, bag, post, floor=FLOOR):
    """Thompson sampling over the distinct reactors in `bag`; a `floor` share of draws comes straight from the bag,
    so the designed MIX stays the prior and no reactor can starve."""
    if rng.random() < floor:
        return rng.choice(bag)
    best, best_s = None, -1.0
    for r in sorted(set(bag)):
        a, b = post.get(r, (1, 1))
        s = rng.betavariate(a, b)
        if s > best_s:
            best, best_s = r, s
    return best


def report(rows=None, objects=None):
    rows = jl(LEDGER) if rows is None else rows
    objects = list(json.loads(FACTS.read_text(encoding="utf8"))) if objects is None else objects
    uses = fatigue(rows)
    dec = [r for r in rows if r.get("fate")]
    L = [f"objects in facts.json: {len(objects)}; never used: {sum(1 for o in objects if uses[o] == 0)}; fallow (>= {FALLOW_AT} uses): {sum(1 for o in objects if uses[o] >= FALLOW_AT)}"]
    seen = collections.Counter()
    bucket = collections.defaultdict(list)
    for r in dec:
        n = seen[r.get("object")]
        seen[r.get("object")] += 1
        bucket["1st" if n == 0 else "2-3" if n < 3 else "4-7" if n < 7 else "8+"].append(r["fate"] == "kept")
    L.append("keep rate by how worn the object already was: " + ", ".join(f"{b} {sum(v) / len(v):.2f} (n={len(v)})" for b, v in bucket.items() if v))
    worn = sorted(objects, key=lambda o: -uses[o])[:8]
    L.append("most worn: " + ", ".join(f"{o} x{uses[o]}" for o in worn))
    w = object_weights(uses, objects)
    L.append(f"under ecology a never-used object draws {max(w.values()) / min(w.values()):.0f}x as often as the most worn one")
    post = reactor_posteriors(rows, judge="living")
    L.append(f"reactor posteriors (last {WINDOW} rows; living rows used when >= 20 exist, which is {'so' if sum(r.get('judge') == 'living' for r in dec) >= 20 else 'not so'}):")
    for r, (a, b) in sorted(post.items(), key=lambda kv: -kv[1][0] / (kv[1][0] + kv[1][1])):
        L.append(f"  {r:22s} mean {a / (a + b):.2f}  kept {a - 1} dead {b - 1}")
    return "\n".join(L)


def selftest():
    ok = {}
    uses = collections.Counter({"worn": 9, "used": 2})
    w = object_weights(uses, ["worn", "used", "fresh"])
    ok["weights sum to 1 and a fresh object outweighs a worn one"] = abs(sum(w.values()) - 1) < 1e-9 and w["fresh"] > w["used"] > w["worn"]
    ok["a never-used object has the largest weight (10x a 9-times-used one at alpha 1)"] = abs(w["fresh"] / w["worn"] - 10) < 1e-9
    ok["an empty pool gives no weights rather than a crash"] = object_weights(uses, []) == {}
    rng = random.Random(3)
    draws = collections.Counter(draw_object(rng, w) for _ in range(3000))
    ok["draws follow the weights (fresh drawn most, worn least)"] = draws["fresh"] > draws["used"] > draws["worn"]
    rows = [dict(fate="kept" if i % 3 else "dead", reactor="good", judge="auto") for i in range(30)] + [dict(fate="dead", reactor="poor", judge="auto") for _ in range(30)]
    post = reactor_posteriors(rows)
    ok["posteriors count kept and dead per reactor"] = post["good"] == (21, 11) and post["poor"] == (1, 31)
    bag = ["good", "poor", "poor"]
    rng = random.Random(5)
    d = collections.Counter(draw_reactor(rng, bag, post, floor=0.25) for _ in range(4000))
    ok[f"Thompson prefers the reactor that keeps (good {d['good']} vs poor {d['poor']} of 4000) although the bag favours poor"] = d["good"] > d["poor"]
    ok["the floor keeps the poor reactor alive (never zero draws)"] = d["poor"] > 0
    rng = random.Random(5)
    d0 = collections.Counter(draw_reactor(rng, ["good", "poor"], {"good": (1000, 1), "poor": (1, 1000)}, floor=0.0) for _ in range(2000))
    ok["the floor is what keeps it alive: with floor 0 and extreme evidence the poor reactor starves"] = d0["poor"] == 0
    old = [dict(fate="kept", reactor="good", judge="auto")] * 50
    ok["posteriors are windowed: 50 old keeps outside a 30-row window do not count"] = reactor_posteriors(old + rows, window=60) == post
    ok["a judge with too few rows falls back to every judge's rows"] = reactor_posteriors(rows, judge="living") == post
    living = rows + [dict(fate="kept", reactor="poor", judge="living")] * 20
    ok["a judge with enough rows is judged on its own rows"] = reactor_posteriors(living, judge="living") == {"poor": (21, 1)}
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print("SELFTEST " + ("PASS" if all(ok.values()) else f"FAIL ({sum(not v for v in ok.values())})"))
    return all(ok.values())


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "selftest":
        sys.exit(0 if selftest() else 1)
    print(report())

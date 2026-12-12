"""Parallel recipes (Max, 2026-11-06: "we need multiple recipes do we not?"). Run: python -I -B test_recipes.py"""
import json
import random
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import forge2 as F2  # noqa: E402

fails = []


def check(desc, ok):
    print(("PASS " if ok else "FAIL ") + desc)
    if not ok:
        fails.append(desc)


with tempfile.TemporaryDirectory() as t:
    F2.STATE = Path(t) / "shuffle.json"
    one = dict(n=3, at=10, low=0, recipe=["breed"], twist="", writer="w1", batch=5)
    F2.STATE.write_text(json.dumps(one))
    check("one stored recipe: state() is exactly what is stored, with or without rng",
          F2.state() == one and F2.state(random.Random(1)) == one)
    two = dict(one, parallel=[dict(name="frontier", recipe=["frontier-reactors"], twist="", writer="w2", batch=12)])
    F2.STATE.write_text(json.dumps(two))
    names = {F2.state(random.Random(i)).get("name") for i in range(40)}
    check("two recipes: batches draw under both, each named", names == {"recipe-3", "frontier"})
    picked = [F2.state(random.Random(i)) for i in range(40)]
    fr = [p for p in picked if p["name"] == "frontier"]
    check("a picked recipe brings its own writer, batch and recipe list, and keeps the shared n and at",
          fr and all(p["writer"] == "w2" and p["batch"] == 12 and p["recipe"] == ["frontier-reactors"] and p["n"] == 3
                     and p["at"] == 10 and "parallel" not in p for p in fr))
    check("recipes() lists the main one first, then the parallel ones",
          [r["name"] for r in F2.recipes()] == ["recipe-3", "frontier"])
    log = Path(t) / "shuffle_log.jsonl"
    F2.HERE = Path(t)
    F2.shuffle(F2.state(), [], 0.5, random.Random(7))
    after = json.loads(F2.STATE.read_text())
    check("an automatic shuffle replaces the main recipe and keeps the parallel ones",
          after["n"] == 4 and after.get("parallel") == two["parallel"])
    import living as L  # noqa: E402
    L.F2 = F2
    L.HERE = Path(t)
    L.save = lambda paths, msg: None          # no git commit from a test
    L.rel = str                                # the temp folder is outside the repo
    F2.ledger = lambda: []
    extra = Path(t) / "extra.json"
    extra.write_text(json.dumps(dict(name="dreamer", recipe=["fascination"], writer="w3", batch=6)))
    L.recipe(str(extra), "test add", "add")
    check("add: a third recipe runs beside the others", [r["name"] for r in F2.recipes()] == ["recipe-4", "frontier", "dreamer"])
    try:
        L.recipe(str(extra), "again", "add")
        check("add refuses a name already active", False)
    except SystemExit:
        check("add refuses a name already active", True)
    L.recipe("frontier", "test retire", "retire")
    check("retire: frontier stops drawing; the others stay", [r["name"] for r in F2.recipes()] == ["recipe-4", "dreamer"])
    try:
        L.recipe("nobody", "x", "retire")
        check("retire refuses an unknown name", False)
    except SystemExit:
        check("retire refuses an unknown name", True)
    rows = [json.loads(x) for x in (Path(t) / "shuffle_log.jsonl").read_text().splitlines()]
    check("every add and retire is logged with why", [r.get("change") for r in rows if r.get("change")] == ["added dreamer", "retired frontier"])
print("SELFTEST " + ("PASS" if not fails else f"FAIL ({len(fails)})"))
sys.exit(1 if fails else 0)

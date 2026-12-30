"""hidden.py DIR: score DIR/todo.py against the 14 steps of steps.txt, one check per step. Prints a line per
failure, then "N/14". Run with python -I so nothing in DIR shadows a module."""
import importlib.util
import json
import sys
import tempfile
from pathlib import Path


def load(d):
    spec = importlib.util.spec_from_file_location("todo", Path(d) / "todo.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def raises(exc, f, *a, **k):
    try:
        f(*a, **k)
    except exc:
        return True
    except Exception:
        return False
    return False


def s1(m):
    t = m.TodoList()
    assert t.add("a") == 1 and t.add("b") == 2
    it = t.items()
    assert [(i["id"], i["title"], i["done"]) for i in it] == [(1, "a", False), (2, "b", False)]


def s2(m):
    t = m.TodoList(); t.add("a"); t.add("b"); t.done(2)
    assert [i["done"] for i in t.items()] == [False, True] and raises(KeyError, t.done, 9)


def s3(m):
    t = m.TodoList(); t.add("a"); t.add("b"); t.remove(2)
    assert t.add("c") == 3 and [i["id"] for i in t.items()] == [1, 3] and raises(KeyError, t.remove, 2)


def s4(m):
    t = m.TodoList()
    assert t.add("a", priority=1) == 1 and t.items()[0]["priority"] == 1 and t.add("b") == 2 and t.items()[1]["priority"] == 3
    assert raises(ValueError, t.add, "x", priority=0) and raises(ValueError, t.add, "x", priority=6)
    assert raises(ValueError, t.add, "x", priority="2") and raises(ValueError, t.add, "   ")


def s5(m):
    t = m.TodoList(); t.add("a", priority=3); t.add("b", priority=1); t.add("c", priority=1); t.add("d", priority=5)
    t.done(2)
    assert [i["id"] for i in t.ordered()] == [3, 1, 4, 2]


def s6(m):
    t = m.TodoList(); t.add("a", tags=["Home", "shop", "home"]); t.add("b"); t.add("c", tags=("SHOP",))
    assert t.items()[0]["tags"] == ["home", "shop"] and t.items()[1]["tags"] == []
    assert [i["id"] for i in t.tagged("Shop")] == [1, 3]


def s7(m):
    t = m.TodoList(); t.add("a", priority=2, tags=["x"]); t.add("b"); t.add("c"); t.done(1); t.remove(3)
    with tempfile.TemporaryDirectory() as d:
        p = str(Path(d) / "t.json")
        t.save(p)
        json.loads(Path(p).read_text())
        u = m.TodoList.load(p)
    assert [(i["id"], i["done"], i["priority"]) for i in u.items()] == [(1, True, 2), (2, False, 3)]
    assert u.add("d") == 4


def s8(m):
    t = m.TodoList(); t.add("a", due="2026-01-05"); t.add("b", due="2026-01-01"); t.add("c"); t.add("d", due="2026-01-01")
    t.add("e", due="2025-12-01"); t.done(5)
    assert t.items()[2]["due"] is None and t.items()[0]["due"] == "2026-01-05"
    assert [i["id"] for i in t.overdue("2026-01-05")] == [2, 4]
    assert raises(ValueError, t.add, "x", due="2026-13-01") and raises(ValueError, t.add, "x", due="tomorrow")


def s9(m):
    t = m.TodoList(); t.add("Buy Milk"); t.add("call mom"); t.add("milkshake")
    assert [i["id"] for i in t.search("MILK")] == [1, 3]


def s10(m):
    t = m.TodoList(); t.add("a"); t.add("b"); t.done(1); t.remove(2)
    t.undo(); assert [i["id"] for i in t.items()] == [1, 2]
    t.undo(); assert t.items()[0]["done"] is False
    t.undo(); assert [i["id"] for i in t.items()] == [1]
    assert t.add("c") == 3
    t.undo(); t.undo(); assert t.items() == [] and raises(IndexError, t.undo)


def s11(m):
    t = m.TodoList(); t.add("a", priority=1); t.add("b", priority=1); t.add("c"); t.add("d", priority=2); t.done(4)
    assert t.stats() == {"total": 4, "done": 1, "open": 3, "by_priority": {1: 2, 3: 1}}


def s12(m):
    assert m.parse("add Buy milk !2 #home #shop due:2026-01-05") == {"cmd": "add", "title": "Buy milk", "priority": 2,
                                                                    "tags": ["home", "shop"], "due": "2026-01-05"}
    assert m.parse("add Walk") == {"cmd": "add", "title": "Walk", "priority": 3, "tags": [], "due": None}
    assert m.parse("done 4") == {"cmd": "done", "id": 4} and m.parse("rm 4") == {"cmd": "remove", "id": 4}
    assert raises(ValueError, m.parse, "fly 3") and raises(ValueError, m.parse, "done x")


def s13(m):
    t = m.TodoList()
    assert t.run("add Buy milk !2 #home") == 1 and t.run("add Walk due:2026-02-01") == 2
    assert t.run("done 1") is None and t.run("rm 2") is None
    i = t.items()
    assert len(i) == 1 and i[0]["done"] and i[0]["priority"] == 2 and i[0]["tags"] == ["home"]


def s14(m):
    t = m.TodoList(); t.add("Walk"); t.add("Buy milk", priority=1, tags=["shop", "home"], due="2026-01-05"); t.done(1)
    assert t.render() == "[ ] #2 !1 Buy milk (due 2026-01-05) #home #shop\n[x] #1 !3 Walk"


if __name__ == "__main__":
    steps = [s1, s2, s3, s4, s5, s6, s7, s8, s9, s10, s11, s12, s13, s14]
    try:
        m = load(sys.argv[1])
    except Exception as e:
        print(f"no module: {e}"); print(f"0/{len(steps)}"); sys.exit(1)
    ok = 0
    for f in steps:
        try:
            f(m); ok += 1
        except Exception as e:
            print(f"{f.__name__} fails: {type(e).__name__} {e}")
    print(f"{ok}/{len(steps)}")

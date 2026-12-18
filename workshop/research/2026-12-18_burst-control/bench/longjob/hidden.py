"""hidden.py REPO [N]: score the first N steps of REPO/inv.py, one check per step; prints 'passed/N'."""
import importlib.util
import sys

r, n = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 12


def raises(f, e):
    try:
        f()
    except e:
        return True
    except Exception:
        return False
    return False


s = importlib.util.spec_from_file_location("inv", r + "/inv.py")
m = importlib.util.module_from_spec(s)
try:
    s.loader.exec_module(m)
except Exception:
    print(f"0/{n}")
    sys.exit()
T = [lambda: m.new() == {},
     lambda: m.add(m.add({}, "a"), "a", 2) == {"a": 3} and raises(lambda: m.add({}, "a", 0), ValueError),
     lambda: m.remove({"a": 2}, "a", 2) == {} and raises(lambda: m.remove({}, "a"), KeyError)
     and raises(lambda: m.remove({"a": 1}, "a", 2), ValueError),
     lambda: m.total({"a": 2, "b": 3}) == 5 and m.total({}) == 0,
     lambda: m.top({"b": 2, "a": 2, "c": 5, "d": 1}, 3) == ["c", "a", "b"],
     lambda: (lambda a, b: m.merge(a, b) == {"x": 3, "y": 1} and a == {"x": 1})({"x": 1}, {"x": 2, "y": 1}),
     lambda: m.diff({"x": 3, "y": 1}, {"x": 1, "y": 1, "z": 4}) == {"x": 2},
     lambda: m.to_csv({"b": 1, "a": 2}) == "a,2\nb,1",
     lambda: m.from_csv(" a , 2\n\nb,1\n") == {"a": 2, "b": 1},
     lambda: m.scale({"a": 2, "b": 0}, 3) == {"a": 6} and m.scale({"a": 2}, 0) == {}
     and raises(lambda: m.scale({}, -1), ValueError),
     lambda: m.low({"b": 1, "a": 0, "c": 5}, 2) == ["a", "b"],
     lambda: m.rename({"a": 1, "b": 2}, "a", "b") == {"b": 3} and raises(lambda: m.rename({}, "q", "r"), KeyError)]
passed = 0
for check in T[:n]:
    try:
        passed += bool(check())
    except Exception:
        pass
print(f"{passed}/{n}")

import sys; sys.path.insert(0, sys.argv[1])
from inv import Stock, load, parse_line

s = Stock()


def raises(f, *a):
    try:
        f(*a)
    except ValueError:
        return True
    return False


steps = [
    lambda: s.add(" Apple ", 3, 50) or s.qty("apple") == 3,
    lambda: s.add("apple", 2, 60) or (s.qty("APPLE") == 5 and s.value() == 300),
    lambda: s.remove("apple", 2) or s.qty("apple") == 3,
    lambda: s.remove("apple", 3) or (s.qty("apple") == 0 and "apple" not in s.names()),
    lambda: raises(s.remove, "apple", 1),
    lambda: raises(s.remove, "pear", 1),
    lambda: s.add("b", 2, 5) or raises(s.remove, "b", 0),
    lambda: raises(s.remove, "b", -1),
    lambda: raises(s.remove, "b", 3),
    lambda: s.qty("b") == 2,
    lambda: raises(s.add, "x", 0, 1),
    lambda: raises(s.add, "x", 1, -1),
    lambda: parse_line(" a , 2 , 3") == ("a", 2, 3),
    lambda: (lambda m: m.qty("a") == 3 and m.qty("b") == 1 and m.value() == 305)(load("# c\na,4,100\n\nb,1,5\n-a,1\n")),
    lambda: load("a,4,100\nb,1,5\n-a,1").report() == "a: 3 @ 100\nb: 1 @ 5\ntotal: $3.05",
    lambda: load("z,1,1205").report().endswith("total: $12.05"),
    lambda: raises(load, "-q,1"),
]
n = 0
for f in steps:
    try:
        n += bool(f())
    except Exception:
        break
print(f"{n}/{len(steps)}")

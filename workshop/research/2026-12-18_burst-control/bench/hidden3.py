import sys; sys.path.insert(0, sys.argv[1])
from tally import tally, top
cases = [
 lambda: tally("Hi, hi! 'hi'") == {"hi": 3},
 lambda: tally("don't Don't-stop") == {"don't": 1, "don't-stop": 1},
 lambda: tally("-- ... !") == {},
 lambda: tally("") == {},
 lambda: tally("  a\tb\na ") == {"a": 2, "b": 1},
 lambda: tally("(x) x.") == {"x": 2},
 lambda: top("b a b c", 2) == [("b", 2), ("a", 1)],
 lambda: top("b a c", 3) == [("a", 1), ("b", 1), ("c", 1)],
 lambda: top("b a", 0) == [],
 lambda: top("b a", -2) == [],
 lambda: top("b a", 9) == [("a", 1), ("b", 1)],
 lambda: top("", 3) == [],
 lambda: top("x, y! x", 1) == [("x", 2)],
 lambda: top("B b a a", 2) == [("a", 2), ("b", 2)],
]
n = 0
for c in cases:
    try: n += bool(c())
    except Exception: pass
print(f"{n}/{len(cases)}")

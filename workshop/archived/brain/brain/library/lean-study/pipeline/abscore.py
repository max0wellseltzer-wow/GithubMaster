"""abscore.py: compare two digests of the same sources without a model: how many of A's specific facts (numbers, quoted
strings, commands) also appear in B, and the other way round. usage: python -I abscore.py <A.md> <B.md>"""
import re, sys
def facts(p):
    t = open(p, encoding="utf-8").read()
    nums = set(re.findall(r"\d[\d,.]*\s?(?:%|k\b|K\b|x\b|minutes?|min\b|hours?)?", t))
    nums = {n.strip().rstrip(",.") for n in nums if len(n.strip()) > 1}
    quotes = {q.lower() for q in re.findall(r'"([^"]{6,80})"', t)}
    cmds = set(re.findall(r"(?<![\w/])/[a-z][a-z-]{2,}", t))
    names = set(re.findall(r"\b[A-Z][a-zA-Z]+(?:\s[A-Z][a-zA-Z]+)?\b", t))
    return t, nums, quotes, cmds, names
a, b = facts(sys.argv[1]), facts(sys.argv[2])
print(f"chars {len(a[0])} vs {len(b[0])}")
for label, x, y in (("numbers", a[1], b[1]), ("quotes", a[2], b[2]), ("commands", a[3], b[3]), ("names", a[4], b[4])):
    print(f"{label:9} A {len(x):4} B {len(y):4}  both {len(x & y):4}  A-only {len(x - y):4}  B-only {len(y - x):4}")
print("B-only numbers", sorted(b[1] - a[1])[:25])
print("A-only numbers", sorted(a[1] - b[1])[:25])
print("A-only commands", sorted(a[3] - b[3]), "B-only commands", sorted(b[3] - a[3]))

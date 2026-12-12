"""Line diff with rule-word flags. Usage: armdiff.py OLD NEW | armdiff.py selftest"""
import difflib, json, pathlib, re, sys
RULE = re.compile(r"\b(never|must|always|only|forbid|require|allowed|do not|don't)\b", re.I)
def lines(p):
    t = pathlib.Path(p).read_text(encoding="utf8")
    try:
        v = json.loads(t)
        if isinstance(v, list):
            return [str(x) for x in v]
    except ValueError:
        pass
    return t.splitlines()
def diff(a, b):
    out = []
    for l in difflib.ndiff(a, b):
        if l[:2] in ("- ", "+ "):
            out.append(("RULE " if RULE.search(l) else "     ") + l)
    return out
a = sys.argv[1:]
if a == ["selftest"]:
    d = diff(["keep", "never do x"], ["keep", "try y"])
    assert d[0].startswith("RULE - never") and d[1].startswith("     + try") and len(d) == 2
    print("selftest passed")
else:
    d = diff(lines(a[0]), lines(a[1]))
    print("\n".join(x.encode("ascii", "replace").decode()[:200] for x in d) or "no change")
    print(sum(x.startswith("RULE") for x in d), "lines touch rule words: those go to Max")

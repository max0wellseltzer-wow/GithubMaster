"""lsystem-grow-structure: grow a folder scaffold PLAN from an L-system rewrite rule (nothing is created).

Symbols are single letters; '[' starts a branch, ']' ends it. Turtle reading: each symbol is a node placed
under the current node and becomes the current node; '[' remembers the current node, ']' returns to it.

python lsystem_grow.py --axiom P --rule "P=P[S][T]" --rule "S=S[M]" --names "P=proj,S=src,T=tests,M=mod.py" --gen 3
python lsystem_grow.py ... --json
python lsystem_grow.py --selftest

Prints the paths, then the growth audit: symbol counts per generation from the string, the same counts
predicted by the production matrix (v_{n+1} = v_n M), MATCH or MISMATCH, and the growth rate (spectral radius
of M by power iteration). --max-nodes (default 5000) refuses a runaway rule before expanding it.
"""
import argparse, json, sys


def parse_rules(rules):
    out = {}
    for r in rules:
        k, v = r.split("=", 1)
        k = k.strip()
        if len(k) != 1 or not k.isalpha():
            raise ValueError(f"rule head must be one letter: {r!r}")
        out[k] = v.strip()
    return out


def counts(s, alphabet):
    return [s.count(a) for a in alphabet]


def expand(axiom, rules, gen, max_nodes=5000):
    s, history = axiom, [axiom]
    for _ in range(gen):
        nxt = "".join(rules.get(ch, ch) for ch in s)
        if sum(ch.isalpha() for ch in nxt) > max_nodes:
            raise OverflowError(f"generation {len(history)} would hold {sum(ch.isalpha() for ch in nxt)} nodes > {max_nodes}")
        s = nxt
        history.append(s)
    return history


def matrix(rules, alphabet):
    return [[rules.get(a, a).count(b) for b in alphabet] for a in alphabet]


def predict(axiom, rules, alphabet, gen):
    M = matrix(rules, alphabet)
    v = counts(axiom, alphabet)
    out = [v]
    for _ in range(gen):
        v = [sum(v[i] * M[i][j] for i in range(len(v))) for j in range(len(v))]
        out.append(v)
    return out


def growth_rate(rules, alphabet, iters=200):
    M = matrix(rules, alphabet)
    n = len(alphabet)
    v = [1.0] * n
    lam = 0.0
    for _ in range(iters):
        w = [sum(v[i] * M[i][j] for i in range(n)) for j in range(n)]
        norm = max(abs(x) for x in w) or 1.0
        lam = norm / (max(abs(x) for x in v) or 1.0)
        v = [x / norm for x in w]
    return lam


def to_paths(s, names):
    stack, cur, seen, paths = [], (), {}, []
    for ch in s:
        if ch == "[":
            stack.append(cur)
        elif ch == "]":
            if not stack:
                raise ValueError("unbalanced ']'")
            cur = stack.pop()
        elif ch.isalpha():
            base = names.get(ch, ch)
            key = (cur, base)
            seen[key] = seen.get(key, 0) + 1
            nm = base if seen[key] == 1 else f"{base}_{seen[key]}"
            cur = cur + (nm,)
            paths.append("/".join(cur))
    if stack:
        raise ValueError("unbalanced '['")
    return paths


def grow(axiom, rule_list, names_spec="", gen=3, max_nodes=5000):
    rules = parse_rules(rule_list)
    names = dict(x.split("=", 1) for x in names_spec.split(",") if "=" in x)
    alphabet = sorted({c for c in axiom + "".join(rules.values()) + "".join(rules) if c.isalpha()})
    hist = expand(axiom, rules, gen, max_nodes)
    actual = [counts(h, alphabet) for h in hist]
    pred = predict(axiom, rules, alphabet, gen)
    return {"paths": to_paths(hist[-1], names), "alphabet": alphabet, "actual": actual, "predicted": pred,
            "audit": "MATCH" if actual == pred else "MISMATCH", "growth_rate": round(growth_rate(rules, alphabet), 4)}


def _selftest():
    ok = True

    def check(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    r = grow("P", ["P=P[S][T]", "S=S[M]"], "P=proj,S=src,T=tests,M=mod.py", gen=2)
    check("generation 1 tree", grow("P", ["P=P[S][T]"], "P=proj,S=src,T=tests", 1)["paths"] == ["proj", "proj/src", "proj/tests"])
    check("duplicate siblings get suffixes", "proj/src_2" in r["paths"] and "proj/tests_2" in r["paths"])
    check("nested branch path", "proj/src_2/mod.py" in r["paths"])
    check("string counts MATCH the production matrix", r["audit"] == "MATCH")
    alg = grow("A", ["A=AB", "B=A"], gen=10)
    check("Fibonacci system grows at the golden ratio", abs(alg["growth_rate"] - 1.6180) < 1e-3)
    check("Fibonacci node count is 144 at gen 10", sum(alg["actual"][-1]) == 144)
    try:
        grow("A", ["A=AAAA"], gen=10, max_nodes=1000)
        check("runaway rule refused", False)
    except OverflowError:
        check("runaway rule refused", True)
    try:
        to_paths("A[B", {})
        check("unbalanced bracket refused", False)
    except ValueError:
        check("unbalanced bracket refused", True)
    check("linear rule has growth rate ~1 (Jordan block - power iteration converges slowly)",
          abs(grow("A", ["A=A[B]"], gen=5)["growth_rate"] - 1.0) < 0.01)
    return ok


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--axiom")
    ap.add_argument("--rule", action="append", default=[])
    ap.add_argument("--names", default="")
    ap.add_argument("--gen", type=int, default=3)
    ap.add_argument("--max-nodes", type=int, default=5000)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if not a.axiom:
        ap.error("--axiom and --rule are required")
    try:
        r = grow(a.axiom, a.rule, a.names, a.gen, a.max_nodes)
    except (OverflowError, ValueError) as e:
        print(f"REFUSED: {e}")
        return 2
    if a.json:
        print(json.dumps(r, indent=1))
        return 0
    print("\n".join(r["paths"]))
    print(f"-- {len(r['paths'])} nodes (plan only, nothing created); symbols {r['alphabet']}")
    for g, (x, y) in enumerate(zip(r["actual"], r["predicted"])):
        print(f"   gen {g}: string {x} matrix {y}")
    print(f"-- audit {r['audit']}; growth rate per generation {r['growth_rate']}")
    return 0 if r["audit"] == "MATCH" else 1


if __name__ == "__main__":
    sys.exit(main())

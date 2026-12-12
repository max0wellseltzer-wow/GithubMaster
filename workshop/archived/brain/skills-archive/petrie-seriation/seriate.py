"""petrie-seriation: put undated versions or notes in their most likely order, the way Flinders Petrie ordered
graves by the pottery styles in them - each feature should appear in ONE unbroken run of the sequence.

Items: the files in a directory (or listed), features = their distinct non-blank lines (stripped, CRLF-blind);
or a CSV presence matrix (first column item name, other columns 0/1 features) with --matrix.
1. similarity S = Jaccard of feature sets
2. spectral seriation: order by the Fiedler vector (2nd smallest eigenvector of the Laplacian L = D - S),
   computed by power iteration on (c I - L) with the constant vector projected out
3. Petrie's test: the share of features whose presence is one contiguous run in that order, against the given
   (file-name) order and the mean over --shuffles random orders; the features that break contiguity are listed
Direction is arbitrary (seriation cannot tell first from last): --anchor NAME puts that item first.

python seriate.py DIR_OR_FILES ... [--anchor NAME] [--json]
python seriate.py --matrix M.csv
python seriate.py --selftest
"""
import argparse, csv, json, math, random, sys, tempfile
from pathlib import Path


def features_of_files(paths):
    items = []
    for p in paths:
        p = Path(p)
        fs = sorted(x for x in p.iterdir() if x.is_file()) if p.is_dir() else [p]
        for f in fs:
            lines = f.read_bytes().decode("utf-8", "replace").replace("\r\n", "\n").split("\n")
            items.append((f.name, {ln.strip() for ln in lines if ln.strip()}))
    return items


def features_of_matrix(p):
    with open(p, encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f))
    head = rows[0][1:]
    return [(r[0], {h for h, v in zip(head, r[1:]) if v.strip() not in ("", "0")}) for r in rows[1:] if r]


def jacc(a, b):
    u = a | b
    return len(a & b) / len(u) if u else 1.0


def fiedler(S, iters=3000, seed=1):
    n = len(S)
    deg = [sum(row) for row in S]
    L = [[(deg[i] if i == j else 0.0) - S[i][j] for j in range(n)] for i in range(n)]
    c = 2 * max(deg) + 1.0
    rng = random.Random(seed)
    v = [rng.uniform(-1, 1) for _ in range(n)]
    for _ in range(iters):
        m = sum(v) / n
        v = [x - m for x in v]
        w = [c * v[i] - sum(L[i][j] * v[j] for j in range(n)) for i in range(n)]
        norm = math.sqrt(sum(x * x for x in w)) or 1.0
        v = [x / norm for x in w]
    m = sum(v) / n
    return [x - m for x in v]


def contiguity(order, items):
    feats = set().union(*[f for _, f in items]) if items else set()
    pos = {name: k for k, name in enumerate(order)}
    sets = dict(items)
    broken = []
    for ft in feats:
        ks = sorted(pos[n] for n in order if ft in sets[n])
        if ks and ks[-1] - ks[0] + 1 != len(ks):
            broken.append(ft)
    return (1 - len(broken) / len(feats) if feats else 1.0), broken


def seriate(items, anchor=None, shuffles=200, seed=1):
    names = [n for n, _ in items]
    S = [[jacc(a, b) if i != j else 0.0 for j, (_, b) in enumerate(items)] for i, (_, a) in enumerate(items)]
    v = fiedler(S) if len(items) > 2 else list(range(len(items)))
    order = [n for _, n in sorted(zip(v, names))]
    if anchor and anchor in order and order.index(anchor) > len(order) / 2:
        order.reverse()
    cs, broken = contiguity(order, items)
    cg, _ = contiguity(names, items)
    rng = random.Random(seed)
    null = []
    for _ in range(shuffles):
        o = names[:]
        rng.shuffle(o)
        null.append(contiguity(o, items)[0])
    return {"order": order, "contiguity": round(cs, 4), "given_order_contiguity": round(cg, 4),
            "random_mean": round(sum(null) / len(null), 4) if null else None,
            "p_random_at_least": round(sum(x >= cs for x in null) / len(null), 4) if null else None,
            "broken_features": sorted(broken)[:20]}


def _selftest():
    ok = True

    def ck(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    # 8 versions of a file: each version drops the oldest line and adds a new one (a sliding window)
    true = [(f"v{k}", {f"line{j}" for j in range(k, k + 5)}) for k in range(8)]
    rng = random.Random(4)
    shuffled = true[:]
    rng.shuffle(shuffled)
    r = seriate(shuffled, anchor="v0")
    ck("sliding-window versions recovered in true order", r["order"] == [f"v{k}" for k in range(8)])
    ck("recovered order is perfectly contiguous", r["contiguity"] == 1.0 and r["broken_features"] == [])
    ck("random orders are far less contiguous", r["random_mean"] < 0.8)
    r2 = seriate(shuffled, anchor="v7")
    ck("anchor flips the direction", r2["order"][0] == "v7")
    ck("contiguity counts broken runs", contiguity(["a", "b", "c"], [("a", {"x"}), ("b", set()), ("c", {"x"})])[0] == 0.0)
    with tempfile.TemporaryDirectory() as d:
        for n, txt in (("b.txt", "one\r\ntwo\n"), ("a.txt", "one\n\n")):
            (Path(d) / n).write_bytes(txt.encode())
        it = dict(features_of_files([d]))
        ck("file features: stripped, CRLF-blind, blank-free", it == {"a.txt": {"one"}, "b.txt": {"one", "two"}})
        m = Path(d) / "m.csv"
        m.write_text("item,f1,f2\r\nx,1,0\r\ny,1,1\r\n", encoding="utf-8")
        ck("presence matrix read", dict(features_of_matrix(m)) == {"x": {"f1"}, "y": {"f1", "f2"}})
    return ok


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--matrix")
    ap.add_argument("--anchor")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    items = features_of_matrix(a.matrix) if a.matrix else features_of_files(a.paths)
    if len(items) < 2:
        ap.error("need at least two items")
    if len(items) > 400:
        ap.error("more than 400 items - this pure-Python eigen solver is O(n^2) per step; pass fewer")
    r = seriate(items, a.anchor)
    if a.json:
        print(json.dumps(r, indent=1))
        return 0
    print("order: " + " -> ".join(r["order"]))
    print(f"Petrie contiguity {r['contiguity']} (given order {r['given_order_contiguity']}, random mean {r['random_mean']}, "
          f"share of random orders at least as contiguous {r['p_random_at_least']})")
    if r["broken_features"]:
        print("features that still break into pieces: " + "; ".join(x[:50] for x in r["broken_features"][:10]))
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Tune Maestro's fusion weights on DEV only; open TEST once with the chosen weights.

DEV  = probes_real.tsv (20) + the odd-numbered rows of probes_heldout.tsv (29)
TEST = the even-numbered rows of probes_heldout.tsv (29), frozen before tuning (sha printed)
Metric for choosing: top-1 + top-3 + pool@40 summed over DEV (ties broken by top-1). The finder is scored the same
way on both splits. Run: python tune_v3.py [--test WEIGHTS_JSON]"""
import hashlib
import importlib.util
import itertools
import json
import sys
from pathlib import Path

lib_root = Path.home() / ".claude" / "skills"
spec = importlib.util.spec_from_file_location("maestro", lib_root / "skill-maestro" / "maestro.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
L = m.Library(lib_root)


def rows(p):
    return [ln.split("\t") for ln in p.read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.startswith("#") and "\t" in ln]


held = rows(lib_root / "skill-finder" / "probes_heldout.tsv")
DEV = rows(lib_root / "skill-finder" / "probes_real.tsv") + held[0::2]
TEST = held[1::2]
print("TEST sha", hashlib.sha256(json.dumps(TEST).encode()).hexdigest()[:12], "n", len(TEST), "| DEV n", len(DEV))


def score(data, fn):
    a = [0, 0, 0]
    for prompt, ok in data:
        good = {x.strip() for x in ok.split(",")}
        r = fn(prompt)
        a[0] += bool(r[:1] and r[0] in good)
        a[1] += bool(good & set(r[:3]))
        a[2] += bool(good & set(r[:40]))
    return a


finder = lambda q: [x["name"] for x in L.search(q, 40)]  # noqa: E731
maestro = lambda q: [x["name"] for x in L.fused(q)[:40]]  # noqa: E731

if "--test" in sys.argv:
    m.WEIGHTS.update(json.loads(sys.argv[sys.argv.index("--test") + 1]))
    print("weights", m.WEIGHTS)
    f, g = score(TEST, finder), score(TEST, maestro)
    print(f"TEST finder  top1 {f[0]}/{len(TEST)} top3 {f[1]}/{len(TEST)} pool {f[2]}/{len(TEST)}")
    print(f"TEST maestro top1 {g[0]}/{len(TEST)} top3 {g[1]}/{len(TEST)} pool {g[2]}/{len(TEST)}")
    sys.exit(0)

f = score(DEV, finder)
print(f"DEV finder: top1 {f[0]} top3 {f[1]} pool {f[2]} (of {len(DEV)})", flush=True)
best = None
for raw, lex, fb, net, body in itertools.product((1.0, 2.0), (0.0, 1.0), (0.0, 1.0), (0.0, 0.5, 1.0), (0.0, 0.5, 1.0)):
    m.WEIGHTS.update({"raw": raw, "lexicon": lex, "feedback": fb, "network": net, "body": body})
    s = score(DEV, maestro)
    key = (sum(s), s[0])
    print(json.dumps(m.WEIGHTS), "top1", s[0], "top3", s[1], "pool", s[2], flush=True)
    if best is None or key > best[0]:
        best = (key, dict(m.WEIGHTS), s)
print("BEST on DEV", json.dumps(best[1]), "top1 top3 pool", best[2])

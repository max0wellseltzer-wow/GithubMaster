"""noise-pick-force on Maestro: feed N seeded nonsense tasks (8 words drawn uniformly from the library's own
vocabulary, so every word matches something) and count which skills come first. A fair selector spreads its first
picks; a forced one piles them on a few skills whatever the task says. Compares the finder, each Maestro reading
alone, and the fused Maestro. Prints the top forced skills and the share of first picks taken by the top 5."""
import importlib.util
import json
import random
import sys
from collections import Counter
from pathlib import Path

lib_root = Path.home() / ".claude" / "skills"
if not (lib_root / "skill-maestro" / "maestro.py").is_file():   # not installed here: the archived library beside this one
    lib_root = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("maestro", lib_root / "skill-maestro" / "maestro.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
L = m.Library(lib_root)
L.cache_dir = Path.home() / ".claude" / "skill-maestro-state"
N = int(sys.argv[1]) if len(sys.argv) > 1 else 300
vocab = sorted({w for s in L.skills for w in s["toks"]})
rng = random.Random(20261018)
tasks = [" ".join(rng.choice(vocab) for _ in range(8)) for _ in range(N)]


def first(fn):
    c = Counter()
    for q in tasks:
        r = fn(q)
        if r:
            c[r[0]] += 1
    top5 = sum(v for _, v in c.most_common(5))
    return c, top5


configs = {
    "finder": lambda q: [x["name"] for x in L.search(q, 5)],
    "body only": lambda q: L.body(q, 5),
    "network only": lambda q: L.network([(x["name"], x["score"]) for x in L.search(q, m.NET_SEEDS)])[:5],
    "maestro fused": lambda q: [x["name"] for x in L.fused(q)[:5]],
}
out = {}
for name, fn in configs.items():
    c, top5 = first(fn)
    out[name] = {"distinct_first_picks": len(c), "top5_share": round(top5 / N, 3), "top": c.most_common(6)}
    print(f"{name:<14} distinct first picks {len(c):>4} of {N}; the 5 most frequent take {top5 / N:.1%}; {c.most_common(6)}",
          flush=True)
(Path(__file__).parent / "force_test.json").write_text(json.dumps(out, indent=1), encoding="utf-8")

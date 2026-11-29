"""DEV-only check of the intents reading: the current weights (raw 1, body 1, network 0.5) with intents at
0 / 0.5 / 1 / 2. TEST stays closed (it was opened once, 2026-10-18); the next independent test is Max's labels."""
import importlib.util
import json
from pathlib import Path

lib_root = Path.home() / ".claude" / "skills"
spec = importlib.util.spec_from_file_location("maestro", lib_root / "skill-maestro" / "maestro.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
L = m.Library(lib_root)
L.cache_dir = Path.home() / ".claude" / "skill-maestro-state"


def rows(p):
    return [ln.split("\t") for ln in p.read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.startswith("#") and "\t" in ln]


held = rows(lib_root / "skill-finder" / "probes_heldout.tsv")
DEV = rows(lib_root / "skill-finder" / "probes_real.tsv") + held[0::2]
finder = [0, 0, 0]
for prompt, ok in DEV:
    good = {x.strip() for x in ok.split(",")}
    r = [x["name"] for x in L.search(prompt, 40)]
    finder[0] += bool(r[:1] and r[0] in good); finder[1] += bool(good & set(r[:3])); finder[2] += bool(good & set(r))
print("DEV finder top1 top3 pool", finder, "of", len(DEV))
for wi in (0.5, 1.0):
    m.WEIGHTS.update({"raw": 1.0, "body": 1.0, "network": 0.5, "intents": wi, "lexicon": 0.0, "feedback": 0.0})
    a = [0, 0, 0]
    for prompt, ok in DEV:
        good = {x.strip() for x in ok.split(",")}
        r = [x["name"] for x in L.fused(prompt)[:40]]
        a[0] += bool(r[:1] and r[0] in good); a[1] += bool(good & set(r[:3])); a[2] += bool(good & set(r))
    print(f"intents {wi}: top1 {a[0]} top3 {a[1]} pool {a[2]} (of {len(DEV)})", flush=True)
